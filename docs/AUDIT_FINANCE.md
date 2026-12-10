# Auditoría del motor financiero v0.2 → v0.3

Fecha: 6 de diciembre de 2026. Revisión técnica del código y de casos reproducibles; no constituye una auditoría contable certificada, una opinión sobre estados financieros ni una certificación de seguridad.

## Alcance y evidencia

Se revisó el paquete original `openfinance-excel-v0.2.zip` (15 250 bytes; SHA-256 `e2cd0a78b4fc7772c02c41beceb31a1223125d23b65c20258f200ab56615b1ab`) y se reprodujeron los casos siguientes con `numpy-financial==1.0.0`, dependencia fijada por la v0.2. Se conservaron las convenciones válidas y se distinguieron errores de cálculo, supuestos metodológicos y mejoras de presentación.

La nueva implementación está en `openfinance/finance.py`. Las pruebas específicas se encuentran en `tests/test_finance.py`. Incluyen ejemplos externos, soluciones algebraicas independientes, conciliaciones monetarias por fila, restricciones de entrada, inmutabilidad de datos y regresiones. El informe general del proyecto recoge el resultado de la ejecución final de toda la suite.

## Hallazgos reproducidos y tratamiento

| ID | Prioridad | Evidencia v0.2 | Consecuencia | Tratamiento v0.3 |
|---|---|---|---|---|
| F01 | Alta | `amortizacion(10000, 1e-14, 12)` produce una primera cuota de 833.9999309946 y una última de 826.0007590596. | Una tasa prácticamente nula genera una cuota materialmente distinta de 10000/12 por cancelación numérica en la expresión de la anualidad. | Factor de anualidad calculado mediante suma de descuentos con `Decimal`, evitando la resta de potencias casi iguales. Cuotas de 833.33 y última de 833.37, con interés redondeado de 0.00. |
| F02 | Alta para el dominio extremo permitido | `amortizacion(10000, 10, 600)` devuelve 599 cuotas de 100000.00 sin amortización y una última de 110000.00. | El desbordamiento de potencias, seguido de la limitación silenciosa del principal, presenta un préstamo de cuota constante como un préstamo de pago final extraordinario. | Tasa efectiva limitada explícitamente a 0–100 % por periodo; cálculo estable; rechazo de casos donde el redondeo hace imposible amortizar. |
| F03 | Media | `ratios_avanzados(EJEMPLO \| {'pc': 1e-320})` devuelve liquidez infinita; `comparacion` con anterior 1e-320 y actual 1 devuelve variación infinita. | Validar entradas finitas no garantiza resultados finitos; los reportes podían contener resultados no utilizables. | Rango máximo de entradas y comprobación de resultados en todas las divisiones, VAN, proyecciones y agregados. Los casos fuera del dominio generan un error traducible. |
| F04 | Media | `numero(True)` devuelve 1.0. | Un valor booleano de una hoja de cálculo podía pasar por un importe monetario. | Rechazo explícito de booleanos de Python y NumPy, además de vacíos, NaN, infinito y cadenas ambiguas. |
| F05 | Media; convención | El cronograma v0.2 calcula sin redondeos intermedios, pero la interfaz y Excel pueden mostrar importes redondeados. | La suma de lo que el usuario ve puede diferir del total mostrado; no es en sí un error de la fórmula teórica PMT. | Intereses y pagos monetarios se redondean a céntimos con `ROUND_HALF_UP` en cada periodo; última cuota ajustada y comunicada. Las conciliaciones se prueban en céntimos. |
| F06 | Mejora metodológica | ROA, ROE y rotaciones usan siempre saldos finales; la v0.2 sí lo documentaba. | Es una aproximación explícita, no una fórmula necesariamente incorrecta. Puede distorsionar comparaciones si los saldos variaron mucho. | Saldos iniciales opcionales; promedio simple de apertura/cierre para los indicadores que cruzan resultados del periodo con saldos. Si falta un saldo inicial, se conserva el cierre con una advertencia explícita. |
| F07 | Baja; rendimiento | Cada punto de `sensibilidad` vuelve a ejecutar `inversiones` y, por tanto, la TIR, aunque solo necesita el VAN. | Trabajo innecesario, especialmente con horizontes largos. | Sensibilidad calcula exclusivamente VAN. La TIR convencional se resuelve con bisección de trabajo acotado, sin raíces polinómicas. |
| F08 | Media; calidad de datos | El etiquetado de tablas no controla longitud, caracteres de control o duplicados normalizados; los encabezados duplicados también son ambiguos. | Datos visualmente iguales pueden representar filas distintas; cargas con formatos inesperados producen errores difíciles de entender. | Etiquetas normalizadas, límites de longitud y filas, detección de duplicados, columnas obligatorias y copia independiente de los datos. |

Las prioridades se asignan al uso del prototipo financiero; no son puntuaciones CVSS. Los casos F01–F04 y F08 se reprodujeron o se contrastaron directamente con el código. F05–F07 distinguen de forma expresa el cambio de convención y la mejora de diseño.

## Decisiones financieras de v0.3

### VAN, TIR y recuperación

Se mantiene la inversión inicial en t=0 y la tasa efectiva con la misma duración que cada intervalo de flujos, conforme a la definición de VAN de [NumPy Financial](https://numpy.org/numpy-financial/latest/_api_stubs/numpy_financial.npv.html). Se admiten una inversión inicial negativa y cobros posteriores no negativos. Esta restricción evita la ambigüedad de múltiples TIR; la ecuación de la TIR se verifica con la definición publicada por [NumPy Financial](https://numpy.org/numpy-financial/latest/_api_stubs/numpy_financial.irr.html).

La recuperación es simple, sin descuento, con interpolación lineal dentro del periodo: no equivale a afirmar que el cobro llega antes de fin de periodo. Sin cobros suficientes se devuelve «no definido». La TIR también queda no definida si no hay ningún cobro positivo o la tasa está fuera del rango numérico representable. La aplicación no implementa XIRR con fechas irregulares ni flujos con varias inversiones intermedias.

### Ratios y bases de cálculo

Los promedios apertura/cierre se aplican a activos, patrimonio, inventario, cuentas por cobrar y por pagar cuando el usuario los suministra. No se inventan saldos iniciales. Esta decisión sigue la convención de promedio para ROA, ROE y rotaciones descrita por [CFA Institute](https://www.cfainstitute.org/sites/default/files/-/media/documents/support/programs/cfa/cfa_program_level_ii_financial_ratio_list.pdf). Los indicadores de solvencia siguen usando saldos de cierre. Un patrimonio no positivo en cualquiera de los extremos impide interpretar ROE como una rentabilidad normal: se muestra no definido y una advertencia.

Se conserva la prueba ácida **simplificada** `(activo corriente - inventario - anticipos) / pasivo corriente`; supone que los demás componentes corrientes son líquidos. No se presenta como definición universal. Las rotaciones de CxC y CxP usan las ventas y compras a crédito introducidas, no se sustituyen por todas las ventas. «Pasivo / activo» no se confunde con deuda financiera / activo. Los días del periodo son configurables y no hay anualización automática.

### Préstamos y redondeo

Los pagos son al final de cada periodo, la tasa es efectiva por periodo, y el modelo excluye comisiones, seguros e impuestos. La consistencia de unidades y la separación de gastos adicionales están respaldadas por la documentación de [PMT de Microsoft](https://support.microsoft.com/en-us/excel/functions/pmt-function?nochrome=true). La política de redondeo a céntimos es una decisión explícita de esta aplicación; no se atribuye a una norma bancaria universal.

Ejemplo v0.3, capital 10000, tasa 1 % por periodo y 12 pagos, sistema francés:

- Primera cuota: 888.49; interés: 100.00; amortización: 788.49.
- Última cuota: 888.47; ajuste frente a la cuota regular: −0.02.
- Interés total, sumando céntimos de cada fila: 661.86.
- Principal total amortizado: 10000.00; saldo final: 0.00.

La diferencia con el total teórico de la v0.2 de 661.85 no significa que la fórmula teórica fuera errónea: se cambió la convención monetaria. El calendario informa el ajuste final; un ajuste mayor que 1 unidad monetaria o el 5 % de la cuota regular (se usa el mayor umbral) se marca para revisión. Las condiciones extremas en que ni siquiera disminuye el principal generan un error. Para préstamo pequeño y muchos pagos, redondear puede liquidarlo antes; la tabla puede incluir periodos finales de importe cero.

La función de conversión de tasa anual utiliza `(1 + tasa efectiva anual)^(1/periodos_por_año) - 1`. No se divide una tasa efectiva anual entre doce ni se interpreta una tasa nominal o TCEA como tasa efectiva mensual.

### Proyecciones y comparaciones

Las proyecciones son un modelo simplificado de resultados; no calculan caja, obligaciones tributarias reales, pérdidas compensables, financiamiento ni capital de trabajo. La tasa tributaria es un supuesto introducido por el usuario. El periodo cero conserva los costos de entrada; a partir del primero se usa el margen de costo supuesto. La comparación horizontal relativa se deja sin definir cuando el valor anterior no es positivo; la variación absoluta sigue disponible.

## Límites explícitos

| Elemento | Rango |
|---|---|
| Importe de entrada individual | Valor absoluto ≤ 1 000 000 000 000 |
| Resultado derivado | Valor absoluto ≤ 1 000 000 000 000 000 y finito |
| Inversiones | 1 a 360 periodos posteriores a t=0 |
| Tasa de descuento | −99 % a 1000 % por periodo |
| Sensibilidad | 1 a 101 tasas |
| Préstamos | 1 a 600 periodos, tasa 0 % a 100 %, capital con hasta dos decimales |
| Proyecciones | 1 a 20 periodos, crecimiento de −100 % a 100 % |
| Tablas | 1 a 10 000 filas, etiquetas de hasta 120 caracteres |
| Días del periodo financiero | Entero de 1 a 366 |

Estos límites previenen resultados no representables y trabajo desproporcionado. No expresan límites legales o de un producto financiero.

## Limitaciones que permanecen

Los modelos requieren datos consistentes y revisión por quien los utiliza. Una advertencia de balance no sustituye una conciliación contable. La prueba ácida es aproximada, los promedios simples no capturan variaciones intraperiodo, y las proyecciones y ratios usan coma flotante bajo límites explícitos; VAN utiliza descuentos con `Decimal`, y los cronogramas monetarios también usan `Decimal` antes de preparar los valores de presentación. No hay certificación de equivalencia con todo Excel, con un sistema contable o con contratos de entidades financieras.
