"""Boundary, round-trip and adversarial XLSX regression tests."""

from __future__ import annotations

import io
import zipfile
from xml.etree import ElementTree as ET

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

from openfinance.excel_io import (
    ExcelValidationError,
    importar_excel,
    plantilla,
    reporte,
)

COLUMNS = ["Periodo", "Ingresos", "Egresos"]


def cash_table() -> pd.DataFrame:
    return pd.DataFrame(
        {"Periodo": ["Ene", "Feb"], "Ingresos": [100.0, 200.0], "Egresos": [80.0, 50.0]}
    )


def workbook_bytes(rows, *, second=None) -> bytes:
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    if second is not None:
        workbook.create_sheet("Extra")["A1"] = second
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def mutate_zip(data, filename, function):
    output = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(data)) as old,
        zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as new,
    ):
        for name in old.namelist():
            content = old.read(name)
            new.writestr(name, function(content) if name == filename else content)
    return output.getvalue()


def test_plain_template_roundtrip():
    actual = importar_excel(plantilla(cash_table()), COLUMNS)
    pd.testing.assert_frame_equal(actual, cash_table(), check_dtype=False)


@pytest.mark.parametrize("lang", ["es", "en"])
def test_report_roundtrip_preserves_numbers_and_schema(lang):
    original = cash_table()
    original["Flujo neto"] = original.Ingresos - original.Egresos
    content = reporte(
        original, "Caja", "PEN", grafico=True, lang=lang, metadata={"Saldo inicial": 50}
    )
    actual = importar_excel(content, COLUMNS, lang=lang)
    pd.testing.assert_frame_equal(actual, cash_table(), check_dtype=False)
    book = load_workbook(io.BytesIO(content))
    assert book.worksheets[0]._charts[0].grouping == "clustered"
    assert len(book.worksheets) == 3


def test_english_template_maps_headers():
    content = plantilla(
        cash_table(),
        lang="en",
        column_labels={"Periodo": "Period", "Ingresos": "Income", "Egresos": "Expenses"},
    )
    pd.testing.assert_frame_equal(importar_excel(content, COLUMNS), cash_table(), check_dtype=False)


def test_comparison_english_aliases():
    content = workbook_bytes([["Account", "Previous", "Current"], ["Sales", 100, 120]])
    result = importar_excel(content, ["Cuenta", "Anterior", "Actual"])
    assert result.to_dict("records") == [{"Cuenta": "Sales", "Anterior": 100, "Actual": 120}]


@pytest.mark.parametrize("heading", ["Ingresos", " Ingresos ", "Income"])
def test_duplicate_headers_rejected_before_pandas_mangles_names(heading):
    data = workbook_bytes([["Periodo", "Ingresos", heading, "Egresos"], ["Jan", 100, 900, 50]])
    with pytest.raises(ExcelValidationError, match="encabezados") as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.headers"


def test_all_text_forced_literal_including_title_header_metadata_and_cells():
    table = pd.DataFrame({"=2+2": ['=HYPERLINK("https://example.invalid","x")'], "Valor": [2.5]})
    output = reporte(table, "=1+1", "=2+2", metadata={"=NOW()": "=1/0"})
    book = load_workbook(io.BytesIO(output), data_only=False)
    for sheet in book:
        for row in sheet:
            for cell in row:
                assert cell.data_type != "f"
                assert cell.hyperlink is None
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    assert cell.data_type == "s"
    assert book["Datos"]["A1"].value == "=2+2"
    assert book["Reporte"]["A1"].value == "=1+1"


def test_percentage_and_ratio_row_formats_keep_real_numbers():
    table = pd.DataFrame(
        {
            "Indicador": ["Margen", "Liquidez", "ROE"],
            "Valor": [0.125, 2.0, None],
            "Estado": ["Definido", "Definido", "No definido"],
        }
    )
    output = reporte(table, "Ratios", "PEN", row_formats={0: "0.00%", 1: '0.00"x"'})
    book = load_workbook(io.BytesIO(output))
    assert book["Reporte"]["B5"].value == 0.125
    assert book["Reporte"]["B5"].number_format == "0.00%"
    assert book["Reporte"]["B6"].number_format == '0.00"x"'
    assert book["Datos"]["B4"].value is None
    assert book["Datos"]["C4"].value == "No definido"


@pytest.mark.parametrize("formula_sheet", [False, True])
def test_formulas_rejected_even_on_unused_sheets(formula_sheet):
    data = workbook_bytes(
        [COLUMNS, ["Jan", 100 if formula_sheet else "=50+50", 50]],
        second="=1+1" if formula_sheet else None,
    )
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.formula"


def test_formula_cached_value_not_silently_trusted():
    data = workbook_bytes([COLUMNS, ["Jan", "=1+1", 50]])

    def add_stale_cache(xml):
        root = ET.fromstring(xml)
        ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        root.find(".//s:c[@r='B2']/s:v", ns).text = "999"
        return ET.tostring(root)

    data = mutate_zip(data, "xl/worksheets/sheet1.xml", add_stale_cache)
    assert load_workbook(io.BytesIO(data), data_only=True).active["B2"].value == 999
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.formula"


def test_excel_error_rejected():
    data = workbook_bytes([COLUMNS, ["Jan", "#DIV/0!", 50]])
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.value"


def test_external_hyperlink_rejected():
    book = Workbook()
    for row in [COLUMNS, ["Jan", 100, 50]]:
        book.active.append(row)
    book.active["A2"].hyperlink = "https://example.invalid/"
    buf = io.BytesIO()
    book.save(buf)
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(buf.getvalue(), COLUMNS)
    assert exc.value.code == "excel.active"


def test_dtd_entities_rejected():
    data = plantilla(cash_table())
    data = mutate_zip(
        data,
        "xl/worksheets/sheet1.xml",
        lambda x: b'<!DOCTYPE worksheet [<!ENTITY attack "123">]>' + x,
    )
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.xml"


def test_duplicate_zip_members_rejected():
    data = plantilla(cash_table())
    output = io.BytesIO(data)
    with zipfile.ZipFile(output, "a") as z:
        with pytest.warns(UserWarning):
            z.writestr("xl/workbook.xml", z.read("xl/workbook.xml"))
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(output.getvalue(), COLUMNS)
    assert exc.value.code == "excel.invalid"


def test_binary_macro_payload_rejected():
    output = io.BytesIO(plantilla(cash_table()))
    with zipfile.ZipFile(output, "a") as z:
        z.writestr("xl/vbaProject.bin", b"fake macro")
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(output.getvalue(), COLUMNS)
    assert exc.value.code == "excel.active"


def test_zip_bomb_compression_ratio_rejected():
    output = io.BytesIO(plantilla(cash_table()))
    with zipfile.ZipFile(output, "a", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/unused.xml", b" " * 1_000_000)
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(output.getvalue(), COLUMNS)
    assert exc.value.code == "excel.size"


def test_compressed_upload_limit():
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(b"0" * (5 * 1024 * 1024 + 1), COLUMNS)
    assert exc.value.code == "excel.size"


def test_forged_dimension_does_not_hide_rows():
    data = plantilla(cash_table())
    data = mutate_zip(
        data, "xl/worksheets/sheet1.xml", lambda x: x.replace(b'ref="A1:C3"', b'ref="A1:A1"')
    )
    assert len(importar_excel(data, COLUMNS)) == 2


def test_large_sparse_empty_row_rejected_without_expanding_grid():
    data = plantilla(cash_table())
    data = mutate_zip(
        data,
        "xl/worksheets/sheet1.xml",
        lambda x: x.replace(b"</sheetData>", b'<row r="9999999"></row></sheetData>'),
    )
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.size"


def test_column_limit():
    data = workbook_bytes([COLUMNS, ["Jan", 100, 50] + [0] * 30])
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(data, COLUMNS)
    assert exc.value.code == "excel.size"


def test_ambiguous_data_sheets_rejected():
    book = Workbook()
    book.active.title = "Datos"
    for row in [COLUMNS, ["Jan", 100, 50]]:
        book.active.append(row)
    book.create_sheet("Data").append(COLUMNS)
    out = io.BytesIO()
    book.save(out)
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(out.getvalue(), COLUMNS)
    assert exc.value.code == "excel.ambiguous"


@pytest.mark.parametrize("value", [float("inf"), -float("inf"), 1e20, "a" * 1025, "bad\x00text"])
def test_export_invalid_values(value):
    with pytest.raises(ExcelValidationError) as exc:
        reporte(pd.DataFrame({"X": [value]}), "Test", "PEN")
    assert exc.value.code == "excel.value"


def test_invalid_bytes_localized_error():
    with pytest.raises(ExcelValidationError, match="valid XLSX") as exc:
        importar_excel(b"not a zip", COLUMNS, lang="en")
    assert exc.value.code == "excel.invalid"


def test_ten_thousand_rows_roundtrip():
    data = pd.DataFrame(
        {
            "Periodo": [str(i) for i in range(10000)],
            "Ingresos": [1.0] * 10000,
            "Egresos": [0.0] * 10000,
        }
    )
    report = reporte(data, "Cash", "USD")
    result = importar_excel(report, COLUMNS)
    assert len(result) == 10000
    assert result.Ingresos.sum() == 10000


@pytest.mark.parametrize("bad", ["\ud800", "\udfff", "\ufffe", "\uffff"])
@pytest.mark.parametrize("location", ["title", "header", "body"])
def test_invalid_xml_unicode_rejected_before_writer(bad, location):
    table = pd.DataFrame({bad if location == "header" else "X": [bad if location == "body" else 1]})
    with pytest.raises(ExcelValidationError) as exc:
        reporte(table, bad if location == "title" else "Test", "PEN")
    assert exc.value.code == "excel.value"


def test_huge_python_integer_is_a_validation_error():
    with pytest.raises(ExcelValidationError) as exc:
        reporte(pd.DataFrame({"X": [10**1000]}, dtype=object), "Test", "PEN")
    assert exc.value.code == "excel.value"


def test_formula_detection_independent_of_xml_part_name():
    output = io.BytesIO(plantilla(cash_table()))
    with zipfile.ZipFile(output, "a", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "xl/other.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>',
        )
    with pytest.raises(ExcelValidationError) as exc:
        importar_excel(output.getvalue(), COLUMNS)
    assert exc.value.code == "excel.formula"
