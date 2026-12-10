"""Behavioral UI regressions, executed by Streamlit's real script runner."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def start() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=20).run()


def apply(at: AppTest) -> AppTest:
    return (
        next(
            button
            for button in at.button
            if button.label in {"Aplicar y calcular", "Apply and calculate"}
        )
        .click()
        .run()
    )


def values(at: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in at.metric}


@pytest.mark.parametrize("lang", ["es", "en"])
@pytest.mark.parametrize(
    "module", ["dashboard", "investments", "ratios", "cash", "loans", "forecasts", "comparison"]
)
def test_each_module_renders_with_real_streamlit(lang, module):
    at = start()
    at.selectbox(key="interface_lang").set_value(lang).run()
    at.radio(key="navigation").set_value(module).run()
    assert not at.exception
    assert not at.error
    # Reports really execute the XLSX exporter during rendering.
    if module != "dashboard":
        assert at.get("download_button")


def test_applied_financial_data_reaches_dashboard_and_survives_language_change():
    at = start()
    at.radio(key="navigation").set_value("ratios").run()
    at.number_input(key="ratio_ventas_es_0").set_value(900.0)
    apply(at)
    assert not at.error and not at.exception
    at.radio(key="navigation").set_value("dashboard").run()
    assert values(at)["Ventas netas"] == "PEN 900,00"
    assert values(at)["Margen neto"] == "11,11 %"
    at.selectbox(key="interface_lang").set_value("en").run()
    assert values(at)["Net sales"] == "PEN 900.00"
    at.radio(key="navigation").set_value("ratios").run()
    assert at.number_input(key="ratio_ventas_en_0").value == 900.0


def test_inconsistent_balance_is_rejected_without_corrupting_shared_data():
    at = start()
    at.radio(key="navigation").set_value("ratios").run()
    at.number_input(key="ratio_activos_es_0").set_value(999.0)
    apply(at)
    assert at.error
    assert not at.exception
    assert at.session_state["of_model"]["financials"]["activos"] == 1000.0
    assert at.session_state["of_model"]["revision"]["financials"] == 0


def test_opening_balances_change_return_basis_and_persist():
    at = start()
    at.radio(key="navigation").set_value("ratios").run()
    at.checkbox(key="use_opening_es_0").check()
    assert at.number_input(key="opening_activos_es_0").value is None
    apply(at)
    assert at.error and not at.exception
    assert at.session_state["of_model"]["opening"] is None
    for field, value in {
        "activos": 800.0,
        "patrimonio": 400.0,
        "inventario": 100.0,
        "cxc": 100.0,
        "cxp": 80.0,
    }.items():
        at.number_input(key="opening_" + field + "_es_0").set_value(value)
    apply(at)
    assert not at.exception and not at.error
    assert values(at)["ROE"] == "20,00 %"
    at.radio(key="navigation").set_value("dashboard").run()
    at.radio(key="navigation").set_value("ratios").run()
    assert at.checkbox(key="use_opening_es_0").value is True
    assert at.number_input(key="opening_patrimonio_es_0").value == 400.0


def test_cash_opening_balance_updates_shared_dashboard():
    at = start()
    at.radio(key="navigation").set_value("cash").run()
    at.number_input(key="cash_opening_es_0").set_value(100.0)
    apply(at)
    assert not at.exception and not at.error
    at.radio(key="navigation").set_value("dashboard").run()
    assert values(at)["Saldo final de caja"] == "PEN 1.100,00"
    assert any(
        caption.value == "Análisis financiero: Datos de ejemplo · Flujo de caja: Datos aplicados"
        for caption in at.caption
    )


def test_invalid_investment_keeps_last_applied_model_and_explicit_error():
    at = start()
    at.radio(key="navigation").set_value("investments").run()
    at.text_area(key="investment_flows_es_0").set_value("-1000; broken; 600")
    apply(at)
    assert at.error
    assert not at.exception
    assert at.session_state["of_model"]["investments"]["flows"] == [-1000.0, 600.0, 600.0]
    assert values(at)["Valor actual neto"] == "PEN 41,32"
    assert any(header.value == "Resultados de los datos aplicados" for header in at.subheader)


def test_currency_label_does_not_convert_amounts():
    at = start()
    at.selectbox(key="presentation_currency").set_value("USD").run()
    assert values(at)["Ventas netas"] == "USD 800,00"
    assert at.session_state["of_model"]["financials"]["ventas"] == 800


def test_forecast_tax_is_zero_explicit_assumption():
    at = start()
    at.radio(key="navigation").set_value("forecasts").run()
    assert at.number_input(key="forecast_tax_es_0").value == 0.0
    assert any("supuesto editable" in caption.value for caption in at.caption)


def test_reset_discards_applied_session_values_and_rebuilds_forms():
    at = start()
    at.radio(key="navigation").set_value("cash").run()
    at.number_input(key="cash_opening_es_0").set_value(100.0)
    apply(at)
    next(button for button in at.button if button.label == "Restablecer ejemplos").click().run()
    assert not at.exception
    assert at.number_input(key="cash_opening_es_1").value == 0.0
    assert at.session_state["of_model"]["revision"]["cash"] == 0


def test_optional_sensitivity_overflow_keeps_valid_main_results():
    at = start()
    at.radio(key="navigation").set_value("investments").run()
    at.number_input(key="investment_rate_es_0").set_value(0.0)
    at.text_area(key="investment_flows_es_0").set_value(
        "; ".join(["-1000000000000"] + ["1000000000000"] * 360)
    )
    apply(at)
    assert not at.exception and not at.error
    assert any("fuera del rango" in warning.value for warning in at.warning)
    assert len(at.metric) == 3
    assert len(at.get("download_button")) == 2
