"""User-facing translations kept outside the calculation engine."""

TEXT = {
    "tagline": (
        "Análisis financiero claro, con supuestos a la vista.",
        "Clear financial analysis, with assumptions in view.",
    ),
    "modules": ("Módulos", "Modules"),
    "dashboard": ("Resumen ejecutivo", "Executive overview"),
    "investments": ("Inversiones", "Investments"),
    "ratios": ("Análisis financiero", "Financial ratios"),
    "cash": ("Flujo de caja", "Cash flow"),
    "loans": ("Préstamos", "Loans"),
    "forecasts": ("Proyecciones", "Forecasts"),
    "comparison": ("Comparación de estados", "Statement comparison"),
    "currency": ("Moneda de presentación", "Display currency"),
    "currency_note": (
        "Cambiar la moneda solo cambia la etiqueta. Los importes no se convierten.",
        "Changing the currency changes the label only. Amounts are not converted.",
    ),
    "session_note": (
        "Datos de esta sesión. Descarga un reporte para conservarlos.",
        "Data belongs to this session. Download a report to retain it.",
    ),
    "reset": ("Restablecer ejemplos", "Reset examples"),
    "privacy": (
        "Procesamiento local cuando ejecutas la aplicación en tu PC.",
        "Local processing when you run this application on your PC.",
    ),
    "footer": (
        "v0.3.0 · MIT · Herramienta de análisis; revisa los supuestos antes de usar los resultados.",
        "v0.3.0 · MIT · Analysis tool; review assumptions before using results.",
    ),
    "demo": (
        "Los datos iniciales son ficticios. Aplica tus datos en Análisis financiero y Flujo de caja: este resumen se actualiza con ambos.",
        "Initial data is fictional. Apply your data in Financial ratios and Cash flow: this overview updates from both.",
    ),
    "sample_data": ("Datos de ejemplo", "Sample data"),
    "applied_data": ("Datos aplicados", "Applied data"),
    "shared": (
        "Datos compartidos con Análisis financiero y Flujo de caja.",
        "Data is shared with Financial ratios and Cash flow.",
    ),
    "not_reconciled": (
        "El balance y el flujo de caja conservan sus propios periodos. La aplicación no realiza una conciliación contable automática.",
        "The balance sheet and cash flow retain their own periods. The application does not perform an automatic accounting reconciliation.",
    ),
    "edit_financials": ("Editar datos financieros", "Edit financial data"),
    "edit_cash": ("Editar flujo de caja", "Edit cash flow"),
    "cash_closing": ("Saldo final de caja", "Closing cash balance"),
    "cash_movements": ("Ingresos y egresos por periodo", "Income and expenses by period"),
    "cash_balance": ("Evolución del saldo", "Running balance"),
    "applied": ("Resultados de los datos aplicados", "Results from applied data"),
    "apply": ("Aplicar y calcular", "Apply and calculate"),
    "saved": (
        "Datos aplicados. El resumen ejecutivo ya está actualizado.",
        "Data applied. The executive overview is now updated.",
    ),
    "calculated": ("Cálculo actualizado.", "Calculation updated."),
    "unsaved": (
        "Los cambios del formulario se incorporan al pulsar «Aplicar y calcular».",
        "Form changes are included when you choose “Apply and calculate”.",
    ),
    "error_title": ("No se aplicaron los cambios: ", "Changes were not applied: "),
    "error_generic": (
        "Revisa el formato y los límites de los datos.",
        "Check the format and supported limits of your data.",
    ),
    "error_numeric": (
        "Introduce valores numéricos finitos; no se aceptan celdas vacías, texto ni valores lógicos.",
        "Enter finite numeric values; blanks, text and Boolean values are not accepted.",
    ),
    "error_range": (
        "Uno o más valores exceden los límites admitidos. Revisa importes, tasas y plazos.",
        "One or more values exceed supported limits. Check amounts, rates and terms.",
    ),
    "error_schema": (
        "Faltan columnas o campos requeridos, o sus nombres están duplicados.",
        "Required columns or fields are missing, or their names are duplicated.",
    ),
    "error_rows": (
        "La tabla debe contener entre 1 y 10 000 filas válidas.",
        "The table must contain between 1 and 10,000 valid rows.",
    ),
    "error_labels": (
        "Los nombres deben ser únicos, breves y no estar vacíos.",
        "Names must be unique, short and nonempty.",
    ),
    "error_flows": (
        "Usa una inversión inicial negativa y cobros posteriores no negativos, de igual duración.",
        "Use a negative initial investment and non-negative subsequent receipts, at equally spaced periods.",
    ),
    "error_balance": (
        "Revisa la coherencia de las cuentas del balance.",
        "Check the consistency of the balance sheet accounts.",
    ),
    "error_precision": (
        "Revisa los céntimos del capital o utiliza una tasa y plazo que puedan amortizarse con cuotas redondeadas a dos decimales.",
        "Check principal cents or use a rate and term that can amortize with payments rounded to two decimals.",
    ),
    "error_method": ("Selecciona un método admitido.", "Select a supported method."),
    "error_parse_flows": (
        "Separa los flujos con punto y coma. Usa punto para los decimales y omite separadores de miles.",
        "Separate flows with semicolons. Use a decimal point and no thousands separators.",
    ),
    "error_inconsistent": (
        "El balance o sus componentes no son coherentes. Corrígelos antes de aplicarlos.",
        "The balance sheet or its components are inconsistent. Correct them before applying.",
    ),
    "undefined": ("No definido", "Undefined"),
    "undefined_reason": (
        "Denominador no positivo o base no disponible",
        "Non-positive denominator or unavailable basis",
    ),
    "valid": ("Calculado", "Calculated"),
    "days": ("días", "days"),
    "periods": ("periodos", "periods"),
    "details": ("Detalle del cálculo", "Calculation detail"),
    "download_report": ("Descargar reporte Excel", "Download Excel report"),
    "download_template": ("Descargar plantilla Excel", "Download Excel template"),
    "import_title": ("Importar datos de Excel", "Import data from Excel"),
    "import_help": (
        "XLSX sin fórmulas ni macros · Hasta 5 MB y 10 000 filas. Se admiten plantillas y reportes de la v0.3.",
        "XLSX without formulas or macros · Up to 5 MB and 10,000 rows. v0.3 templates and reports are supported.",
    ),
    "choose_file": ("Seleccionar archivo .xlsx", "Choose an .xlsx file"),
    "load_editor": ("Cargar en el editor", "Load into editor"),
    "import_loaded": (
        "Archivo cargado en el editor. Revisa los datos y pulsa «Aplicar y calcular».",
        "File loaded into the editor. Review the data and choose “Apply and calculate”.",
    ),
    "no_file": ("Selecciona primero un archivo.", "Select a file first."),
    "table_input": ("Datos de entrada", "Input data"),
    "cash_note": (
        "Introduce los periodos en orden cronológico y los egresos como números positivos. Se conserva el orden de las filas.",
        "Enter periods in chronological order and outflows as positive values. Row order is preserved.",
    ),
    "opening_cash": ("Saldo inicial de caja", "Opening cash balance"),
    "total_income": ("Ingresos totales", "Total income"),
    "total_expenses": ("Egresos totales", "Total expenses"),
    "cash_negative": (
        "Hay periodos con saldo de caja negativo.",
        "Some periods have a negative cash balance.",
    ),
    "ratios_note": (
        "Usa cuentas de una misma entidad, moneda y periodo. Los indicadores de saldo y los indicadores de resultado tienen bases diferentes.",
        "Use accounts for the same entity, currency and period. Stock and income indicators use different bases.",
    ),
    "closing_values": (
        "Saldos de cierre y resultados del periodo",
        "Closing balances and period income",
    ),
    "use_opening": (
        "Dispongo de saldos iniciales para calcular promedios",
        "I have opening balances to calculate averages",
    ),
    "opening_values": (
        "Saldos al inicio del mismo periodo",
        "Balances at the start of the same period",
    ),
    "opening_help": (
        "Para activar promedios, introduce los cinco saldos iniciales reales. No se copian los saldos finales ni se interpreta un campo vacío como cero.",
        "To enable averages, enter all five actual opening balances. Closing balances are not copied and blank fields are not treated as zero.",
    ),
    "error_opening": (
        "Completa los cinco saldos iniciales o desactiva la opción de promedios.",
        "Complete all five opening balances or turn off the averages option.",
    ),
    "basis_average": (
        "Promedio de saldo inicial y final",
        "Average of opening and closing balance",
    ),
    "basis_closing": ("Saldo final como aproximación", "Closing balance as a proxy"),
    "basis_note_closing": (
        "ROA, ROE y rotaciones usan saldos finales como aproximación. Activa los saldos iniciales para usar promedios. Los resultados no se anualizan.",
        "ROA, ROE and turnover use closing balances as a proxy. Enable opening balances to use averages. Results are not annualized.",
    ),
    "basis_note_average": (
        "ROA, ROE y rotaciones usan el promedio de saldos inicial y final. Liquidez y solvencia siguen usando el cierre. Los resultados no se anualizan.",
        "ROA, ROE and turnover use average opening and closing balances. Liquidity and solvency still use closing balances. Results are not annualized.",
    ),
    "denominator_note": (
        "«No definido» indica un denominador no positivo o una base no disponible; no equivale a cero.",
        "“Undefined” means a non-positive denominator or unavailable basis; it does not mean zero.",
    ),
    "warn_balance": (
        "Activo total no coincide con pasivo más patrimonio.",
        "Total assets do not equal liabilities plus equity.",
    ),
    "warn_components": (
        "Algunos componentes superan el total contable al que pertenecen.",
        "Some components exceed the accounting total to which they belong.",
    ),
    "warn_equity_nonpositive": (
        "El patrimonio no es positivo: ROE y ratios con patrimonio como denominador pueden no estar definidos.",
        "Equity is non-positive: ROE and ratios with equity denominators may be undefined.",
    ),
    "liquidity": ("Liquidez", "Liquidity"),
    "solvency": ("Solvencia", "Solvency"),
    "profitability": ("Rentabilidad", "Profitability"),
    "efficiency": ("Eficiencia", "Efficiency"),
    "investment_note": (
        "Flujos equidistantes: inversión negativa en t=0 y cobros posteriores no negativos. El VAN incluye t=0. Tasa efectiva por periodo.",
        "Equally spaced cash flows: negative investment at t=0 and non-negative subsequent receipts. NPV includes t=0. Effective rate per period.",
    ),
    "investment_rate": ("Tasa de descuento por periodo (%)", "Discount rate per period (%)"),
    "flows": ("Flujos separados por punto y coma", "Semicolon-separated cash flows"),
    "flows_help": (
        "Ejemplo: -1000; 600; 600. Punto decimal, sin separadores de miles. Máximo 360 periodos posteriores.",
        "Example: -1000; 600; 600. Decimal point, no thousands separators. Up to 360 subsequent periods.",
    ),
    "npv": ("Valor actual neto", "Net present value"),
    "irr": ("TIR por periodo", "IRR per period"),
    "payback": ("Recuperación simple", "Simple payback"),
    "payback_note": (
        "Recuperación simple con interpolación lineal dentro del periodo, suponiendo cobros uniformes. No descuenta el valor del dinero.",
        "Simple payback uses linear interpolation within a period, assuming uniform receipts. It does not discount the time value of money.",
    ),
    "irr_undefined": (
        "No hay cobros positivos o la TIR queda fuera del rango numérico admitido.",
        "There are no positive receipts, or IRR lies outside the supported numerical range.",
    ),
    "not_recovered": ("No se recupera en el horizonte", "Not recovered within the horizon"),
    "sensitivity": ("Sensibilidad del VAN a la tasa", "NPV sensitivity to the discount rate"),
    "sensitivity_range": (
        "Algunas tasas producen un VAN fuera del rango admitido y se muestran como no definidas.",
        "Some rates produce an NPV outside the supported range and are shown as undefined.",
    ),
    "sensitivity_note": (
        "Variación de ±2 y ±5 puntos porcentuales respecto a la tasa ingresada.",
        "Variation of ±2 and ±5 percentage points around the input rate.",
    ),
    "loan_note": (
        "Pagos al final de cada periodo. Intereses y cuotas redondeados a céntimos; la última cuota ajusta el saldo. Sin comisiones ni seguros.",
        "End-of-period payments. Interest and payments are rounded to cents; the last payment adjusts the balance. No fees or insurance.",
    ),
    "principal": ("Capital del préstamo", "Loan principal"),
    "rate_period": ("Tasa efectiva por periodo (%)", "Effective rate per period (%)"),
    "term": ("Número de periodos", "Number of periods"),
    "loan_method": ("Sistema de amortización", "Amortization method"),
    "french": ("Francés · cuota regular constante", "French · constant regular payment"),
    "german": ("Alemán · amortización regular constante", "German · constant regular principal"),
    "period_unit": ("Unidad de cada periodo", "Period unit"),
    "monthly": ("Mensual", "Monthly"),
    "quarterly": ("Trimestral", "Quarterly"),
    "annual": ("Anual", "Annual"),
    "custom": ("Otra unidad", "Other unit"),
    "unit_note": (
        "La tasa debe corresponder a esta misma unidad. No se realiza conversión automática.",
        "The rate must correspond to this same unit. No automatic conversion is performed.",
    ),
    "first_payment": ("Primera cuota", "First payment"),
    "last_payment": ("Última cuota", "Last payment"),
    "total_interest": ("Intereses totales", "Total interest"),
    "total_payment": ("Pago total", "Total payment"),
    "material_final_payment": (
        "La última cuota presenta un ajuste material por la acumulación de redondeos. Revisa el cronograma antes de utilizarlo.",
        "The last payment has a material adjustment from accumulated rounding. Review the schedule before using it.",
    ),
    "rounding_note": (
        "Redondeo: mitad hacia arriba a dos decimales. La última cuota puede diferir de las anteriores.",
        "Rounding: half up to two decimal places. The last payment can differ from previous payments.",
    ),
    "forecast_note": (
        "Proyección simplificada de resultados. No representa flujo de caja. El impuesto supuesto se aplica solo al resultado positivo; no incluye pérdidas fiscales acumuladas.",
        "Simplified income forecast. It does not represent cash flow. Assumed tax applies only to positive income; tax loss carryforwards are excluded.",
    ),
    "base_sales": ("Ventas del periodo base", "Base-period sales"),
    "base_cost": ("Costo del periodo base", "Base-period cost"),
    "base_expenses": ("Gastos del periodo base", "Base-period expenses"),
    "expense_growth": ("Crecimiento de gastos por periodo (%)", "Expense growth per period (%)"),
    "future_periods": ("Periodos futuros", "Future periods"),
    "assumed_tax": ("Impuesto supuesto (%)", "Assumed tax (%)"),
    "tax_note": (
        "El 0 % inicial es un supuesto editable, no una tasa tributaria recomendada ni determinada por país.",
        "The initial 0% is an editable assumption, not a recommended or country-specific tax rate.",
    ),
    "sales_growth": ("Crecimiento de ventas por periodo (%)", "Sales growth per period (%)"),
    "cost_ratio": ("Costo / ventas futuras (%)", "Future cost / sales (%)"),
    "pessimistic": ("Pesimista", "Pessimistic"),
    "base": ("Base", "Base"),
    "optimistic": ("Optimista", "Optimistic"),
    "forecast_result": (
        "Resultado neto estimado al último periodo",
        "Estimated net income in the final period",
    ),
    "forecast_base_note": (
        "El periodo 0 usa el costo observado ingresado. Desde el periodo 1, el costo se calcula con el porcentaje de cada escenario.",
        "Period 0 uses the entered observed cost. From period 1 onward, cost uses each scenario’s cost ratio.",
    ),
    "comparison_note": (
        "Análisis horizontal entre dos periodos y análisis vertical respecto a una cuenta base. Los porcentajes con base no positiva no se definen.",
        "Horizontal analysis between two periods and vertical analysis against a base account. Percentages with non-positive bases are undefined.",
    ),
    "base_account": ("Cuenta base para el análisis vertical", "Base account for vertical analysis"),
    "no_accounts": (
        "Añade al menos una cuenta al editor.",
        "Add at least one account to the editor.",
    ),
    "comparison_base_note": (
        "La cuenta base debe representar el total apropiado para cada estado, por ejemplo ventas o activo total.",
        "The base account should represent the appropriate total for each statement, such as sales or total assets.",
    ),
    "assumptions": ("Supuestos y metodología", "Assumptions and methodology"),
    "financial_source": ("Datos financieros aplicados", "Applied financial data"),
    "cash_source": ("Flujo de caja aplicado", "Applied cash flow"),
    "revision": ("Revisión de datos", "Data revision"),
}

FIELDS = {
    "ac": ("Activo corriente", "Current assets"),
    "pc": ("Pasivo corriente", "Current liabilities"),
    "activos": ("Activo total", "Total assets"),
    "pasivos": ("Pasivo total", "Total liabilities"),
    "patrimonio": ("Patrimonio", "Equity"),
    "ventas": ("Ventas netas", "Net sales"),
    "utilidad": ("Utilidad neta", "Net income"),
    "inventario": ("Inventario", "Inventory"),
    "anticipos": ("Anticipos", "Prepayments"),
    "efectivo": ("Efectivo", "Cash"),
    "cxc": ("Cuentas por cobrar", "Receivables"),
    "cxp": ("Cuentas por pagar", "Payables"),
    "deuda": ("Deuda financiera", "Financial debt"),
    "costo": ("Costo de ventas", "Cost of sales"),
    "ebit": ("Resultado operativo (EBIT)", "Operating income (EBIT)"),
    "intereses": ("Gasto por intereses", "Interest expense"),
    "ventas_credito": ("Ventas a crédito", "Credit sales"),
    "compras_credito": ("Compras a crédito", "Credit purchases"),
    "dias": ("Días del periodo", "Days in the period"),
}

COLUMNS = {
    "Periodo": ("Periodo", "Period"),
    "Ingresos": ("Ingresos", "Income"),
    "Egresos": ("Egresos", "Expenses"),
    "Flujo neto": ("Flujo neto", "Net cash flow"),
    "Saldo acumulado": ("Saldo acumulado", "Running balance"),
    "Cuenta": ("Cuenta", "Account"),
    "Anterior": ("Anterior", "Previous"),
    "Actual": ("Actual", "Current"),
    "Variacion absoluta": ("Variación absoluta", "Absolute change"),
    "Variacion relativa": ("Variación relativa", "Relative change"),
    "Vertical anterior": ("Vertical anterior", "Previous vertical share"),
    "Vertical actual": ("Vertical actual", "Current vertical share"),
    "Saldo inicial": ("Saldo inicial", "Opening balance"),
    "Cuota": ("Cuota", "Payment"),
    "Interes": ("Interés", "Interest"),
    "Amortizacion": ("Amortización", "Principal repaid"),
    "Saldo final": ("Saldo final", "Closing balance"),
    "Escenario": ("Escenario", "Scenario"),
    "Ventas": ("Ventas", "Sales"),
    "Costo de ventas": ("Costo de ventas", "Cost of sales"),
    "Gastos": ("Gastos", "Expenses"),
    "Resultado antes de impuesto": ("Resultado antes de impuesto", "Income before tax"),
    "Impuesto estimado": ("Impuesto estimado", "Estimated tax"),
    "Resultado neto estimado": ("Resultado neto estimado", "Estimated net income"),
    "Tasa": ("Tasa", "Rate"),
    "VAN": ("VAN", "NPV"),
    "Flujo": ("Flujo", "Cash flow"),
    "Indicador": ("Indicador", "Indicator"),
    "Valor": ("Valor", "Value"),
    "Unidad": ("Unidad", "Unit"),
    "Formula": ("Fórmula", "Formula"),
    "Base de calculo": ("Base de cálculo", "Calculation basis"),
    "Estado": ("Estado", "Status"),
}

METRIC_LABELS = {
    "current": ("Liquidez corriente", "Current ratio"),
    "quick": ("Prueba ácida simplificada", "Simplified quick ratio"),
    "cash": ("Liquidez inmediata", "Cash ratio"),
    "wc": ("Capital de trabajo", "Working capital"),
    "debt": ("Pasivo / activo", "Liabilities / assets"),
    "equity": ("Patrimonio / activo", "Equity / assets"),
    "de": ("Pasivo / patrimonio", "Liabilities / equity"),
    "fd": ("Deuda financiera / patrimonio", "Financial debt / equity"),
    "netdebt": ("Deuda financiera neta", "Net financial debt"),
    "coverage": ("Cobertura de intereses", "Interest coverage"),
    "gross": ("Margen bruto", "Gross margin"),
    "operating": ("Margen operativo", "Operating margin"),
    "net": ("Margen neto", "Net margin"),
    "roa": ("ROA", "ROA"),
    "roe": ("ROE", "ROE"),
    "asset_turn": ("Rotación de activos", "Asset turnover"),
    "inventory_turn": ("Rotación de inventario", "Inventory turnover"),
    "receivables_turn": ("Rotación de cuentas por cobrar", "Receivables turnover"),
    "payables_turn": ("Rotación de cuentas por pagar", "Payables turnover"),
    "dio": ("Días de inventario", "Inventory days"),
    "dso": ("Días de cobro", "Receivables days"),
    "dpo": ("Días de pago", "Payables days"),
    "ccc": ("Ciclo de conversión de efectivo", "Cash conversion cycle"),
}

# A basis placeholder makes the average/closing convention explicit in each formula.
FORMULAS = {
    "current": ("Activo corriente / pasivo corriente", "Current assets / current liabilities"),
    "quick": (
        "(Activo corriente − inventario − anticipos) / pasivo corriente",
        "(Current assets − inventory − prepayments) / current liabilities",
    ),
    "cash": ("Efectivo / pasivo corriente", "Cash / current liabilities"),
    "wc": ("Activo corriente − pasivo corriente", "Current assets − current liabilities"),
    "debt": ("Pasivo / activo", "Liabilities / assets"),
    "equity": ("Patrimonio / activo", "Equity / assets"),
    "de": ("Pasivo / patrimonio", "Liabilities / equity"),
    "fd": ("Deuda financiera / patrimonio", "Financial debt / equity"),
    "netdebt": ("Deuda financiera − efectivo", "Financial debt − cash"),
    "coverage": ("EBIT / intereses", "EBIT / interest expense"),
    "gross": ("(Ventas − costo de ventas) / ventas", "(Sales − cost of sales) / sales"),
    "operating": ("EBIT / ventas", "EBIT / sales"),
    "net": ("Utilidad neta / ventas", "Net income / sales"),
    "roa": ("Utilidad neta / activo {basis}", "Net income / {basis} assets"),
    "roe": ("Utilidad neta / patrimonio {basis}", "Net income / {basis} equity"),
    "asset_turn": ("Ventas / activo {basis}", "Sales / {basis} assets"),
    "inventory_turn": ("Costo de ventas / inventario {basis}", "Cost of sales / {basis} inventory"),
    "receivables_turn": (
        "Ventas a crédito / cuentas por cobrar {basis}",
        "Credit sales / {basis} receivables",
    ),
    "payables_turn": (
        "Compras a crédito / cuentas por pagar {basis}",
        "Credit purchases / {basis} payables",
    ),
    "dio": (
        "Días × inventario {basis} / costo de ventas",
        "Days × {basis} inventory / cost of sales",
    ),
    "dso": (
        "Días × cuentas por cobrar {basis} / ventas a crédito",
        "Days × {basis} receivables / credit sales",
    ),
    "dpo": (
        "Días × cuentas por pagar {basis} / compras a crédito",
        "Days × {basis} payables / credit purchases",
    ),
    "ccc": (
        "Días de inventario + días de cobro − días de pago",
        "Inventory days + receivables days − payables days",
    ),
}


def text(key: str, lang: str = "es") -> str:
    """Return a catalog entry, failing loudly on missing developer-owned keys."""
    return TEXT[key][lang == "en"]


def pick(mapping: dict, key: str, lang: str) -> str:
    return mapping[key][lang == "en"]


def column_labels(lang: str) -> dict[str, str]:
    return {key: pair[lang == "en"] for key, pair in COLUMNS.items()}
