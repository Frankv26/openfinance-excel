"""Financial calculations with explicit conventions and bounded numerical work.

All rates are decimal effective rates per period. Monetary inputs must use one
currency. These functions do not read files, maintain sessions or access a network.
"""

from __future__ import annotations

import math
import unicodedata
from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Any

import pandas as pd

MAX_AMOUNT = 1e12
MAX_RESULT = 1e15
MAX_ROWS = 10_000
MAX_LABEL = 120
CENT = Decimal("0.01")
STOCK_KEYS = ("activos", "patrimonio", "inventario", "cxc", "cxp")


class FinancialError(ValueError):
    """A validation error carrying a stable code for user-interface translation."""

    def __init__(self, code: str, message: str, **params: Any) -> None:
        super().__init__(message)
        self.code = code
        self.params = params


def numero(value: Any, *, limit: float = MAX_AMOUNT) -> float:
    """Read an unambiguous finite number; booleans are never currency amounts."""
    if pd.api.types.is_bool(value):
        raise FinancialError("numeric", "Introduzca números; no valores verdadero/falso.")
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise FinancialError(
            "numeric", "Introduzca un número válido sin separadores de miles."
        ) from exc
    if not math.isfinite(result):
        raise FinancialError("numeric", "No se admiten valores vacíos, NaN o infinitos.")
    if abs(result) > limit:
        raise FinancialError(
            "range", "El importe supera el rango de cálculo admitido.", limit=limit
        )
    return result


def _result(value: float) -> float:
    return numero(value, limit=MAX_RESULT)


def _integer(value: Any, minimum: int, maximum: int) -> int:
    parsed = numero(value, limit=maximum)
    if not parsed.is_integer() or not minimum <= parsed <= maximum:
        raise FinancialError(
            "range",
            "El número de periodos debe ser un entero dentro del rango permitido.",
            minimum=minimum,
            maximum=maximum,
        )
    return int(parsed)


def division(numerator: float, denominator: float) -> float | None:
    """Undefined when the denominator is non-positive, never silently infinite."""
    return _result(numerator / denominator) if denominator > 0 else None


def _flows(values: Sequence[Any]) -> list[float]:
    if (
        isinstance(values, (str, bytes))
        or not hasattr(values, "__len__")
        or not 2 <= len(values) <= 361
    ):
        raise FinancialError(
            "flows", "Se requieren una inversión inicial y entre 1 y 360 cobros periódicos."
        )
    result = [numero(value) for value in values]
    if result[0] >= 0 or any(value < 0 for value in result[1:]):
        raise FinancialError(
            "flows", "La inversión inicial debe ser negativa y los cobros posteriores no negativos."
        )
    return result


def _discount_rate(value: Any) -> float:
    rate = numero(value)
    if not -0.99 <= rate <= 10:
        raise FinancialError(
            "range", "La tasa de descuento debe estar entre -99 % y 1000 % por periodo."
        )
    return rate


def _npv(flows: list[float], rate: float) -> float:
    """Decimal discount factors preserve near-zero-rate cancellation accuracy."""
    with localcontext() as context:
        context.prec = 50
        factor = Decimal(1) / (Decimal(1) + Decimal(str(rate)))
        discount = Decimal(1)
        total = Decimal(str(flows[0]))
        limit = Decimal(str(MAX_RESULT))
        for value in flows[1:]:
            discount *= factor
            present = Decimal(str(value)) * discount
            if present > limit:
                raise FinancialError(
                    "range", "El VAN supera el rango admitido; revise tasa y horizonte."
                )
            total += present
        return _result(float(total))


def _irr(flows: list[float]) -> float | None:
    """Unique conventional IRR by bisection in log(1+r), with bounded work.

    The log-sum-exp equation prevents numerical overflow and avoids polynomial root
    solvers. None means no positive receipt or a rate outside representable bounds.
    """
    receipts = [(i, math.log(value)) for i, value in enumerate(flows[1:], 1) if value > 0]
    if not receipts:
        return None
    log_investment = math.log(-flows[0])

    def equation(log_rate: float) -> float:
        terms = [log_value - period * log_rate for period, log_value in receipts]
        largest = max(terms)
        return (
            largest
            + math.log(math.fsum(math.exp(term - largest) for term in terms))
            - log_investment
        )

    low = math.log(2.0**-52)
    high = math.log1p(MAX_RESULT)
    if equation(low) < 0 or equation(high) > 0:
        return None
    for _ in range(160):
        middle = (low + high) / 2
        if equation(middle) > 0:
            low = middle
        else:
            high = middle
    result = math.expm1((low + high) / 2)
    return result if -1 < result <= MAX_RESULT and math.isfinite(result) else None


def inversiones(flujos: Sequence[Any], tasa: Any) -> tuple[float, float | None, float | None]:
    """NPV at t=0, conventional IRR and undiscounted linear-interpolated payback."""
    flows = _flows(flujos)
    rate = _discount_rate(tasa)
    npv = _npv(flows, rate)
    remaining = -flows[0]
    payback = None
    for period, value in enumerate(flows[1:], 1):
        if value >= remaining:
            payback = period - 1 + remaining / value
            break
        remaining -= value
    return npv, _irr(flows), payback


def sensibilidad(flujos: Sequence[Any], tasas: Sequence[Any]) -> list[tuple[float, float]]:
    """NPV sensitivity; IRR is deliberately not recalculated for every point."""
    flows = _flows(flujos)
    if not hasattr(tasas, "__len__") or not 1 <= len(tasas) <= 101:
        raise FinancialError("range", "La sensibilidad admite entre 1 y 101 tasas.")
    rates = [_discount_rate(rate) for rate in tasas]
    return [(rate, _npv(flows, rate)) for rate in rates]


def tasa_por_periodo(tasa_anual: Any, periodos_por_ano: Any) -> float:
    """Convert an effective annual rate, not a nominal APR, to an effective rate."""
    annual = numero(tasa_anual)
    periods = _integer(periodos_por_ano, 1, 366)
    if not -0.99 <= annual <= 10:
        raise FinancialError("range", "La tasa efectiva anual debe estar entre -99 % y 1000 %.")
    return math.expm1(math.log1p(annual) / periods)


# IDs are stable public identifiers; display labels may be localized by the UI.
# Stock bases are documented separately, avoiding an implicit closing-balance claim.
METRICAS = [
    ("current", "Liquidez corriente", "Current ratio", "x", "AC / PC"),
    (
        "quick",
        "Prueba ácida simplificada",
        "Simplified quick ratio",
        "x",
        "(AC - inventario - anticipos) / PC",
    ),
    ("cash", "Liquidez inmediata", "Cash ratio", "x", "Efectivo / PC"),
    ("wc", "Capital de trabajo", "Working capital", "money", "AC - PC"),
    ("debt", "Pasivo / activo", "Liabilities / assets", "%", "Pasivo / Activo final"),
    ("equity", "Patrimonio / activo", "Equity / assets", "%", "Patrimonio / Activo final"),
    ("de", "Pasivo / patrimonio", "Liabilities / equity", "x", "Pasivo / Patrimonio final"),
    (
        "fd",
        "Deuda financiera / patrimonio",
        "Financial debt / equity",
        "x",
        "Deuda financiera / Patrimonio final",
    ),
    (
        "netdebt",
        "Deuda financiera neta",
        "Net financial debt",
        "money",
        "Deuda financiera - Efectivo",
    ),
    ("coverage", "Cobertura de intereses", "Interest coverage", "x", "EBIT / Intereses"),
    ("gross", "Margen bruto", "Gross margin", "%", "(Ventas - Costo de ventas) / Ventas"),
    ("operating", "Margen operativo", "Operating margin", "%", "EBIT / Ventas"),
    ("net", "Margen neto", "Net margin", "%", "Utilidad neta / Ventas"),
    ("roa", "ROA", "ROA", "%", "Utilidad neta / Base de activos"),
    ("roe", "ROE", "ROE", "%", "Utilidad neta / Base de patrimonio"),
    ("asset_turn", "Rotación de activos", "Asset turnover", "x", "Ventas / Base de activos"),
    (
        "inventory_turn",
        "Rotación de inventario",
        "Inventory turnover",
        "x",
        "Costo de ventas / Base de inventario",
    ),
    (
        "receivables_turn",
        "Rotación de cuentas por cobrar",
        "Receivables turnover",
        "x",
        "Ventas a crédito / Base de CxC",
    ),
    (
        "payables_turn",
        "Rotación de cuentas por pagar",
        "Payables turnover",
        "x",
        "Compras a crédito / Base de CxP",
    ),
    (
        "dio",
        "Días de inventario",
        "Inventory days",
        "days",
        "Días * Base de inventario / Costo de ventas",
    ),
    ("dso", "Días de cobro", "Receivables days", "days", "Días * Base de CxC / Ventas a crédito"),
    ("dpo", "Días de pago", "Payables days", "days", "Días * Base de CxP / Compras a crédito"),
    ("ccc", "Ciclo de conversión de efectivo", "Cash conversion cycle", "days", "DIO + DSO - DPO"),
]

EJEMPLO = {
    "ac": 500,
    "pc": 250,
    "activos": 1000,
    "pasivos": 400,
    "patrimonio": 600,
    "ventas": 800,
    "utilidad": 100,
    "inventario": 150,
    "anticipos": 20,
    "efectivo": 100,
    "cxc": 200,
    "cxp": 100,
    "deuda": 200,
    "costo": 500,
    "ebit": 140,
    "intereses": 20,
    "ventas_credito": 600,
    "compras_credito": 400,
    "dias": 365,
}


def convenciones_ratios(saldos_iniciales: Mapping[str, Any] | None = None) -> dict[str, str]:
    opening = saldos_iniciales or {}
    return {
        key: "average" if key in opening and opening[key] is not None else "closing"
        for key in STOCK_KEYS
    }


def ratios_avanzados(
    datos: Mapping[str, Any], saldos_iniciales: Mapping[str, Any] | None = None
) -> tuple[dict[str, float | None], list[str]]:
    """23 metrics, using explicit stock averages when opening stocks are provided.

    Warnings never mean inputs have been repaired. The caller must display them.
    The quick ratio is the documented subtraction proxy, not a universal definition.
    """
    if not isinstance(datos, Mapping) or any(key not in datos for key in EJEMPLO):
        raise FinancialError("schema", "Faltan campos financieros obligatorios.")
    d = {key: numero(datos[key]) for key in EJEMPLO}
    if any(value < 0 for key, value in d.items() if key not in {"patrimonio", "utilidad", "ebit"}):
        raise FinancialError("range", "Activos, pasivos, ventas y gastos deben ser no negativos.")
    d["dias"] = _integer(d["dias"], 1, 366)
    opening = saldos_iniciales or {}
    if not isinstance(opening, Mapping) or any(key not in STOCK_KEYS for key in opening):
        raise FinancialError(
            "schema",
            "Los saldos iniciales deben identificar activos, patrimonio, inventario, CxC o CxP.",
        )
    stock = {key: d[key] for key in STOCK_KEYS}
    opening_values: dict[str, float] = {}
    for key, value in opening.items():
        if value is not None:
            parsed = numero(value)
            if parsed < 0 and key != "patrimonio":
                raise FinancialError(
                    "range", "Los saldos iniciales de activos deben ser no negativos."
                )
            opening_values[key] = parsed
            stock[key] = (parsed + d[key]) / 2
    warnings: list[str] = []
    if abs(d["activos"] - d["pasivos"] - d["patrimonio"]) > 0.01:
        warnings.append("balance")
    if (
        d["ac"] > d["activos"] + 0.01
        or d["pc"] > d["pasivos"] + 0.01
        or d["inventario"] + d["anticipos"] + d["efectivo"] + d["cxc"] > d["ac"] + 0.01
        or d["cxp"] > d["pc"] + 0.01
        or d["deuda"] > d["pasivos"] + 0.01
        or d["ventas_credito"] > d["ventas"] + 0.01
    ):
        warnings.append("components")
    if len(opening_values) < len(STOCK_KEYS):
        warnings.append("closing_proxy")
    equity_ok = d["patrimonio"] > 0 and opening_values.get("patrimonio", d["patrimonio"]) > 0
    if not equity_ok:
        warnings.append("equity_nonpositive")
    dio = division(d["dias"] * stock["inventario"], d["costo"])
    dso = division(d["dias"] * stock["cxc"], d["ventas_credito"])
    dpo = division(d["dias"] * stock["cxp"], d["compras_credito"])
    result = {
        "current": division(d["ac"], d["pc"]),
        "quick": division(d["ac"] - d["inventario"] - d["anticipos"], d["pc"]),
        "cash": division(d["efectivo"], d["pc"]),
        "wc": d["ac"] - d["pc"],
        "debt": division(d["pasivos"], d["activos"]),
        "equity": division(d["patrimonio"], d["activos"]),
        "de": division(d["pasivos"], d["patrimonio"]),
        "fd": division(d["deuda"], d["patrimonio"]),
        "netdebt": d["deuda"] - d["efectivo"],
        "coverage": division(d["ebit"], d["intereses"]),
        "gross": division(d["ventas"] - d["costo"], d["ventas"]),
        "operating": division(d["ebit"], d["ventas"]),
        "net": division(d["utilidad"], d["ventas"]),
        "roa": division(d["utilidad"], stock["activos"]),
        "roe": division(d["utilidad"], stock["patrimonio"]) if equity_ok else None,
        "asset_turn": division(d["ventas"], stock["activos"]),
        "inventory_turn": division(d["costo"], stock["inventario"]),
        "receivables_turn": division(d["ventas_credito"], stock["cxc"]),
        "payables_turn": division(d["compras_credito"], stock["cxp"]),
        "dio": dio,
        "dso": dso,
        "dpo": dpo,
        "ccc": None
        if any(value is None for value in (dio, dso, dpo))
        else _result(dio + dso - dpo),
    }
    return result, warnings


def ratios(
    ac: Any, pc: Any, activos: Any, pasivos: Any, patrimonio: Any, ventas: Any, utilidad: Any
) -> dict[str, float | None]:
    """Legacy five-ratio API, preserving closing-balance labels."""
    d = EJEMPLO | dict(
        ac=ac,
        pc=pc,
        activos=activos,
        pasivos=pasivos,
        patrimonio=patrimonio,
        ventas=ventas,
        utilidad=utilidad,
    )
    result, _ = ratios_avanzados(d)
    return {
        "Liquidez corriente": result["current"],
        "Endeudamiento": result["debt"],
        "Margen neto": result["net"],
        "ROA (activos finales)": result["roa"],
        "ROE (patrimonio final)": result["roe"],
    }


def _table(data: pd.DataFrame, columns: list[str], label: str) -> pd.DataFrame:
    if (
        not isinstance(data, pd.DataFrame)
        or data.columns.has_duplicates
        or any(column not in data.columns for column in columns)
    ):
        raise FinancialError("schema", "Faltan columnas requeridas o hay encabezados duplicados.")
    if not 1 <= len(data) <= MAX_ROWS:
        raise FinancialError("rows", "Se requieren entre 1 y 10 000 filas.")
    result = data.loc[:, columns].copy(deep=True).reset_index(drop=True)
    labels: list[str] = []
    for value in result[label]:
        if not pd.api.types.is_scalar(value) or pd.isna(value) or pd.api.types.is_bool(value):
            raise FinancialError(
                "labels", "Las etiquetas no deben estar vacías ni contener valores booleanos."
            )
        if isinstance(value, (float, int)):
            numero(value)
        text = unicodedata.normalize("NFC", str(value).strip())
        if (
            not text
            or len(text) > MAX_LABEL
            or any(unicodedata.category(char) == "Cc" for char in text)
        ):
            raise FinancialError(
                "labels", "Use etiquetas de 1 a 120 caracteres sin saltos de línea."
            )
        labels.append(text)
    if len(set(value.casefold() for value in labels)) != len(labels):
        raise FinancialError("labels", "Las etiquetas deben ser únicas.")
    result[label] = labels
    for column in columns:
        if column != label:
            result[column] = result[column].map(numero)
    return result


def caja(tabla: pd.DataFrame, saldo_inicial: Any = 0) -> pd.DataFrame:
    """Cash movement in supplied row order, with finite validated amounts."""
    result = _table(tabla, ["Periodo", "Ingresos", "Egresos"], "Periodo")
    opening = numero(saldo_inicial)
    if (result[["Ingresos", "Egresos"]] < 0).any().any():
        raise FinancialError(
            "range", "Ingresos y egresos se introducen como importes no negativos."
        )
    result["Flujo neto"] = result["Ingresos"] - result["Egresos"]
    running = Decimal(str(opening))
    balances = []
    for inflow, outflow in zip(result["Ingresos"], result["Egresos"], strict=True):
        running += Decimal(str(inflow)) - Decimal(str(outflow))
        balances.append(_result(float(running)))
    result["Saldo acumulado"] = balances
    for column in ("Ingresos", "Egresos", "Flujo neto"):
        _result(math.fsum(result[column]))
    return result


def amortizacion(capital: Any, tasa: Any, periodos: Any, sistema: str = "frances") -> pd.DataFrame:
    """French/German end-of-period schedule with cent-rounded cash payments.

    Uses Decimal ROUND_HALF_UP for interest and principal. The final payment settles
    the exact remaining cent balance. Rejects regimes where cent rounding prevents
    amortization. Larger final differences are exposed explicitly in metadata.
    """
    amount = numero(capital)
    rate = numero(tasa)
    periods = _integer(periodos, 1, 600)
    if amount <= 0 or not 0 <= rate <= 1:
        raise FinancialError(
            "range", "Capital positivo y tasa efectiva por periodo entre 0 % y 100 %."
        )
    if sistema not in {"frances", "aleman"}:
        raise FinancialError("method", "Seleccione el sistema francés o alemán.")
    principal = Decimal(str(amount))
    if principal != principal.quantize(CENT) or principal < CENT:
        raise FinancialError(
            "precision", "El capital debe tener como máximo dos decimales y ser al menos 0,01."
        )
    decimal_rate = Decimal(str(rate))
    rows: list[tuple[Any, ...]] = []
    with localcontext() as context:
        context.prec = 50
        discount = Decimal(1) / (Decimal(1) + decimal_rate)
        factor = Decimal(0)
        discounted = discount
        for _ in range(periods):
            factor += discounted
            discounted *= discount
        payment = (principal / factor).quantize(CENT, rounding=ROUND_HALF_UP)
        principal_payment = (principal / periods).quantize(CENT, rounding=ROUND_HALF_UP)
        balance = principal
        for period in range(1, periods + 1):
            interest = (balance * decimal_rate).quantize(CENT, rounding=ROUND_HALF_UP)
            if period == periods:
                repayment = balance
            else:
                repayment = payment - interest if sistema == "frances" else principal_payment
                repayment = min(balance, repayment)
                if repayment <= 0 and balance > 0:
                    raise FinancialError(
                        "precision",
                        "El redondeo a céntimos impide amortizar este préstamo; reduzca tasa o plazo.",
                    )
            installment = interest + repayment
            next_balance = balance - repayment
            rows.append(
                (
                    period,
                    float(balance),
                    float(installment),
                    float(interest),
                    float(repayment),
                    float(next_balance),
                )
            )
            balance = next_balance
        final_adjustment = (
            Decimal(str(rows[-1][2])) - payment
            if sistema == "frances"
            else Decimal(str(rows[-1][4])) - principal_payment
        )
        rounding_limit = max(
            Decimal("1.00"),
            (payment if sistema == "frances" else principal_payment) * Decimal("0.05"),
        )
    result = pd.DataFrame(
        rows,
        columns=["Periodo", "Saldo inicial", "Cuota", "Interes", "Amortizacion", "Saldo final"],
    )
    for column in ("Cuota", "Interes", "Amortizacion"):
        _result(math.fsum(result[column]))
    result.attrs.update(
        rounding="ROUND_HALF_UP",
        final_payment_adjusted=final_adjustment != 0,
        regular_payment=float(payment) if sistema == "frances" else None,
        final_adjustment=float(final_adjustment),
        material_final_adjustment=abs(final_adjustment) > rounding_limit,
    )
    return result


def escenarios(
    ventas: Any,
    costos: Any,
    gastos: Any,
    crecimiento: Any,
    margen_costo: Any,
    crec_gastos: Any,
    periodos: Any,
    impuesto: Any,
) -> pd.DataFrame:
    """Simplified income forecast, not cash flow and not a tax calculation.

    The explicit tax assumption applies only to positive model income; no loss
    carryforward, financing, depreciation schedule or jurisdiction is inferred.
    """
    sales, cost, expense = (numero(value) for value in (ventas, costos, gastos))
    growth, cost_margin, expense_growth, tax = (
        numero(value) for value in (crecimiento, margen_costo, crec_gastos, impuesto)
    )
    periods = _integer(periodos, 1, 20)
    if (
        min(sales, cost, expense) < 0
        or not -1 <= growth <= 1
        or not -1 <= expense_growth <= 1
        or not 0 <= cost_margin <= 1
        or not 0 <= tax <= 1
    ):
        raise FinancialError(
            "range",
            "Revise importes, crecimientos (-100 % a 100 %), margen e impuesto (0 % a 100 %).",
        )
    rows = []
    for period in range(periods + 1):
        projected_sales = _result(sales * (1 + growth) ** period)
        projected_cost = cost if period == 0 else _result(projected_sales * cost_margin)
        projected_expense = _result(expense * (1 + expense_growth) ** period)
        pretax = _result(projected_sales - projected_cost - projected_expense)
        tax_expense = _result(max(0, pretax) * tax)
        rows.append(
            (
                period,
                projected_sales,
                projected_cost,
                projected_expense,
                pretax,
                tax_expense,
                _result(pretax - tax_expense),
            )
        )
    return pd.DataFrame(
        rows,
        columns=[
            "Periodo",
            "Ventas",
            "Costo de ventas",
            "Gastos",
            "Resultado antes de impuesto",
            "Impuesto estimado",
            "Resultado neto estimado",
        ],
    )


def comparacion(tabla: pd.DataFrame, base: str) -> pd.DataFrame:
    """Absolute and relative change; non-positive bases yield undefined ratios."""
    result = _table(tabla, ["Cuenta", "Anterior", "Actual"], "Cuenta")
    if not isinstance(base, str) or base not in result["Cuenta"].values:
        raise FinancialError("labels", "Seleccione una cuenta base presente en la tabla.")
    prior_base, current_base = result.loc[result["Cuenta"] == base, ["Anterior", "Actual"]].iloc[0]
    result["Variacion absoluta"] = [
        _result(current - prior)
        for prior, current in zip(result["Anterior"], result["Actual"], strict=True)
    ]
    result["Variacion relativa"] = [
        division(current - prior, prior)
        for prior, current in zip(result["Anterior"], result["Actual"], strict=True)
    ]
    result["Vertical anterior"] = [division(value, prior_base) for value in result["Anterior"]]
    result["Vertical actual"] = [division(value, current_base) for value in result["Actual"]]
    return result
