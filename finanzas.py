import math
import numpy_financial as nf


def inversiones(flujos, tasa):
    """Flujos periódicos, incluyendo inversión inicial en t=0."""
    flujos = [float(x) for x in flujos]
    if len(flujos) < 2 or not all(map(math.isfinite, flujos)) or not math.isfinite(tasa) or tasa <= -1:
        raise ValueError('Flujos o tasa inválidos.')
    if flujos[0] >= 0 or any(x < 0 for x in flujos[1:]):
        raise ValueError('Esta versión requiere inversión inicial negativa y cobros posteriores no negativos.')
    van = float(nf.npv(tasa, flujos))
    tir = float(nf.irr(flujos))
    saldo = flujos[0]
    recuperacion = None
    for i, flujo in enumerate(flujos[1:], 1):
        if saldo < 0 and saldo + flujo >= 0:
            recuperacion = i - 1 + (-saldo / flujo)
            break
        saldo += flujo
    return van, tir if math.isfinite(tir) else None, recuperacion


def ratios(ac, pc, activos, pasivos, patrimonio, ventas, utilidad):
    valores = [ac, pc, activos, pasivos, patrimonio, ventas, utilidad]
    if not all(map(math.isfinite, valores)) or min(ac, pc, activos, pasivos, ventas) < 0:
        raise ValueError('Revise los importes ingresados.')
    def div(a, b):
        return a / b if b > 0 else None
    return {'Liquidez corriente': div(ac, pc), 'Endeudamiento': div(pasivos, activos), 'Margen neto': div(utilidad, ventas), 'ROA (activos finales)': div(utilidad, activos), 'ROE (patrimonio final)': div(utilidad, patrimonio)}


def caja(tabla, saldo_inicial=0):
    import pandas as pd
    columnas = ['Periodo', 'Ingresos', 'Egresos']
    if not all(c in tabla.columns for c in columnas) or tabla.empty:
        raise ValueError('Se requieren Periodo, Ingresos y Egresos.')
    df = tabla[columnas].copy()
    if df.Periodo.isna().any() or df.Periodo.duplicated().any() or not math.isfinite(saldo_inicial):
        raise ValueError('Periodos vacíos o duplicados, o saldo inválido.')
    for c in columnas[1:]:
        df[c] = pd.to_numeric(df[c], errors='raise')
        if not df[c].map(math.isfinite).all() or (df[c] < 0).any():
            raise ValueError('Los importes deben ser finitos y no negativos.')
    df['Flujo neto'] = df.Ingresos - df.Egresos
    df['Saldo acumulado'] = saldo_inicial + df['Flujo neto'].cumsum()
    return df
