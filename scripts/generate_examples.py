"""Rebuild fictional examples through the same validated IO as the application."""

import sys
from pathlib import Path

# Allow direct execution from scripts/ without installing the local package.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from openfinance.excel_io import importar_excel, plantilla, reporte  # noqa: E402
from openfinance.finance import amortizacion, caja, comparacion  # noqa: E402


def main() -> None:
    output = ROOT / "examples"
    output.mkdir(exist_ok=True)
    cash = pd.DataFrame(
        {
            "Periodo": ["2026-01", "2026-02", "2026-03"],
            "Ingresos": [1000.0, 1200.0, 1500.0],
            "Egresos": [800.0, 900.0, 1000.0],
        }
    )
    comparison = pd.DataFrame(
        {
            "Cuenta": ["Ventas", "Costo de ventas", "Gastos", "Utilidad"],
            "Anterior": [800.0, 500.0, 200.0, 100.0],
            "Actual": [1000.0, 600.0, 250.0, 150.0],
        }
    )
    for name, table in [("plantilla_caja.xlsx", cash), ("plantilla_comparacion.xlsx", comparison)]:
        content = plantilla(table)
        pd.testing.assert_frame_equal(
            importar_excel(content, list(table)), table, check_dtype=False
        )
        (output / name).write_bytes(content)
    (output / "reporte_caja_ejemplo.xlsx").write_bytes(
        reporte(
            caja(cash, 0),
            "Flujo de caja · datos ficticios",
            "PEN",
            grafico=True,
            metadata={
                "Saldo inicial": 0,
                "Datos": "Ejemplo ficticio; no son cifras de una empresa.",
            },
        )
    )
    (output / "reporte_comparacion_ejemplo.xlsx").write_bytes(
        reporte(
            comparacion(comparison, "Ventas"),
            "Comparación · datos ficticios",
            "PEN",
            porcentajes=["Variacion relativa", "Vertical anterior", "Vertical actual"],
            grafico=True,
            metadata={"Cuenta base": "Ventas"},
        )
    )
    (output / "reporte_prestamo_ejemplo.xlsx").write_bytes(
        reporte(
            amortizacion(10000, 0.01, 12),
            "Préstamo francés · datos ficticios",
            "PEN",
            metadata={
                "Capital": 10000,
                "Tasa efectiva por periodo (%)": 1,
                "Periodos": 12,
                "Redondeo": "ROUND_HALF_UP a céntimos por periodo",
                "Cuota regular": 888.49,
                "Última cuota": 888.47,
                "Intereses totales": 661.86,
                "Cargos adicionales": "Sin comisiones, seguros ni impuestos",
            },
        )
    )
    print("5 ejemplos generados; las plantillas se reimportaron correctamente.")


if __name__ == "__main__":
    main()
