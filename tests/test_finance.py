"""Independent examples, accounting invariants and regression tests for v0.3."""

import math
from decimal import Decimal

import numpy as np
import pandas as pd
import pytest

from openfinance.finance import (
    EJEMPLO,
    METRICAS,
    FinancialError,
    amortizacion,
    caja,
    comparacion,
    convenciones_ratios,
    escenarios,
    inversiones,
    numero,
    ratios_avanzados,
    sensibilidad,
    tasa_por_periodo,
)


def cents(value):
    return Decimal(str(value))


@pytest.mark.parametrize(
    "value",
    [True, False, np.bool_(True), None, "", "1,000", math.nan, math.inf, -math.inf, complex(1, 1)],
)
def test_reject_nonfinite_ambiguous_and_boolean_amounts(value):
    with pytest.raises(FinancialError):
        numero(value)


def test_cash_flow_example_and_no_input_mutation():
    original = pd.DataFrame(
        {
            "Periodo": ["Enero", "Febrero", "Marzo"],
            "Ingresos": [1000, 1200, 1500],
            "Egresos": [800, 900, 1000],
        }
    )
    snapshot = original.copy(deep=True)
    result = caja(original, 50)
    assert list(result["Saldo acumulado"]) == [250, 550, 1050]
    pd.testing.assert_frame_equal(original, snapshot)


@pytest.mark.parametrize("label", ["", "  ", None, "x" * 121, "a\nb", True])
def test_cash_labels_rejected(label):
    with pytest.raises(FinancialError):
        caja(pd.DataFrame({"Periodo": [label], "Ingresos": [1], "Egresos": [0]}))


@pytest.mark.parametrize("labels", [[" A", "A "], ["Enero", "enero"], ["é", "e\u0301"]])
def test_normalized_duplicate_labels_rejected(labels):
    with pytest.raises(FinancialError):
        caja(pd.DataFrame({"Periodo": labels, "Ingresos": [1, 2], "Egresos": [0, 0]}))


@pytest.mark.parametrize(
    "data",
    [
        pd.DataFrame([["A", 1, 2, 0]], columns=["Periodo", "Ingresos", "Ingresos", "Egresos"]),
        pd.DataFrame({"Periodo": ["A"], "Ingresos": [True], "Egresos": [0]}),
        pd.DataFrame({"Periodo": ["A"], "Ingresos": [-1], "Egresos": [0]}),
    ],
)
def test_cash_schema_and_amount_validation(data):
    with pytest.raises(FinancialError):
        caja(data)


def test_cash_decimal_accumulation_reconciles():
    frame = pd.DataFrame(
        {
            "Periodo": [str(i) for i in range(1000)],
            "Ingresos": [0.1] * 1000,
            "Egresos": [0.03] * 1000,
        }
    )
    assert caja(frame)["Saldo acumulado"].iloc[-1] == 70


def test_cash_row_limit():
    frame = pd.DataFrame({"Periodo": range(10001), "Ingresos": 1, "Egresos": 0})
    with pytest.raises(FinancialError):
        caja(frame)


def test_investment_independent_quadratic_example():
    npv, irr, payback = inversiones([-1000, 600, 600], 0.1)
    assert npv == pytest.approx(-1000 + 600 / 1.1 + 600 / (1.1**2), abs=1e-9)
    # y=(1+r) solves 1000y²-600y-600=0; not the implementation algorithm.
    assert irr == pytest.approx((600 + math.sqrt(600**2 + 4 * 1000 * 600)) / 2000 - 1, abs=1e-12)
    assert payback == pytest.approx(1 + 400 / 600)


def test_investment_reference_example():
    # numpy-financial documentation example; external expected result.
    assert inversiones([-40000, 5000, 8000, 12000, 30000], 0.08)[0] == pytest.approx(
        3065.222668, abs=1e-5
    )
    assert inversiones([-100, 39, 59, 55, 20], 0.1)[1] == pytest.approx(0.2809484212, abs=1e-9)


def test_irr_negative_and_zero_return():
    assert inversiones([-100, 80], 0.1)[1] == pytest.approx(-0.2, abs=1e-12)
    assert inversiones([-100, 100], 0)[1] == pytest.approx(0, abs=1e-12)
    assert inversiones([-100, 0, 0], 0.1) == (-100, None, None)


def test_irr_long_horizon_independent_closed_form():
    flows = [-1000] + [0] * 359 + [2000]
    irr = inversiones(flows, 0.01)[1]
    assert irr == pytest.approx(math.expm1(math.log(2) / 360), abs=1e-12)


def test_irr_scale_invariance_and_residual():
    flows = [-90000, 12000, 32000, 51000, 14000]
    irr = inversiones(flows, 0.1)[1]
    assert inversiones([value / 1000 for value in flows], 0.1)[1] == pytest.approx(irr, abs=1e-12)
    assert abs(math.fsum(value / (1 + irr) ** i for i, value in enumerate(flows))) < 1e-7


@pytest.mark.parametrize(
    "flows,rate",
    [
        ([-100, -10, 130], 0.1),
        ([100, 20], 0.1),
        ([-100], 0.1),
        ([-1] + [1] * 361, 0.1),
        ([-100, 200], -1),
        ([-100, True], 0.1),
    ],
)
def test_investment_reject_unsupported_flows(flows, rate):
    with pytest.raises(FinancialError):
        inversiones(flows, rate)


def test_discount_overflow_reports_error_instead_of_infinity():
    with pytest.raises(FinancialError):
        inversiones([-100, 0] + [1] * 359, -0.99)


def test_sensitivity_decreasing_and_initial_time():
    values = sensibilidad([-1000, 600, 600], [0, 0.1, 0.2])
    assert values[0][1] == pytest.approx(200)
    assert values[0][1] > values[1][1] > values[2][1]


def test_effective_annual_conversion_is_not_nominal_division():
    periodic = tasa_por_periodo(0.12, 12)
    assert (1 + periodic) ** 12 - 1 == pytest.approx(0.12)
    assert periodic != 0.12 / 12


def test_23_ratios_known_values_and_closing_disclosure():
    result, warnings = ratios_avanzados(EJEMPLO)
    assert len(result) == len(METRICAS) == 23
    assert result["current"] == 2
    assert result["quick"] == 1.32
    assert result["debt"] == 0.4
    assert result["net"] == 0.125
    assert result["roe"] == pytest.approx(1 / 6)
    assert result["ccc"] == pytest.approx(139.9166666667)
    assert warnings == ["closing_proxy"]


def test_ratios_do_not_depend_on_dictionary_order():
    reverse = dict(reversed(list(EJEMPLO.items())))
    assert ratios_avanzados(reverse) == ratios_avanzados(EJEMPLO)


def test_explicit_opening_balances_use_average_and_closing_solvency():
    opening = {"activos": 800, "patrimonio": 400, "inventario": 100, "cxc": 100, "cxp": 80}
    result, warnings = ratios_avanzados(EJEMPLO, opening)
    assert result["roa"] == pytest.approx(100 / 900)
    assert result["roe"] == pytest.approx(100 / 500)
    assert result["inventory_turn"] == pytest.approx(500 / 125)
    assert result["receivables_turn"] == pytest.approx(600 / 150)
    assert result["payables_turn"] == pytest.approx(400 / 90)
    assert result["debt"] == 0.4
    assert not warnings
    assert set(convenciones_ratios(opening).values()) == {"average"}


def test_zero_opening_stock_is_not_mistaken_for_missing():
    result, _ = ratios_avanzados(EJEMPLO, {"activos": 0})
    assert result["roa"] == pytest.approx(0.2)
    assert convenciones_ratios({"activos": 0})["activos"] == "average"


def test_roe_with_negative_starting_equity_is_undefined():
    result, warnings = ratios_avanzados(EJEMPLO, {"patrimonio": -100})
    assert result["roe"] is None
    assert "equity_nonpositive" in warnings


@pytest.mark.parametrize(
    "field,metric",
    [("pc", "current"), ("ventas", "net"), ("patrimonio", "roe"), ("intereses", "coverage")],
)
def test_nonpositive_ratio_denominators_undefined(field, metric):
    assert ratios_avanzados(EJEMPLO | {field: 0})[0][metric] is None


def test_inconsistent_components_are_explicit_warnings():
    _, warnings = ratios_avanzados(EJEMPLO | {"activos": 900, "inventario": 501})
    assert "balance" in warnings
    assert "components" in warnings


def test_tiny_denominator_cannot_return_infinity():
    with pytest.raises(FinancialError):
        ratios_avanzados(EJEMPLO | {"pc": 1e-320})


def test_missing_financial_field_is_friendly_validation_error():
    with pytest.raises(FinancialError) as caught:
        ratios_avanzados({"ventas": 10})
    assert caught.value.code == "schema"


@pytest.mark.parametrize("system", ["frances", "aleman"])
@pytest.mark.parametrize("rate", [0, 0.01, 0.05])
def test_loan_cent_accounting_invariants(system, rate):
    schedule = amortizacion(10000, rate, 12, system)
    assert sum(cents(v) for v in schedule["Amortizacion"]) == Decimal("10000")
    assert schedule["Saldo final"].iloc[-1] == 0
    previous = Decimal("10000")
    for row in schedule.itertuples(index=False, name=None):
        period, opening, installment, interest, repayment, closing = row
        assert cents(opening) == previous
        assert cents(installment) == cents(interest) + cents(repayment)
        assert cents(closing) == cents(opening) - cents(repayment)
        for value in row[1:]:
            assert cents(value) == cents(value).quantize(Decimal(".01"))
        previous = cents(closing)


def test_french_loan_cent_reference_and_final_adjustment():
    result = amortizacion(10000, 0.01, 12)
    assert result["Cuota"].iloc[0] == 888.49
    assert result["Interes"].iloc[0] == 100
    assert result["Amortizacion"].iloc[0] == 788.49
    assert result["Cuota"].iloc[-1] == 888.47
    assert sum(cents(v) for v in result["Interes"]) == Decimal("661.86")
    assert result.attrs["final_adjustment"] == -0.02


def test_german_loan_independent_interest_total():
    # 12000 / 12 = 1000 principal per period: interest .01 * sum(12000..1000).
    result = amortizacion(12000, 0.01, 12, "aleman")
    assert result["Interes"].sum() == 780
    assert result["Cuota"].iloc[0] == 1120
    assert result["Cuota"].iloc[-1] == 1010


def test_near_zero_rate_regression():
    result = amortizacion(10000, 1e-14, 12)
    assert result["Cuota"].iloc[0] == 833.33
    assert result["Cuota"].iloc[-1] == 833.37
    assert result["Interes"].sum() == 0


def test_long_loan_validates_and_discloses_adjustment():
    schedule = amortizacion(10000, 0.001, 360)
    assert schedule["Saldo final"].iloc[-1] == 0
    assert schedule.attrs["final_payment_adjusted"]


@pytest.mark.parametrize(
    "principal,rate,periods",
    [
        (10000, 10, 600),
        (10000, 1, 600),
        (10000, -0.01, 12),
        (0, 0.01, 12),
        (100, 0.01, True),
        (100, 0.01, 12.5),
        (100, 0.01, 601),
        (0.001, 0.01, 2),
        (100.001, 0.01, 12),
    ],
)
def test_loan_rejects_unsupported_or_nonamortizing_regimes(principal, rate, periods):
    with pytest.raises(FinancialError):
        amortizacion(principal, rate, periods)


def test_forecast_reference_and_no_tax_on_loss():
    result = escenarios(100, 60, 20, 0.1, 0.6, 0.05, 2, 0.3)
    assert result["Ventas"].tolist() == pytest.approx([100, 110, 121])
    assert result["Resultado neto estimado"].iloc[1] == pytest.approx((110 - 66 - 21) * 0.7)
    assert escenarios(100, 90, 20, 0, 0.9, 0, 1, 0.3)["Impuesto estimado"].tolist() == [0, 0]


def test_forecast_rejects_growth_output_overflow():
    with pytest.raises(FinancialError):
        escenarios(1e12, 0, 0, 1, 0, 0, 20, 0)


def test_comparison_percent_definition_and_input_immutability():
    source = pd.DataFrame(
        {"Cuenta": ["Ventas", "Costo"], "Anterior": [100, 50], "Actual": [120, 72]}
    )
    snapshot = source.copy(deep=True)
    result = comparacion(source, "Ventas")
    assert result["Variacion relativa"].iloc[0] == 0.2
    assert result["Vertical actual"].iloc[1] == 0.6
    pd.testing.assert_frame_equal(source, snapshot)


def test_comparison_zero_or_negative_base_is_undefined():
    result = comparacion(
        pd.DataFrame({"Cuenta": ["Ventas", "Costo"], "Anterior": [0, -50], "Actual": [120, 72]}),
        "Ventas",
    )
    assert result["Variacion relativa"].isna().all()
    assert result["Vertical anterior"].isna().all()


def test_comparison_extreme_denominator_no_infinite_output():
    with pytest.raises(FinancialError):
        comparacion(
            pd.DataFrame({"Cuenta": ["Ventas"], "Anterior": [1e-320], "Actual": [1]}), "Ventas"
        )


def test_npv_zero_rate_preserves_exact_cancellation_at_large_amounts():
    assert inversiones([-1e12, 1e12], 0)[0] == 0


def test_npv_near_zero_rate_keeps_small_present_value_difference():
    expected = -Decimal("1e12") + Decimal("1e12") / (1 + Decimal("1e-14"))
    assert inversiones([-1e12, 1e12], 1e-14)[0] == pytest.approx(float(expected), abs=1e-12)
