"""Streamlit presentation layer: localized views over explicitly applied session data."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
import streamlit as st

from .excel_io import ExcelValidationError, importar_excel, plantilla, reporte
from .finance import (
    EJEMPLO,
    METRICAS,
    FinancialError,
    amortizacion,
    caja,
    comparacion,
    convenciones_ratios,
    escenarios,
    inversiones,
    ratios_avanzados,
    sensibilidad,
)
from .i18n import COLUMNS, FIELDS, FORMULAS, METRIC_LABELS, column_labels, pick, text

MODULES = ("dashboard", "investments", "ratios", "cash", "loans", "forecasts", "comparison")
MONEY_LIMIT = 1e12
INPUT_CASH_COLUMNS = ["Periodo", "Ingresos", "Egresos"]
INPUT_COMPARISON_COLUMNS = ["Cuenta", "Anterior", "Actual"]
OPENING_KEYS = ("activos", "patrimonio", "inventario", "cxc", "cxp")
BASIS_KEYS = {
    "roa": "activos",
    "roe": "patrimonio",
    "asset_turn": "activos",
    "inventory_turn": "inventario",
    "receivables_turn": "cxc",
    "payables_turn": "cxp",
    "dio": "inventario",
    "dso": "cxc",
    "dpo": "cxp",
}


def initial_model() -> dict[str, Any]:
    """A fresh example dataset for one browser session, never a shared global cache."""
    return {
        "financials": dict(EJEMPLO),
        "opening": None,
        "cash": pd.DataFrame(
            {
                "Periodo": ["2026-01", "2026-02", "2026-03"],
                "Ingresos": [1000.0, 1200.0, 1500.0],
                "Egresos": [800.0, 900.0, 1000.0],
            }
        ),
        "cash_opening": 0.0,
        "investments": {"rate": 0.1, "flows": [-1000.0, 600.0, 600.0]},
        "loans": {
            "principal": 10000.0,
            "rate": 0.01,
            "term": 12,
            "method": "frances",
            "unit": "monthly",
        },
        "forecasts": {
            "sales": 100000.0,
            "cost": 60000.0,
            "expenses": 20000.0,
            "expense_growth": 0.03,
            "term": 5,
            "tax": 0.0,
            "scenarios": {
                "pessimistic": (-0.05, 0.65),
                "base": (0.05, 0.60),
                "optimistic": (0.12, 0.55),
            },
        },
        "comparison": pd.DataFrame(
            {
                "Cuenta": ["Ventas", "Costo de ventas", "Gastos", "Utilidad"],
                "Anterior": [800.0, 500.0, 200.0, 100.0],
                "Actual": [1000.0, 600.0, 250.0, 150.0],
            }
        ),
        "comparison_base": "Ventas",
        "revision": {"financials": 0, "cash": 0},
    }


def fmt(value: Any, unit: str = "money", lang: str = "es", currency: str = "PEN") -> str:
    """Render ratios as percentages, and undefined values distinctly from zero."""
    if value is None or pd.isna(value):
        return text("undefined", lang)
    number = float(value)
    if not math.isfinite(number):
        return text("undefined", lang)
    if unit == "%":
        number *= 100
    rendered = f"{number:,.2f}"
    if lang == "es":
        rendered = rendered.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    if unit == "%":
        return rendered + " %"
    if unit == "money":
        return f"{currency} {rendered}"
    if unit == "x":
        return rendered + "×"
    if unit == "days":
        return rendered + " " + text("days", lang)
    return rendered


def error_message(exc: Exception, lang: str) -> str:
    if isinstance(exc, ExcelValidationError):
        return str(exc)
    code = getattr(exc, "code", "generic")
    known = {
        "numeric",
        "range",
        "schema",
        "rows",
        "labels",
        "flows",
        "balance",
        "precision",
        "method",
        "opening",
    }
    return text("error_" + (code if code in known else "generic"), lang)


def _model() -> dict[str, Any]:
    if "of_model" not in st.session_state:
        st.session_state.of_model = initial_model()
    return st.session_state.of_model


def _reset() -> None:
    keep = {"interface_lang", "presentation_currency", "navigation", "of_epoch"}
    for key in list(st.session_state):
        if key not in keep:
            del st.session_state[key]
    st.session_state.of_epoch = st.session_state.get("of_epoch", 0) + 1
    st.session_state.of_model = initial_model()


def _go(module: str) -> None:
    st.session_state.navigation = module


def _key(name: str, lang: str) -> str:
    # Language/form resets do not erase the independently committed data model.
    return f"{name}_{lang}_{st.session_state.get('of_epoch', 0)}"


def _number(
    label: str,
    value: float,
    key: str,
    *,
    lower: float = 0.0,
    upper: float = MONEY_LIMIT,
    decimals: int = 2,
) -> float:
    return st.number_input(
        label,
        min_value=float(lower),
        max_value=float(upper),
        value=float(value),
        format=f"%.{decimals}f",
        key=key,
    )


def _metrics(items: list[tuple[str, str]], columns: int = 3) -> None:
    for offset in range(0, len(items), columns):
        for col, (label, value) in zip(
            st.columns(columns), items[offset : offset + columns], strict=False
        ):
            col.metric(label, value, border=True)


def _table(
    df: pd.DataFrame,
    lang: str,
    currency: str,
    *,
    percentages: tuple[str, ...] = (),
    integers: tuple[str, ...] = ("Periodo",),
) -> None:
    """Display copy only: exported/calculated data stays numeric and unrounded."""
    display = df.copy()
    for column in display:
        if pd.api.types.is_numeric_dtype(display[column]):
            if column in integers:
                display[column] = display[column].map(
                    lambda x: str(int(x)) if pd.notna(x) else text("undefined", lang)
                )
            else:
                unit = "%" if column in percentages else "number"
                display[column] = display[column].map(
                    lambda x, unit=unit: fmt(x, unit, lang, currency)
                )
    st.dataframe(display.rename(columns=column_labels(lang)), hide_index=True, width="stretch")


def _chart(
    df: pd.DataFrame,
    x: str,
    ys: list[str],
    lang: str,
    *,
    grouped: bool = False,
    line: bool = False,
    percent_x: bool = False,
) -> None:
    labels = column_labels(lang)
    data = df[[x, *ys]].copy()
    series = "series"
    long = data.melt(id_vars=x, var_name=series, value_name="value")
    long[series] = long[series].map(lambda name: labels.get(name, name))
    if percent_x:
        x_encoding = {
            "field": x,
            "type": "quantitative",
            "title": labels.get(x, x),
            "axis": {"format": ".0%"},
        }
    else:
        # Explicit sorting preserves entered chronological order, even for text periods.
        x_encoding = {
            "field": x,
            "type": "ordinal",
            "title": labels.get(x, x),
            "sort": data[x].tolist(),
            "axis": {"labelAngle": 0},
        }
    encoding: dict[str, Any] = {
        "x": x_encoding,
        "y": {
            "field": "value",
            "type": "quantitative",
            "title": None,
            "scale": {"zero": not line},
            "axis": {"format": ",.2f"},
        },
        "color": {
            "field": series,
            "type": "nominal",
            "title": None,
            "scale": {"range": ["#117D70", "#7691B0", "#D2923C"]},
            "legend": {"orient": "bottom"},
        },
        "tooltip": [
            {"field": x, "title": labels.get(x, x), **({"format": ".2%"} if percent_x else {})},
            {"field": series, "title": None},
            {"field": "value", "title": text("details", lang), "format": ",.2f"},
        ],
    }
    if grouped:
        encoding["xOffset"] = {"field": series}
        encoding["y"]["stack"] = None
    if len(ys) == 1:
        encoding["color"]["legend"] = None
    spec = {
        "mark": {"type": "line", "point": True}
        if line
        else {"type": "bar", "cornerRadiusTopLeft": 3, "cornerRadiusTopRight": 3},
        "encoding": encoding,
        "height": 280,
        "config": {
            "view": {"stroke": None},
            "axis": {"gridColor": "#EDF1F4", "labelColor": "#546477", "titleColor": "#546477"},
        },
    }
    st.vega_lite_chart(long, spec, width="stretch")


def _export(
    df: pd.DataFrame,
    title: str,
    filename: str,
    lang: str,
    currency: str,
    *,
    percentages: tuple[str, ...] = (),
    chart: bool = False,
    metadata: dict[str, Any] | None = None,
    row_formats: dict[int, str] | None = None,
) -> None:
    output = reporte(
        df,
        title,
        currency,
        percentages,
        chart,
        lang=lang,
        metadata=metadata or {},
        row_formats=row_formats,
        column_labels=column_labels(lang),
    )
    st.download_button(
        text("download_report", lang),
        output,
        filename,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=_key("export_" + filename, lang),
        icon=":material/download:",
        width="stretch",
    )


def _import_editor_source(default: pd.DataFrame, name: str, lang: str) -> tuple[pd.DataFrame, int]:
    draft_key = f"of_{name}_draft"
    revision_key = f"of_{name}_draft_revision"
    with st.expander(text("import_title", lang)):
        st.caption(text("import_help", lang))
        st.download_button(
            text("download_template", lang),
            plantilla(default, lang=lang, column_labels=column_labels(lang)),
            f"{name}_template.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=_key(name + "_template", lang),
        )
        upload = st.file_uploader(
            text("choose_file", lang), type=["xlsx"], key=_key(name + "_upload", lang)
        )
        if st.button(text("load_editor", lang), key=_key(name + "_load", lang)):
            if upload is None:
                st.warning(text("no_file", lang))
            else:
                try:
                    imported = importar_excel(upload.getvalue(), list(default.columns), lang=lang)
                except ExcelValidationError as exc:
                    st.error(error_message(exc, lang))
                else:
                    st.session_state[draft_key] = imported
                    st.session_state[revision_key] = st.session_state.get(revision_key, 0) + 1
                    st.success(text("import_loaded", lang))
    return st.session_state.get(draft_key, default.copy()), st.session_state.get(revision_key, 0)


def _editor(df: pd.DataFrame, name: str, revision: int, lang: str) -> pd.DataFrame:
    config = {}
    labels = column_labels(lang)
    for column in df:
        if column in ("Periodo", "Cuenta"):
            config[column] = st.column_config.TextColumn(
                labels.get(column, column), required=True, max_chars=120
            )
        else:
            config[column] = st.column_config.NumberColumn(
                labels.get(column, column),
                min_value=-MONEY_LIMIT if name == "comparison" else 0.0,
                max_value=MONEY_LIMIT,
                required=True,
                format="%.2f",
            )
    return st.data_editor(
        df,
        column_config=config,
        hide_index=True,
        num_rows="dynamic",
        key=_key(f"{name}_editor_{revision}", lang),
        width="stretch",
    )


def _warnings(warnings: list[str], lang: str) -> None:
    for warning in warnings:
        if warning in {"balance", "components", "equity_nonpositive"}:
            st.warning(text("warn_" + warning, lang))


def _dashboard(lang: str, currency: str) -> None:
    model = _model()
    st.info(
        text("demo", lang) if not any(model["revision"].values()) else text("shared", lang),
        icon=":material/info:",
    )
    financial_source = text(
        "applied_data" if model["revision"]["financials"] else "sample_data", lang
    )
    cash_source = text("applied_data" if model["revision"]["cash"] else "sample_data", lang)
    st.caption(f"{text('ratios', lang)}: {financial_source} · {text('cash', lang)}: {cash_source}")
    data = model["financials"]
    ratios, warnings = ratios_avanzados(data, model["opening"])
    cash = caja(model["cash"], model["cash_opening"])
    _warnings(warnings, lang)
    _metrics(
        [
            (pick(FIELDS, "ventas", lang), fmt(data["ventas"], lang=lang, currency=currency)),
            (pick(FIELDS, "utilidad", lang), fmt(data["utilidad"], lang=lang, currency=currency)),
            (pick(METRIC_LABELS, "current", lang), fmt(ratios["current"], "x", lang, currency)),
            (pick(METRIC_LABELS, "net", lang), fmt(ratios["net"], "%", lang, currency)),
            (pick(METRIC_LABELS, "debt", lang), fmt(ratios["debt"], "%", lang, currency)),
            (
                text("cash_closing", lang),
                fmt(cash["Saldo acumulado"].iloc[-1], lang=lang, currency=currency),
            ),
        ]
    )
    left, right = st.columns(2)
    with left:
        st.subheader(text("cash_movements", lang))
        _chart(cash, "Periodo", ["Ingresos", "Egresos"], lang, grouped=True)
    with right:
        st.subheader(text("cash_balance", lang))
        _chart(cash, "Periodo", ["Saldo acumulado"], lang, line=True)
    if (cash["Saldo acumulado"] < 0).any():
        st.warning(text("cash_negative", lang))
    st.caption(text("not_reconciled", lang))
    a, b = st.columns(2)
    a.button(text("edit_financials", lang), on_click=_go, args=("ratios",), width="stretch")
    b.button(text("edit_cash", lang), on_click=_go, args=("cash",), width="stretch")
    st.caption(
        f"{text('revision', lang)}: {text('financial_source', lang)} {model['revision']['financials']} · {text('cash_source', lang)} {model['revision']['cash']}"
    )


def _ratio_table(
    values: dict, opening: dict | None, lang: str
) -> tuple[pd.DataFrame, dict[int, str]]:
    bases = convenciones_ratios(opening)
    rows = []
    formats = {}
    for row_index, (key, _, _, unit, _) in enumerate(METRICAS):
        basis_key = BASIS_KEYS.get(key)
        basis = bases.get(basis_key, "closing") if basis_key else "closing"
        basis_label = text("basis_average" if basis == "average" else "basis_closing", lang)
        formula_basis = (
            ("promedio" if basis == "average" else "final")
            if lang == "es"
            else ("average" if basis == "average" else "closing")
        )
        # Stock-only ratios use closing balances by definition, not as a proxy.
        if not basis_key and key not in {"ccc"}:
            basis_label = pick(
                {"b": ("Cierre o resultado del periodo", "Closing balance or period income")},
                "b",
                lang,
            )
        if key == "ccc":
            basis_label = text("basis_average" if opening else "basis_closing", lang)
        value = values[key]
        row = {
            "Indicador": pick(METRIC_LABELS, key, lang),
            "Valor": value,
            "Unidad": currency_unit(unit, lang),
            "Formula": pick(FORMULAS, key, lang).format(basis=formula_basis),
            "Base de calculo": basis_label,
            "Estado": text("undefined_reason" if value is None else "valid", lang),
        }
        rows.append(row)
        formats[row_index] = (
            "0.00%" if unit == "%" else '#,##0.00"x"' if unit == "x" else "#,##0.00"
        )
    return pd.DataFrame(rows), formats


def currency_unit(unit: str, lang: str) -> str:
    if unit == "money":
        return pick({"m": ("Moneda", "Currency")}, "m", lang)
    if unit == "days":
        return text("days", lang)
    return unit


def _ratios(lang: str, currency: str) -> None:
    model = _model()
    st.caption(text("ratios_note", lang))
    with st.form(_key("ratios_form", lang)):
        st.subheader(text("closing_values", lang))
        columns = st.columns(3)
        financials = {}
        for index, (key, value) in enumerate(model["financials"].items()):
            with columns[index % 3]:
                if key == "dias":
                    financials[key] = st.number_input(
                        pick(FIELDS, key, lang),
                        min_value=1,
                        max_value=366,
                        value=int(value),
                        key=_key("ratio_" + key, lang),
                    )
                else:
                    financials[key] = _number(
                        pick(FIELDS, key, lang),
                        value,
                        _key("ratio_" + key, lang),
                        lower=-MONEY_LIMIT if key in {"patrimonio", "utilidad", "ebit"} else 0.0,
                    )
        use_opening = st.checkbox(
            text("use_opening", lang),
            value=model["opening"] is not None,
            key=_key("use_opening", lang),
        )
        # Fields stay visible so a single form submission can toggle and submit values.
        with st.expander(text("opening_values", lang), expanded=model["opening"] is not None):
            st.caption(text("opening_help", lang))
            opening_values = {}
            columns = st.columns(3)
            for index, key in enumerate(OPENING_KEYS):
                value = (model["opening"] or {}).get(key)
                with columns[index % 3]:
                    opening_values[key] = st.number_input(
                        pick(FIELDS, key, lang),
                        value=float(value) if value is not None else None,
                        key=_key("opening_" + key, lang),
                        min_value=-MONEY_LIMIT if key == "patrimonio" else 0.0,
                        max_value=MONEY_LIMIT,
                        format="%.2f",
                    )
        st.caption(text("unsaved", lang))
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        try:
            if use_opening and any(value is None for value in opening_values.values()):
                raise FinancialError("opening", "Complete los cinco saldos iniciales.")
            opening = opening_values if use_opening else None
            _, warnings = ratios_avanzados(financials, opening)
            if any(w in warnings for w in ("balance", "components")):
                st.error(text("error_title", lang) + text("error_inconsistent", lang))
                _warnings(warnings, lang)
            else:
                model["financials"] = financials
                model["opening"] = opening
                model["revision"]["financials"] += 1
                st.success(text("saved", lang))
        except FinancialError as exc:
            st.error(text("error_title", lang) + error_message(exc, lang))
    st.divider()
    st.subheader(text("applied", lang))
    results, warnings = ratios_avanzados(model["financials"], model["opening"])
    _warnings(warnings, lang)
    st.caption(text("basis_note_average" if model["opening"] else "basis_note_closing", lang))
    _metrics(
        [
            (pick(METRIC_LABELS, k, lang), fmt(results[k], unit, lang, currency))
            for k, unit in [("current", "x"), ("net", "%"), ("roe", "%")]
        ]
    )
    groups = [
        ("liquidity", range(0, 4)),
        ("solvency", range(4, 10)),
        ("profitability", range(10, 15)),
        ("efficiency", range(15, 23)),
    ]
    for tab, (_, indexes) in zip(
        st.tabs([text(name, lang) for name, _ in groups]), groups, strict=True
    ):
        with tab:
            display = pd.DataFrame(
                [
                    {
                        pick(COLUMNS, "Indicador", lang): pick(METRIC_LABELS, METRICAS[i][0], lang),
                        pick(COLUMNS, "Valor", lang): fmt(
                            results[METRICAS[i][0]], METRICAS[i][3], lang, currency
                        ),
                    }
                    for i in indexes
                ]
            )
            st.dataframe(display, hide_index=True, width="stretch")
    st.caption(text("denominator_note", lang))
    table, row_formats = _ratio_table(results, model["opening"], lang)
    with st.expander(text("assumptions", lang)):
        st.dataframe(
            table.drop(columns=["Valor", "Unidad"]).rename(columns=column_labels(lang)),
            hide_index=True,
            width="stretch",
        )
    metadata = {
        text("assumptions", lang): text(
            "basis_note_average" if model["opening"] else "basis_note_closing", lang
        ),
        **{pick(FIELDS, key, lang): value for key, value in model["financials"].items()},
    }
    for key, value in (model["opening"] or {}).items():
        metadata[text("opening_values", lang) + " · " + pick(FIELDS, key, lang)] = value
    _export(
        table,
        text("ratios", lang),
        "financial_ratios.xlsx",
        lang,
        currency,
        row_formats=row_formats,
        metadata=metadata,
    )


def _cash(lang: str, currency: str) -> None:
    model = _model()
    st.caption(text("cash_note", lang))
    draft, revision = _import_editor_source(model["cash"], "cash", lang)
    with st.form(_key("cash_form", lang)):
        st.subheader(text("table_input", lang))
        data = _editor(draft, "cash", revision, lang)
        opening = _number(
            text("opening_cash", lang),
            model["cash_opening"],
            _key("cash_opening", lang),
            lower=-MONEY_LIMIT,
        )
        st.caption(text("unsaved", lang))
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        try:
            calculated = caja(data, opening)
        except FinancialError as exc:
            st.error(text("error_title", lang) + error_message(exc, lang))
        else:
            model["cash"] = calculated[INPUT_CASH_COLUMNS].copy()
            model["cash_opening"] = opening
            model["revision"]["cash"] += 1
            st.session_state.of_cash_draft = model["cash"].copy()
            st.success(text("saved", lang))
    st.divider()
    st.subheader(text("applied", lang))
    result = caja(model["cash"], model["cash_opening"])
    _metrics(
        [
            (
                text("total_income", lang),
                fmt(result["Ingresos"].sum(), lang=lang, currency=currency),
            ),
            (
                text("total_expenses", lang),
                fmt(result["Egresos"].sum(), lang=lang, currency=currency),
            ),
            (
                text("cash_closing", lang),
                fmt(result["Saldo acumulado"].iloc[-1], lang=lang, currency=currency),
            ),
        ]
    )
    if (result["Saldo acumulado"] < 0).any():
        st.warning(text("cash_negative", lang))
    _table(result, lang, currency)
    a, b = st.columns(2)
    with a:
        _chart(result, "Periodo", ["Ingresos", "Egresos"], lang, grouped=True)
    with b:
        _chart(result, "Periodo", ["Saldo acumulado"], lang, line=True)
    _export(
        result,
        text("cash", lang),
        "cash_flow.xlsx",
        lang,
        currency,
        chart=True,
        metadata={
            text("opening_cash", lang): model["cash_opening"],
            text("assumptions", lang): text("cash_note", lang),
        },
    )


def _investments(lang: str, currency: str) -> None:
    model = _model()
    prior = model["investments"]
    st.caption(text("investment_note", lang))
    with st.form(_key("investments_form", lang)):
        rate = (
            _number(
                text("investment_rate", lang),
                prior["rate"] * 100,
                _key("investment_rate", lang),
                lower=-99.0,
                upper=1000.0,
                decimals=4,
            )
            / 100
        )
        raw = st.text_area(
            text("flows", lang),
            "; ".join(f"{flow:g}" for flow in prior["flows"]),
            help=text("flows_help", lang),
            max_chars=20000,
            key=_key("investment_flows", lang),
        )
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        try:
            flows = [float(v.strip()) for v in raw.split(";")]
        except ValueError:
            st.error(text("error_title", lang) + text("error_parse_flows", lang))
        else:
            try:
                inversiones(flows, rate)
            except FinancialError as exc:
                st.error(text("error_title", lang) + error_message(exc, lang))
            else:
                model["investments"] = {"rate": rate, "flows": flows}
                st.success(text("calculated", lang))
    st.subheader(text("applied", lang))
    saved = model["investments"]
    npv, irr, payback = inversiones(saved["flows"], saved["rate"])
    _metrics(
        [
            (text("npv", lang), fmt(npv, lang=lang, currency=currency)),
            (text("irr", lang), fmt(irr, "%", lang, currency)),
            (
                text("payback", lang),
                (fmt(payback, "number", lang, currency) + " " + text("periods", lang))
                if payback is not None
                else text("not_recovered", lang),
            ),
        ]
    )
    st.caption(text("payback_note", lang))
    if irr is None:
        st.caption(text("irr_undefined", lang))
    flows_table = pd.DataFrame({"Periodo": range(len(saved["flows"])), "Flujo": saved["flows"]})
    _chart(flows_table, "Periodo", ["Flujo"], lang)
    st.subheader(text("sensitivity", lang))
    rates = sorted(
        {min(10.0, max(-0.99, saved["rate"] + shift)) for shift in (-0.05, -0.02, 0, 0.02, 0.05)}
    )
    sensitivity_rows = []
    for candidate_rate in rates:
        try:
            sensitivity_rows.extend(sensibilidad(saved["flows"], [candidate_rate]))
        except FinancialError as exc:
            if exc.code != "range":
                raise
            sensitivity_rows.append((candidate_rate, None))
    sensitivity = pd.DataFrame(sensitivity_rows, columns=["Tasa", "VAN"])
    if sensitivity["VAN"].isna().any():
        st.warning(text("sensitivity_range", lang))
    _chart(sensitivity, "Tasa", ["VAN"], lang, line=True, percent_x=True)
    st.caption(text("sensitivity_note", lang))
    _table(sensitivity, lang, currency, percentages=("Tasa",))
    _export(
        flows_table,
        text("investments", lang),
        "investment_cashflows.xlsx",
        lang,
        currency,
        metadata={
            text("investment_rate", lang): saved["rate"] * 100,
            text("npv", lang): npv,
            text("irr", lang): fmt(irr, "%", lang, currency),
            text("payback", lang): payback,
            text("assumptions", lang): text("investment_note", lang)
            + " "
            + text("payback_note", lang),
        },
    )
    _export(
        sensitivity,
        text("sensitivity", lang),
        "npv_sensitivity.xlsx",
        lang,
        currency,
        percentages=("Tasa",),
    )


def _loans(lang: str, currency: str) -> None:
    model = _model()
    prior = model["loans"]
    st.caption(text("loan_note", lang))
    with st.form(_key("loans_form", lang)):
        a, b, c = st.columns(3)
        with a:
            principal = _number(
                text("principal", lang),
                prior["principal"],
                _key("loan_principal", lang),
                lower=0.01,
            )
        with b:
            rate = (
                _number(
                    text("rate_period", lang),
                    prior["rate"] * 100,
                    _key("loan_rate", lang),
                    upper=100.0,
                    decimals=6,
                )
                / 100
            )
        with c:
            term = st.number_input(
                text("term", lang),
                min_value=1,
                max_value=600,
                value=prior["term"],
                key=_key("loan_term", lang),
            )
        methods = ("frances", "aleman")
        method = st.radio(
            text("loan_method", lang),
            methods,
            index=methods.index(prior["method"]),
            format_func=lambda x: text("french" if x == "frances" else "german", lang),
            horizontal=True,
            key=_key("loan_method", lang),
        )
        units = ("monthly", "quarterly", "annual", "custom")
        unit = st.selectbox(
            text("period_unit", lang),
            units,
            index=units.index(prior["unit"]),
            format_func=lambda x: text(x, lang),
            key=_key("loan_unit", lang),
        )
        st.caption(text("unit_note", lang))
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        try:
            amortizacion(principal, rate, term, method)
        except FinancialError as exc:
            st.error(text("error_title", lang) + error_message(exc, lang))
        else:
            model["loans"] = {
                "principal": principal,
                "rate": rate,
                "term": term,
                "method": method,
                "unit": unit,
            }
            st.success(text("calculated", lang))
    saved = model["loans"]
    result = amortizacion(saved["principal"], saved["rate"], saved["term"], saved["method"])
    st.subheader(text("applied", lang))
    _metrics(
        [
            (
                text("first_payment", lang),
                fmt(result["Cuota"].iloc[0], lang=lang, currency=currency),
            ),
            (
                text("last_payment", lang),
                fmt(result["Cuota"].iloc[-1], lang=lang, currency=currency),
            ),
            (
                text("total_interest", lang),
                fmt(result["Interes"].sum(), lang=lang, currency=currency),
            ),
            (text("total_payment", lang), fmt(result["Cuota"].sum(), lang=lang, currency=currency)),
        ],
        columns=4,
    )
    _table(result, lang, currency)
    st.caption(text("rounding_note", lang))
    if result.attrs.get("material_final_adjustment", False):
        st.warning(text("material_final_payment", lang))
    _chart(result, "Periodo", ["Saldo final"], lang, line=True)
    _export(
        result,
        text("loans", lang),
        "loan_schedule.xlsx",
        lang,
        currency,
        metadata={
            text("principal", lang): saved["principal"],
            text("rate_period", lang): saved["rate"] * 100,
            text("term", lang): saved["term"],
            text("period_unit", lang): text(saved["unit"], lang),
            text("loan_method", lang): text(
                "french" if saved["method"] == "frances" else "german", lang
            ),
            text("assumptions", lang): text("loan_note", lang),
        },
    )


def _forecast_result(config: dict, lang: str) -> pd.DataFrame:
    tables = []
    for name, (growth, margin) in config["scenarios"].items():
        table = escenarios(
            config["sales"],
            config["cost"],
            config["expenses"],
            growth,
            margin,
            config["expense_growth"],
            config["term"],
            config["tax"],
        )
        table.insert(0, "Escenario", text(name, lang))
        tables.append(table)
    return pd.concat(tables, ignore_index=True)


def _forecasts(lang: str, currency: str) -> None:
    model = _model()
    prior = model["forecasts"]
    st.caption(text("forecast_note", lang))
    with st.form(_key("forecast_form", lang)):
        a, b, c = st.columns(3)
        with a:
            sales = _number(text("base_sales", lang), prior["sales"], _key("forecast_sales", lang))
            cost = _number(text("base_cost", lang), prior["cost"], _key("forecast_cost", lang))
        with b:
            expenses = _number(
                text("base_expenses", lang), prior["expenses"], _key("forecast_expenses", lang)
            )
            expense_growth = (
                _number(
                    text("expense_growth", lang),
                    prior["expense_growth"] * 100,
                    _key("forecast_expense_growth", lang),
                    lower=-100.0,
                    upper=100.0,
                )
                / 100
            )
        with c:
            term = st.number_input(
                text("future_periods", lang),
                min_value=1,
                max_value=20,
                value=prior["term"],
                key=_key("forecast_term", lang),
            )
            tax = (
                _number(
                    text("assumed_tax", lang),
                    prior["tax"] * 100,
                    _key("forecast_tax", lang),
                    upper=100.0,
                )
                / 100
            )
        st.caption(text("tax_note", lang))
        assumptions = {}
        for col, (name, (growth, margin)) in zip(
            st.columns(3), prior["scenarios"].items(), strict=True
        ):
            with col:
                st.subheader(text(name, lang))
                g = (
                    _number(
                        text("sales_growth", lang),
                        growth * 100,
                        _key(name + "_growth", lang),
                        lower=-100.0,
                        upper=100.0,
                    )
                    / 100
                )
                m = (
                    _number(
                        text("cost_ratio", lang),
                        margin * 100,
                        _key(name + "_cost_ratio", lang),
                        upper=100.0,
                    )
                    / 100
                )
                assumptions[name] = (g, m)
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        draft = {
            "sales": sales,
            "cost": cost,
            "expenses": expenses,
            "expense_growth": expense_growth,
            "term": term,
            "tax": tax,
            "scenarios": assumptions,
        }
        try:
            _forecast_result(draft, lang)
        except FinancialError as exc:
            st.error(text("error_title", lang) + error_message(exc, lang))
        else:
            model["forecasts"] = draft
            st.success(text("calculated", lang))
    saved = model["forecasts"]
    result = _forecast_result(saved, lang)
    st.subheader(text("applied", lang))
    _metrics(
        [
            (
                text(name, lang),
                fmt(
                    result.loc[
                        result["Escenario"] == text(name, lang), "Resultado neto estimado"
                    ].iloc[-1],
                    lang=lang,
                    currency=currency,
                ),
            )
            for name in saved["scenarios"]
        ]
    )
    st.caption(text("forecast_result", lang))
    pivot = result.pivot(
        index="Periodo", columns="Escenario", values="Resultado neto estimado"
    ).reset_index()
    _chart(pivot, "Periodo", [text(name, lang) for name in saved["scenarios"]], lang, line=True)
    _table(result, lang, currency)
    st.caption(text("forecast_base_note", lang))
    metadata = {
        text("assumed_tax", lang): saved["tax"] * 100,
        text("expense_growth", lang): saved["expense_growth"] * 100,
        text("assumptions", lang): text("forecast_note", lang)
        + " "
        + text("forecast_base_note", lang),
    }
    for name, (growth, margin) in saved["scenarios"].items():
        metadata[text(name, lang) + " · " + text("sales_growth", lang)] = growth * 100
        metadata[text(name, lang) + " · " + text("cost_ratio", lang)] = margin * 100
    _export(
        result,
        text("forecasts", lang),
        "forecast_scenarios.xlsx",
        lang,
        currency,
        metadata=metadata,
    )


def _comparison(lang: str, currency: str) -> None:
    model = _model()
    st.caption(text("comparison_note", lang))
    draft, revision = _import_editor_source(model["comparison"], "comparison", lang)
    with st.form(_key("comparison_form", lang)):
        data = _editor(draft, "comparison", revision, lang)
        # The base is editable text: new rows can be used in this same form submit.
        base = st.text_input(
            text("base_account", lang),
            value=model["comparison_base"],
            max_chars=120,
            key=_key("comparison_base", lang),
        )
        st.caption(text("comparison_base_note", lang))
        submitted = st.form_submit_button(text("apply", lang), type="primary")
    if submitted:
        try:
            calculated = comparacion(data, base.strip())
        except FinancialError as exc:
            st.error(text("error_title", lang) + error_message(exc, lang))
        else:
            model["comparison"] = calculated[INPUT_COMPARISON_COLUMNS].copy()
            model["comparison_base"] = base.strip()
            st.session_state.of_comparison_draft = model["comparison"].copy()
            st.success(text("calculated", lang))
    st.subheader(text("applied", lang))
    result = comparacion(model["comparison"], model["comparison_base"])
    percentages = ("Variacion relativa", "Vertical anterior", "Vertical actual")
    _table(result, lang, currency, percentages=percentages)
    _chart(result, "Cuenta", ["Anterior", "Actual"], lang, grouped=True)
    st.caption(text("denominator_note", lang))
    _export(
        result,
        text("comparison", lang),
        "statement_comparison.xlsx",
        lang,
        currency,
        percentages=percentages,
        chart=True,
        metadata={
            text("base_account", lang): model["comparison_base"],
            text("assumptions", lang): text("comparison_note", lang),
        },
    )


def run() -> None:
    st.set_page_config(
        page_title="OpenFinance Excel",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _model()
    lang = st.sidebar.selectbox(
        "Idioma / Language",
        ("es", "en"),
        format_func=lambda x: "Español" if x == "es" else "English",
        key="interface_lang",
    )
    st.sidebar.title("OpenFinance")
    st.sidebar.caption("EXCEL  /  v0.3.0")
    module = st.sidebar.radio(
        text("modules", lang), MODULES, format_func=lambda x: text(x, lang), key="navigation"
    )
    currency = st.sidebar.selectbox(
        text("currency", lang),
        ("PEN", "USD", "EUR", "MXN", "COP", "CLP", "ARS", "BRL"),
        key="presentation_currency",
    )
    st.sidebar.caption(text("currency_note", lang))
    st.sidebar.divider()
    st.sidebar.caption(text("session_note", lang))
    st.sidebar.button(
        text("reset", lang), on_click=_reset, width="stretch", icon=":material/restart_alt:"
    )
    st.sidebar.caption(text("privacy", lang))
    # Static CSS only; no spreadsheet/user strings are interpolated into HTML.
    st.markdown(
        """<style>
      .block-container{padding-top:2rem;max-width:1280px;padding-bottom:2rem}
      h1{letter-spacing:-.035em;color:#17324D}
      h2,h3{letter-spacing:-.015em}
      [data-testid="stMetric"]{background:#FFFFFF;border-color:#DCE5EB;border-radius:12px}
      [data-testid="stMetricLabel"]{color:#526778}
      [data-testid="stMetricValue"]{color:#17324D;letter-spacing:-.025em}
      [data-testid="stSidebar"]{border-right:1px solid #DFE7ED}
      [data-testid="stForm"]{border-color:#DCE5EB;border-radius:12px}
    </style>""",
        unsafe_allow_html=True,
    )
    st.title("OpenFinance Excel")
    st.caption(text("tagline", lang))
    st.header(text(module, lang), divider="green")
    handlers = {
        "dashboard": _dashboard,
        "investments": _investments,
        "ratios": _ratios,
        "cash": _cash,
        "loans": _loans,
        "forecasts": _forecasts,
        "comparison": _comparison,
    }
    try:
        handlers[module](lang, currency)
    except (FinancialError, ExcelValidationError) as exc:
        st.error(error_message(exc, lang))
    st.divider()
    st.caption(text("footer", lang))
