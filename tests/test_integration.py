"""Cross-module and report regressions found during release integration."""

import io
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from openfinance.excel_io import importar_excel, plantilla, reporte
from openfinance.finance import caja

APP = Path(__file__).resolve().parents[1] / "app.py"


def start():
    return AppTest.from_file(str(APP), default_timeout=20).run()


def apply(at):
    return (
        next(b for b in at.button if b.label in {"Aplicar y calcular", "Apply and calculate"})
        .click()
        .run()
    )


def test_independent_sessions_do_not_share_financial_data():
    first = start()
    first.radio(key="navigation").set_value("ratios").run()
    first.number_input(key="ratio_ventas_es_0").set_value(1600.0)
    apply(first)
    second = start()
    assert second.session_state["of_model"]["financials"]["ventas"] == 800
    assert first.session_state["of_model"]["financials"]["ventas"] == 1600


def test_editor_changes_apply_once_and_survive_navigation():
    at = start()
    at.radio(key="navigation").set_value("cash").run()
    at.session_state["cash_editor_0_es_0"] = {
        "edited_rows": {0: {"Ingresos": 1100.0}},
        "added_rows": [],
        "deleted_rows": [],
    }
    apply(at)
    assert not at.exception and not at.error
    assert at.session_state["of_model"]["cash"]["Ingresos"].iloc[0] == 1100.0
    apply(at)
    assert at.session_state["of_model"]["cash"]["Ingresos"].iloc[0] == 1100.0
    at.radio(key="navigation").set_value("dashboard").run()
    assert next(m.value for m in at.metric if m.label == "Saldo final de caja") == "PEN 1.100,00"
    at.radio(key="navigation").set_value("cash").run()
    apply(at)
    assert at.session_state["of_model"]["cash"]["Ingresos"].iloc[0] == 1100.0


def test_report_reimport_keeps_cash_opening_assumption_explicit():
    table = pd.DataFrame(
        {"Periodo": ["P1", "P2"], "Ingresos": [100.0, 200.0], "Egresos": [60.0, 150.0]}
    )
    expected = caja(table, 120.0)
    data = reporte(expected, "Caja", "PEN", metadata={"Saldo inicial": 120.0})
    imported = importar_excel(data, ["Periodo", "Ingresos", "Egresos"])
    pd.testing.assert_frame_equal(caja(imported, 120.0), expected, check_dtype=False)
    assert load_workbook(io.BytesIO(data))["Supuestos"]["B6"].value is not None
    # Import does not silently treat closing balances as a new opening balance.
    assert caja(imported, 0.0)["Saldo acumulado"].iloc[-1] == 90.0


def test_ui_import_upload_to_editor_then_apply_updates_dashboard():
    at = start()
    at.radio(key="navigation").set_value("cash").run()
    incoming = pd.DataFrame({"Periodo": ["2026-04"], "Ingresos": [350.0], "Egresos": [40.0]})
    # AppTest has no upload driver. Replace only the bytes-bearing widget,
    # leaving the actual parser, data editor, validation and session flow active.
    with patch("streamlit.file_uploader", return_value=io.BytesIO(plantilla(incoming))):
        next(b for b in at.button if b.label == "Cargar en el editor").click().run()
        apply(at)
    assert not at.error and not at.exception
    at.radio(key="navigation").set_value("dashboard").run()
    assert next(m.value for m in at.metric if m.label == "Saldo final de caja") == "PEN 310,00"


def test_ui_ratio_report_contains_input_values_and_numeric_percentages():
    captured = []
    from openfinance import ui

    original = ui.reporte

    def capture(*args, **kwargs):
        data = original(*args, **kwargs)
        captured.append(data)
        return data

    at = start()
    with patch("openfinance.ui.reporte", side_effect=capture):
        at.radio(key="navigation").set_value("ratios").run()
    assert captured and not at.error and not at.exception
    book = load_workbook(io.BytesIO(captured[-1]))
    notes = dict(book["Supuestos"].iter_rows(min_row=2, values_only=True))
    assert notes["Activo total"] == 1000
    rows = list(book["Datos"].iter_rows(values_only=True))
    margin_row = next(r for r in rows[1:] if r[0] == "Margen neto")
    assert margin_row[1] == 0.125


def test_loan_form_applies_periodic_rate_without_scaling_error():
    at = start()
    at.radio(key="navigation").set_value("loans").run()
    at.number_input(key="loan_principal_es_0").set_value(1200.0)
    at.number_input(key="loan_rate_es_0").set_value(0.0)
    apply(at)
    assert not at.error and not at.exception
    values = {metric.label: metric.value for metric in at.metric}
    assert values["Primera cuota"] == "PEN 100,00"
    assert values["Intereses totales"] == "PEN 0,00"
    at.radio(key="navigation").set_value("dashboard").run()
    at.radio(key="navigation").set_value("loans").run()
    assert at.number_input(key="loan_principal_es_0").value == 1200.0


def test_forecast_form_converts_percent_inputs_consistently():
    at = start()
    at.radio(key="navigation").set_value("forecasts").run()
    for key, value in {
        "forecast_sales": 200.0,
        "forecast_cost": 80.0,
        "forecast_expenses": 20.0,
        "forecast_expense_growth": 0.0,
        "forecast_tax": 25.0,
        "base_growth": 0.0,
        "base_cost_ratio": 50.0,
    }.items():
        at.number_input(key=key + "_es_0").set_value(value)
    at.number_input(key="forecast_term_es_0").set_value(1)
    apply(at)
    assert not at.error and not at.exception
    assert next(m.value for m in at.metric if m.label == "Base") == "PEN 60,00"


def test_comparison_form_applies_edited_current_values():
    at = start()
    at.radio(key="navigation").set_value("comparison").run()
    at.session_state["comparison_editor_0_es_0"] = {
        "edited_rows": {0: {"Actual": 1200.0}},
        "added_rows": [],
        "deleted_rows": [],
    }
    apply(at)
    assert not at.error and not at.exception
    assert at.session_state["of_model"]["comparison"]["Actual"].iloc[0] == 1200.0
    data = at.dataframe[-1].value
    assert data.loc[1, "Vertical actual"] == "50,00 %"
