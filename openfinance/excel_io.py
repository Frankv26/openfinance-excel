"""Bounded XLSX import and literal-value reports.

No spreadsheet formulas are evaluated or trusted. Reports include a canonical
``Datos`` sheet for round-trip import and a separately formatted presentation.
Inputs remain in memory; this module performs no network or filesystem writes.
"""

from __future__ import annotations

import io
import math
import re
import unicodedata
import zipfile
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from pathlib import PurePosixPath
from typing import Any

import pandas as pd
from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024
MAX_PART_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 512
MAX_RATIO = 200
MAX_ROWS = 10_000
MAX_COLUMNS = 32
MAX_TEXT_LENGTH = 1_024
MAX_SHEETS = 10
MAX_XML_ELEMENTS = 2_000_000
MAX_TOTAL_CELLS = 700_000
MAX_ABS_NUMBER = 1e15
_SPREADSHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_WORKBOOK_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
)
_CELL_REFERENCE = re.compile(r"^([A-Z]{1,3})([1-9][0-9]*)$")
_BAD_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_NUMBER_FORMAT = "#,##0.00;[Red](#,##0.00)"

_MESSAGES = {
    "excel.invalid": (
        "El archivo no es un Excel XLSX válido.",
        "The file is not a valid XLSX workbook.",
    ),
    "excel.size": (
        "El Excel supera los límites de tamaño o complejidad. Use una plantilla más pequeña.",
        "The workbook exceeds size or complexity limits. Use a smaller template.",
    ),
    "excel.active": (
        "No se admiten macros, objetos incrustados, vínculos externos ni nombres definidos personalizados. Copie solo los valores a la plantilla.",
        "Macros, embedded objects, external links and custom defined names are not accepted. Copy values only into the template.",
    ),
    "excel.formula": (
        "El archivo contiene fórmulas. Copie y pegue como valores en la plantilla antes de importarlo.",
        "The workbook contains formulas. Paste values into the template before importing.",
    ),
    "excel.xml": (
        "El archivo contiene XML no permitido o dañado.",
        "The workbook contains prohibited or malformed XML.",
    ),
    "excel.headers": (
        "Faltan columnas requeridas o hay encabezados vacíos o duplicados.",
        "Required columns are missing or headers are empty or duplicated.",
    ),
    "excel.ambiguous": (
        "El archivo contiene tanto Datos como Data. Conserve una sola hoja de datos.",
        "The workbook contains both Datos and Data. Keep a single data sheet.",
    ),
    "excel.empty": ("La hoja de datos no contiene filas.", "The data sheet has no rows."),
    "excel.value": (
        "Hay celdas con errores, textos demasiado largos o valores fuera de rango.",
        "Some cells contain errors, excessively long text or out-of-range values.",
    ),
}


class ExcelValidationError(ValueError):
    """Expected validation failure with a stable code and localized message."""

    def __init__(self, code: str, lang: str = "es") -> None:
        self.code = code
        self.lang = lang
        super().__init__(_MESSAGES[code][1 if lang == "en" else 0])


def _fail(code: str, lang: str) -> None:
    raise ExcelValidationError(code, lang)


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.strip()).casefold()
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


_ALIAS_GROUPS = {
    "Periodo": ("periodo", "period", "periods"),
    "Ingresos": ("ingresos", "income", "inflows", "cash inflows"),
    "Egresos": ("egresos", "expenses", "outflows", "cash outflows"),
    "Cuenta": ("cuenta", "account"),
    "Anterior": ("anterior", "previous", "prior", "previous period"),
    "Actual": ("actual", "current", "current period"),
    "Flujo": ("flujo", "cash flow", "flow"),
    "Flujo neto": ("flujo neto", "net flow", "net cash flow"),
    "Saldo acumulado": ("saldo acumulado", "running balance", "closing cash"),
}
_ALIASES = {
    _normalize(alias): canonical for canonical, group in _ALIAS_GROUPS.items() for alias in group
}


def _canonical_header(value: str) -> str:
    return _ALIASES.get(_normalize(value), value.strip())


def _preflight(data: bytes, lang: str) -> None:
    """Check every XML part before openpyxl creates its workbook objects."""
    if not isinstance(data, bytes) or not data:
        _fail("excel.invalid", lang)
    if len(data) > MAX_FILE_BYTES:
        _fail("excel.size", lang)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            parts = archive.infolist()
            names = [p.filename for p in parts]
            if len(parts) > MAX_ENTRIES or sum(p.file_size for p in parts) > MAX_UNCOMPRESSED_BYTES:
                _fail("excel.size", lang)
            if len(names) != len(set(names)) or len(names) != len({n.casefold() for n in names}):
                _fail("excel.invalid", lang)
            required = {
                "[Content_Types].xml",
                "_rels/.rels",
                "xl/workbook.xml",
                "xl/_rels/workbook.xml.rels",
            }
            if not required.issubset(names):
                _fail("excel.invalid", lang)
            worksheets = [n for n in names if n.startswith("xl/worksheets/") and n.endswith(".xml")]
            if not 1 <= len(worksheets) <= MAX_SHEETS:
                _fail("excel.size", lang)
            elements = cells = 0
            workbook_type_ok = False
            for part in parts:
                name = part.filename
                path = PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts or "\\" in name or "\x00" in name:
                    _fail("excel.invalid", lang)
                if part.is_dir():
                    continue
                lower = name.casefold()
                if part.flag_bits & 1 or part.compress_type not in {
                    zipfile.ZIP_STORED,
                    zipfile.ZIP_DEFLATED,
                }:
                    _fail("excel.invalid", lang)
                if (
                    part.file_size > MAX_PART_BYTES
                    or part.file_size / max(1, part.compress_size) > MAX_RATIO
                ):
                    _fail("excel.size", lang)
                if not lower.endswith((".xml", ".rels")) or any(
                    v in lower
                    for v in (
                        "vbaproject",
                        "externallinks/",
                        "activex/",
                        "embeddings/",
                        "connections.xml",
                        "querytables/",
                    )
                ):
                    _fail("excel.active", lang)
                with archive.open(part) as stream:
                    for _, element in SafeET.iterparse(
                        stream,
                        events=("end",),
                        forbid_dtd=True,
                        forbid_entities=True,
                        forbid_external=True,
                    ):
                        elements += 1
                        if elements > MAX_XML_ELEMENTS:
                            _fail("excel.size", lang)
                        local = element.tag.rsplit("}", 1)[-1]
                        if local == "Relationship":
                            target = element.attrib.get("Target", "")
                            if (
                                element.attrib.get("TargetMode", "").casefold() == "external"
                                or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target)
                                or target.startswith("//")
                            ):
                                _fail("excel.active", lang)
                        if local == "Override" and name == "[Content_Types].xml":
                            content_type = element.attrib.get("ContentType", "")
                            if element.attrib.get("PartName") == "/xl/workbook.xml":
                                workbook_type_ok = content_type == _WORKBOOK_CONTENT_TYPE
                            if any(
                                v in content_type.casefold()
                                for v in ("macroenabled", "vbaproject", "oleobject", "activex")
                            ):
                                _fail("excel.active", lang)
                        if name == "xl/workbook.xml" and local == "definedName":
                            # openpyxl/Excel represents the ordinary auto-filter as a
                            # built-in name. Accept only a literal bounded cell range;
                            # arbitrary names/expressions remain prohibited.
                            match = re.fullmatch(
                                r"'((?:[^']|'')+)'!\$([A-Z]{1,3})\$([1-9][0-9]*):\$([A-Z]{1,3})\$([1-9][0-9]*)",
                                element.text or "",
                            )
                            safe_filter = (
                                element.attrib.get("name") == "_xlnm._FilterDatabase"
                                and match is not None
                                and not any(c in match[1] for c in "[]")
                                and max(
                                    column_index_from_string(match[2]),
                                    column_index_from_string(match[4]),
                                )
                                <= MAX_COLUMNS
                                and max(int(match[3]), int(match[5])) <= MAX_ROWS + 20
                            )
                            if not safe_filter:
                                _fail("excel.active", lang)
                        if element.tag.startswith("{" + _SPREADSHEET_NS + "}"):
                            if local == "f" and element.tag.startswith("{" + _SPREADSHEET_NS + "}"):
                                _fail("excel.formula", lang)
                            if local == "row":
                                try:
                                    row_number = int(element.attrib.get("r", "0"))
                                except ValueError:
                                    _fail("excel.invalid", lang)
                                if not 1 <= row_number <= MAX_ROWS + 20:
                                    _fail("excel.size", lang)
                            if local == "c":
                                cells += 1
                                reference = _CELL_REFERENCE.fullmatch(element.attrib.get("r", ""))
                                if not reference:
                                    _fail("excel.invalid", lang)
                                if (
                                    column_index_from_string(reference[1]) > MAX_COLUMNS
                                    or int(reference[2]) > MAX_ROWS + 20
                                    or cells > MAX_TOTAL_CELLS
                                ):
                                    _fail("excel.size", lang)
                            if local == "t" and len(element.text or "") > MAX_TEXT_LENGTH:
                                _fail("excel.value", lang)
                        if (
                            name == "xl/sharedStrings.xml"
                            and local == "t"
                            and len(element.text or "") > MAX_TEXT_LENGTH
                        ):
                            _fail("excel.value", lang)
                        element.clear()
            if not workbook_type_ok:
                _fail("excel.invalid", lang)
    except ExcelValidationError:
        raise
    except DefusedXmlException as exc:
        raise ExcelValidationError("excel.xml", lang) from exc
    except (
        zipfile.BadZipFile,
        ParseError,
        OSError,
        KeyError,
        ValueError,
        RuntimeError,
        NotImplementedError,
    ) as exc:
        raise ExcelValidationError("excel.invalid", lang) from exc


def _safe_value(value: Any, lang: str) -> Any:
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        value = value.item()
    if isinstance(value, bool):
        return value  # financial validation explicitly decides whether this is admissible
    if isinstance(value, (int, float, Decimal)):
        try:
            number = float(value)
        except (ValueError, OverflowError) as exc:
            raise ExcelValidationError("excel.value", lang) from exc
        if math.isnan(number):
            return None  # undefined financial ratio -> blank, never zero
        if not math.isfinite(number) or abs(number) > MAX_ABS_NUMBER:
            _fail("excel.value", lang)
        return number if isinstance(value, Decimal) else value
    if isinstance(value, str):
        if len(value) > MAX_TEXT_LENGTH or _BAD_TEXT.search(value):
            _fail("excel.value", lang)
        return value
    if isinstance(value, (date, datetime)):
        if isinstance(value, datetime) and value.tzinfo is not None:
            _fail("excel.value", lang)
        return value
    _fail("excel.value", lang)


def importar_excel(data: bytes, columnas: Sequence[str], *, lang: str = "es") -> pd.DataFrame:
    """Read canonical data from Datos/Data, otherwise from the first worksheet.

    Header aliases accept Spanish and English templates. Formulas, cached values,
    duplicate headers and external connections are never silently accepted.
    """
    _preflight(data, lang)
    required = [_canonical_header(str(c)) for c in columnas]
    if not 1 <= len(required) <= MAX_COLUMNS or len({_normalize(c) for c in required}) != len(
        required
    ):
        _fail("excel.headers", lang)
    workbook = None
    try:
        workbook = load_workbook(
            io.BytesIO(data), read_only=True, data_only=False, keep_links=False
        )
        candidates = [s for s in workbook.sheetnames if s.casefold() in {"datos", "data"}]
        if len(candidates) > 1:
            _fail("excel.ambiguous", lang)
        sheet = workbook[candidates[0]] if candidates else workbook.worksheets[0]
        # Untrusted dimension metadata must not suppress real rows or create huge grids.
        sheet.reset_dimensions()
        iterator = sheet.iter_rows()
        first = next(iterator, None)
        if first is None:
            _fail("excel.empty", lang)
        values = [c.value for c in first]
        while values and values[-1] is None:
            values.pop()
        if (
            not values
            or len(values) > MAX_COLUMNS
            or any(not isinstance(v, str) or not v.strip() for v in values)
        ):
            _fail("excel.headers", lang)
        headers = [_canonical_header(v) for v in values]
        normalized = [_normalize(h) for h in headers]
        if len(set(normalized)) != len(headers) or any(
            _normalize(c) not in normalized for c in required
        ):
            _fail("excel.headers", lang)
        indices = [normalized.index(_normalize(c)) for c in required]
        rows = []
        for index, row in enumerate(iterator, 2):
            if index > MAX_ROWS + 1:
                _fail("excel.size", lang)
            if not any(c.value is not None for c in row):
                continue
            if any(c.data_type in {"f", "e"} for c in row):
                _fail(
                    "excel.formula" if any(c.data_type == "f" for c in row) else "excel.value", lang
                )
            row_values = [_safe_value(c.value, lang) for c in row]
            if any(v is not None for v in row_values[len(headers) :]):
                _fail("excel.headers", lang)
            rows.append([row_values[i] if i < len(row_values) else None for i in indices])
        if not rows:
            _fail("excel.empty", lang)
        return pd.DataFrame(rows, columns=list(columnas))
    except ExcelValidationError:
        raise
    except (
        InvalidFileException,
        zipfile.BadZipFile,
        ParseError,
        OSError,
        KeyError,
        IndexError,
        TypeError,
        ValueError,
    ) as exc:
        raise ExcelValidationError("excel.invalid", lang) from exc
    finally:
        if workbook is not None:
            workbook.close()


def _validated_table(table: pd.DataFrame, lang: str) -> pd.DataFrame:
    if (
        not isinstance(table, pd.DataFrame)
        or not 1 <= len(table) <= MAX_ROWS
        or not 1 <= len(table.columns) <= MAX_COLUMNS
    ):
        _fail("excel.size", lang)
    if any(not isinstance(c, str) or not c.strip() for c in table.columns) or len(
        {_normalize(c) for c in table.columns}
    ) != len(table.columns):
        _fail("excel.headers", lang)
    result = table.copy()
    for c in result:
        _safe_value(c, lang)
        result[c] = result[c].map(lambda value: _safe_value(value, lang))
    return result


def _write_cell(sheet: Any, row: int, col: int, value: Any, lang: str) -> Any:
    value = _safe_value(value, lang)
    cell = sheet.cell(row, col, value)
    if isinstance(value, str):
        cell.data_type = "s"  # applies to title, headers, metadata AND data
    cell.hyperlink = None
    return cell


def _write_table(
    sheet: Any,
    table: pd.DataFrame,
    start: int,
    lang: str,
    *,
    labels: Mapping[str, str] | None = None,
    percentages: Sequence[str] = (),
    row_formats: Mapping[int, str] | None = None,
) -> None:
    labels, row_formats = labels or {}, row_formats or {}
    for col, name in enumerate(table.columns, 1):
        cell = _write_cell(sheet, start, col, labels.get(name, name), lang)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17324D")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.column_dimensions[get_column_letter(col)].width = min(
            42, max(17, len(str(labels.get(name, name))) + 3)
        )
    sheet.row_dimensions[start].height = 32
    for index, values in enumerate(table.itertuples(index=False, name=None)):
        for col, value in enumerate(values, 1):
            cell = _write_cell(sheet, start + index + 1, col, value, lang)
            if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
                fmt = "0.00%" if table.columns[col - 1] in percentages else _NUMBER_FORMAT
                if table.columns[col - 1] in {"Valor", "Value"}:
                    fmt = row_formats.get(index, fmt)
                cell.number_format = fmt
            cell.font = Font(name="Calibri", size=11, color="17324D")
            if index % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EEF5F5")
    sheet.freeze_panes = f"B{start + 1}"
    sheet.auto_filter.ref = f"A{start}:{get_column_letter(len(table.columns))}{start + len(table)}"
    sheet.sheet_view.showGridLines = False
    sheet.print_options.horizontalCentered = True


def plantilla(
    tabla: pd.DataFrame, *, lang: str = "es", column_labels: Mapping[str, str] | None = None
) -> bytes:
    """Create a numeric import template; exported labels must use known aliases."""
    table = _validated_table(tabla, lang)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Data" if lang == "en" else "Datos"
    _write_table(sheet, table, 1, lang, labels=column_labels)
    out = io.BytesIO()
    workbook.save(out)
    result = out.getvalue()
    _preflight(result, lang)
    return result


def reporte(
    tabla: pd.DataFrame,
    titulo: str,
    moneda: str,
    porcentajes: Sequence[str] = (),
    grafico: bool = False,
    *,
    lang: str = "es",
    metadata: Mapping[str, Any] | None = None,
    row_formats: Mapping[int, str] | None = None,
    column_labels: Mapping[str, str] | None = None,
) -> bytes:
    """Export a readable report, canonical Data sheet and explicit assumptions.

    Missing values remain blank; percentages remain real numeric values.
    ``row_formats`` indexes zero-based data rows in the Valor/Value column.
    """
    table = _validated_table(tabla, lang)
    for text in (titulo, moneda):
        if not isinstance(text, str):
            _fail("excel.value", lang)
        _safe_value(text, lang)
    workbook = Workbook()
    display = workbook.active
    display.title = "Report" if lang == "en" else "Reporte"
    _write_cell(display, 1, 1, titulo, lang).font = Font(
        name="Calibri", size=20, bold=True, color="17324D"
    )
    _write_cell(display, 2, 1, "Currency" if lang == "en" else "Moneda", lang)
    _write_cell(display, 2, 2, moneda, lang)
    _write_table(
        display,
        table,
        4,
        lang,
        labels=column_labels,
        percentages=porcentajes,
        row_formats=row_formats,
    )
    data = workbook.create_sheet("Data" if lang == "en" else "Datos")
    _write_table(data, table, 1, lang, percentages=porcentajes, row_formats=row_formats)
    notes = workbook.create_sheet("Assumptions" if lang == "en" else "Supuestos")
    text = {
        "Version" if lang == "en" else "Versión": "OpenFinance Excel 0.3.0",
        "Currency" if lang == "en" else "Moneda": moneda,
        "Import" if lang == "en" else "Importación": "Use the Data sheet; values only, no formulas."
        if lang == "en"
        else "Use la hoja Datos; solo valores, sin fórmulas.",
        "Blank cells"
        if lang == "en"
        else "Celdas vacías": "Undefined or unavailable; never interpreted as zero."
        if lang == "en"
        else "No definido o no disponible; no equivale a cero.",
    }
    text.update(metadata or {})
    if len(text) > 100:
        _fail("excel.size", lang)
    notes_table = pd.DataFrame(
        list(text.items()),
        columns=["Assumption", "Value"] if lang == "en" else ["Supuesto", "Valor"],
    )
    _write_table(notes, notes_table, 1, lang)
    notes.column_dimensions["A"].width = 36
    notes.column_dimensions["B"].width = 90
    for row in notes.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    # Chart references are not spreadsheet formulas and never contain user code.
    if grafico and 1 <= len(table) <= 100 and len(table.columns) >= 3:
        candidate = table.iloc[:, 1:3]
        if all(pd.api.types.is_numeric_dtype(candidate[c]) for c in candidate):
            chart = BarChart()
            chart.type = "col"
            chart.grouping = "clustered"
            chart.overlap = 0
            chart.title = titulo
            chart.add_data(
                Reference(display, min_col=2, max_col=3, min_row=4, max_row=4 + len(table)),
                titles_from_data=True,
            )
            chart.set_categories(Reference(display, min_col=1, min_row=5, max_row=4 + len(table)))
            display.add_chart(chart, f"A{len(table) + 8}")
    out = io.BytesIO()
    workbook.save(out)
    result = out.getvalue()
    _preflight(result, lang)
    return result
