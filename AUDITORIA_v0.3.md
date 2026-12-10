# Auditoría integral y entrega de OpenFinance Excel v0.3.0

**Fecha:** 6 de diciembre de 2026. **Autoría del proyecto:** Frankv26, licencia MIT. **Tipo de revisión:** auditoría técnica interna del código y sus modelos, con reproducciones y pruebas automatizadas. No es una certificación contable, una opinión sobre estados financieros ni una prueba de penetración de una infraestructura pública.

## 1. Dictamen de la revisión

La v0.2 es un prototipo que reproduce correctamente los ejemplos habituales. Sus **33 pruebas originales vuelven a pasar** en el entorno de esta revisión, pero no cubrían varios fallos de integridad de datos, estabilidad numérica y comportamiento de la interfaz. Por ello, superar esas 33 pruebas no bastaba para afirmar que la aplicación estaba preparada para un uso general.

La v0.3 corrige los hallazgos reproducibles, reorganiza el código, incorpora controles de archivos y conserva los siete módulos. El objetivo de esta entrega es una **versión local revisada y comprobable**. La publicación en GitHub, la ejecución en Windows del usuario, la inspección visual en su navegador y el eventual despliegue público son estados separados. Ninguno se presenta aquí como ya completado por el solo hecho de generar el ZIP.

No todo lo señalado en la conversación anterior era un error financiero. Usar saldos finales para ROA/ROE/rotaciones era una aproximación declarada en v0.2; v0.3 añade promedios cuando existen saldos iniciales. Tampoco era incorrecto por definición calcular un préstamo sin redondeos intermedios: esta versión cambia explícitamente a pagos en céntimos para que las filas y los totales visibles concilien.

## 2. Material auditado y trazabilidad

Se recuperó el ZIP exacto de v0.2 aportado en esta conversación:

- Nombre: `openfinance-excel-v0.2.zip`.
- Tamaño: **15 250 bytes**.
- SHA-256: `e2cd0a78b4fc7772c02c41beceb31a1223125d23b65c20258f200ab56615b1ab`.
- Archivos principales: interfaz, motor financiero, importador/exportador, pruebas, dependencias y configuración.

La lectura del repositorio `Frankv26/openfinance-excel` confirmó que su rama principal aún contenía la implementación v0.1. La auditoría se hizo sobre el ZIP v0.2, no sobre una versión supuesta del repositorio. La entrega no modifica esa rama ni las carpetas existentes del usuario.

Cada archivo de esta entrega queda identificado en `SHA256SUMS.txt`. La evidencia resumida está en `docs/VALIDACION.json`; los hallazgos específicos están desarrollados en `docs/AUDIT_FINANCE.md` y `docs/AUDIT_EXCEL.md`.

## 3. Hallazgos prioritarios

| Área | Evidencia en v0.2 | Impacto | Tratamiento en v0.3 |
|---|---|---|---|
| Estado de datos | Cambiar ventas a 1600 en Ratios dejaba 800 en el dashboard; al volver al formulario reaparecía 800. | Resultados incoherentes entre módulos y pérdida de ediciones. | Modelo aplicado por sesión, formularios explícitos y datos compartidos con el resumen. |
| Préstamos con tasa diminuta | Capital 10000, tasa 1e-14 y 12 periodos generaban primera cuota 833.99993 y última 826.00076. | Distorsión numérica cuando la tasa es casi cero. | Anualidad calculada con Decimal y descuentos estables. |
| Préstamos extremos | Tasa 1000 % y 600 periodos producían pagos sin amortización y un pago final extraordinario. | Se ocultaba un fallo numérico detrás de un cronograma aparentemente válido. | Dominio explícito y rechazo de casos que no amortizan a céntimos. |
| Resultados infinitos | Un denominador positivo de 1e-320 podía generar un ratio infinito. | Reportes con cifras sin interpretación útil pese a entradas finitas. | Validación tanto de entradas como de resultados derivados. |
| Fórmulas de Excel | Una fórmula `=1+1` con caché almacenada de 999 se importaba como 999. | Datos financieros obsoletos o engañosos. | Rechazo explícito de fórmulas; importación de valores solamente. |
| Encabezados duplicados | Dos columnas Ingresos con 100 y 999 se aceptaban y se elegía la primera. | Ambigüedad silenciosa en datos importados. | Comprobación original de encabezados y alias antes de crear la tabla. |
| Reimportación | El reporte exportado fallaba al volver a importarse. | Flujo de trabajo incompleto. | Hoja Datos con encabezados canónicos en fila 1 y selección explícita. |
| Texto exportado | Títulos/encabezados con `=` se guardaban como fórmulas. | Defecto latente de la utilidad; los títulos de la UI eran constantes. | Texto literal en títulos, encabezados, datos y supuestos. |
| Archivos complejos | Límites incompletos de estructura, columnas y XML. | Riesgo de procesamiento costoso o comportamiento ambiguo. | Prevalidación ZIP/OOXML, defusedxml, límites de recursos y rechazo de contenido activo. |
| Presentación/metodología | Porcentajes crudos, traducción parcial, tablas con muchos decimales y bases de cálculo poco visibles. | Interpretaciones equivocadas y revisión difícil. | Unidades explícitas, ES/EN, cifras formateadas y bases de cálculo documentadas. |

Las prioridades descritas en los anexos se refieren a este producto y a los casos observados; no son puntuaciones CVSS. No se observó un incidente real ni se utilizó información financiera privada.

### Ejemplo comprobado de pérdida de estado

La reproducción automatizada sobre la v0.2 obtuvo:

```json
{
  "dashboard_initial_sales": "PEN 800.00",
  "ratios_entered_sales": 1600.0,
  "dashboard_after_ratios_change_sales": "PEN 800.00",
  "ratios_sales_after_navigation": 800.0
}
```

La nueva suite comprueba el cambio equivalente, la persistencia al navegar y al cambiar de idioma, y la separación entre sesiones.

## 4. Precisión financiera

### Inversiones

El VAN mantiene el desembolso inicial en t=0. Se usa Decimal para evitar pérdida innecesaria de precisión en descuentos y sumas, incluida tasa cero con importes grandes. La TIR se calcula por bisección acotada para flujos convencionales; no se promete resolver cualquier combinación de entradas y salidas. La sensibilidad evita recalcular la TIR y conserva el VAN principal aunque alguna tasa vecina exceda el rango operativo.

La tasa es efectiva por periodo y los flujos deben estar separados por intervalos iguales. La recuperación es simple, sin descuento, con interpolación lineal. XIRR, fechas irregulares y múltiples cambios de signo quedan fuera del modelo. La definición de VAN y TIR se contrastó con la [documentación de NumPy Financial](https://numpy.org/numpy-financial/latest/_api_stubs/numpy_financial.npv.html).

### Indicadores

Se mantienen 23 indicadores. Los que relacionan resultados del periodo con saldos permiten usar promedios de apertura y cierre; si el usuario no tiene los saldos iniciales, se declara la aproximación con cierre. Se mantiene una distinción entre pasivo total y deuda financiera, y se usan las ventas/compras a crédito indicadas en las rotaciones correspondientes. Las definiciones de promedios se contrastaron con [CFA Institute](https://www.cfainstitute.org/sites/default/files/-/media/documents/support/programs/cfa/cfa_program_level_ii_financial_ratio_list.pdf), que también reconoce que existen variantes de ratios.

Los campos de saldos iniciales empiezan vacíos: la interfaz exige introducir los cinco antes de activar promedios, sin copiar el cierre como dato histórico. La interfaz no aplica balances o componentes incoherentes al resumen. No convierte un denominador inválido en cero ni presenta un ROE convencional cuando el patrimonio hace inapropiada esa interpretación. Los reportes de indicadores incluyen las entradas utilizadas y la base de cada ratio para facilitar su revisión.

### Préstamos

Se usa redondeo a dos decimales, mitad hacia arriba, por periodo. Es una convención del producto, no una regla bancaria universal. Para capital **10000**, tasa efectiva **1 % por periodo** y **12 pagos franceses**, se obtiene:

| Dato | Resultado v0.3 |
|---|---:|
| Cuota regular | 888.49 |
| Última cuota | 888.47 |
| Ajuste final | −0.02 |
| Intereses totales | 661.86 |
| Capital amortizado | 10000.00 |
| Saldo final | 0.00 |

El interés teórico no redondeado de v0.2 daba 661.85 al mostrarse con dos decimales. La diferencia de un céntimo proviene del cambio de convención. La aplicación muestra primera/última cuota, explica el ajuste y avisa si es material. No incluye comisiones, seguros ni impuestos; las unidades de tasa y plazo deben coincidir, como señala la documentación de [PMT de Microsoft](https://support.microsoft.com/en-us/excel/functions/pmt-function?nochrome=true).

### Proyecciones y comparación de estados

El impuesto del ejemplo comienza en **0 % como supuesto editable**; no se adopta una tasa legal sin conocer el caso. La proyección describe resultados y no caja. La comparación horizontal conserva la variación absoluta cuando la base no permite interpretar un porcentaje; las celdas no definidas se identifican como tales. No se genera una recomendación de inversión ni un dictamen de solvencia.

## 5. Seguridad de Excel y privacidad

La decisión principal es aceptar XLSX de **valores**, sin ejecución ni aceptación silenciosa de fórmulas. `openpyxl` puede leer valores almacenados de fórmulas sin recalcularlas, tal como explica su [documentación](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.reader.excel.html). Rechazarlas evita asumir que esa caché es actual.

Los archivos pasan controles de tamaño comprimido/descomprimido, estructura, número de hojas, filas, columnas, celdas, texto y compresión. Se rechazan entidades y DTD, referencias externas, macros y objetos fuera del formato. `defusedxml` se incorpora siguiendo la [recomendación de openpyxl](https://openpyxl.readthedocs.io/en/stable/). La validación por contenido y los límites complementarios son consistentes con las prácticas de [OWASP para cargas de archivos](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

La exportación obliga a que todo texto sea literal. Los porcentajes siguen siendo números: `0.125` con formato de porcentaje se ve como 12.50 % en Excel. Las celdas no definidas permanecen vacías, sin fingir cero.

La configuración local liga el servidor a `127.0.0.1`, mantiene CORS/XSRF habilitados, desactiva estadísticas de uso y oculta herramientas de despliegue en la interfaz habitual. No se incorporan llamadas de IA ni servicios financieros. Los datos aplicados viven en la sesión del servidor local y pueden perderse al reiniciar; la descarga es explícita.

Esta política no hace apta por sí sola una instalación pública. Faltan autenticación, límites de proceso, TLS, supervisión e infraestructura de aislamiento para ese uso. La app local tampoco incluye base de datos ni guardado automático.

## 6. Arquitectura y diseño

| Componente | Responsabilidad y beneficio |
|---|---|
| `finance.py` | Funciones sin interfaz, archivos ni red; más fáciles de probar y reutilizar. |
| `excel_io.py` | Un único contrato de lectura/exportación, con errores identificables y límites. |
| `ui.py` | Formularios y modelo aplicado por sesión, navegación y gráficos. |
| `i18n.py` | Textos de interfaz, unidades, fórmulas y encabezados en ES/EN. |
| `tests/` | Pruebas de cálculo, archivos, interfaz e integración. |

El diseño mantiene azul oscuro, verde y fondos claros, con indicadores en tarjetas, categorías de ratios, tablas legibles y barras agrupadas. Los formularios distinguen borradores de resultados aplicados. El resumen indica si cada fuente todavía contiene ejemplos. Las monedas son etiquetas y no conversiones.

La localización cubre controles, ayuda, mensajes propios y encabezados; conserva los datos escritos por el usuario. Algunos controles nativos de Streamlit o del navegador pueden seguir el idioma de esas herramientas. No se afirma una traducción automática de contenido financiero.

## 7. Validación realizada y límites de la evidencia

**Resultado final de la suite: 153 pruebas aprobadas, sin fallos.**

| Grupo | Casos | Qué demuestra |
|---|---:|---|
| Motor financiero | 77 | Referencias independientes, restricciones, promedios, invariantes monetarias y regresiones. |
| Archivos Excel | 45 | Ida/vuelta, números, formatos, fórmulas/cachés, duplicados, XML y límites. |
| Interfaz Streamlit | 23 | Siete módulos en ambos idiomas, formularios, navegación, estados y errores. |
| Integración | 8 | Sesiones aisladas, editor/importación hacia dashboard, reportes trazables y aplicación de préstamos, proyecciones y comparaciones. |
| **Total** | **153** | Cobertura combinada de las áreas modificadas; no una garantía universal. |

Se ejecutó además Ruff, revisión estática con Bandit y comprobación de consistencia de dependencias. El aviso inicial de Bandit por importar únicamente `ParseError` del módulo estándar se resolvió importando ese tipo desde `defusedxml`; el parser ya era el protegido. No se desactivó el control global ni se omitió una vulnerabilidad real para obtener un resultado limpio.

El inventario de **38 distribuciones de ejecución** se consultó con `pip-audit`; no reportó vulnerabilidades conocidas al momento de la revisión. Este resultado depende de la información disponible en su servicio de avisos y de las versiones exactas analizadas.

Se inició el servidor y se comprobó su respuesta HTTP. La interfaz se ejercitó mediante **Streamlit AppTest**, que ejecuta y examina la aplicación sin un navegador visual; véase su [documentación oficial](https://docs.streamlit.io/develop/concepts/app-testing). En el test de carga se sustituyó únicamente el widget de subida por un flujo de bytes, manteniendo activos el parser, la validación, el editor y el estado compartido.

### Lo que esta revisión no demuestra

- **Navegador visual:** no se completó una inspección con navegador real. El ejecutable instalado no estaba disponible y la descarga del navegador fue bloqueada por el entorno. Por tanto, tamaño de pantalla, interacción exacta de subida/descarga y apariencia final deben comprobarse en la PC del usuario.
- **Windows:** los paquetes binarios para Python 3.13/Windows x64 se resolvieron y descargaron correctamente. Eso verifica disponibilidad de dependencias; no equivale a haber ejecutado la suite en Windows. La ejecución realizada fue Linux/Python 3.12.16.
- **Excel de escritorio:** se verificaron los archivos con openpyxl y pruebas de ida/vuelta; no se abrió cada libro en Microsoft Excel ni LibreOffice.
- **CI remota:** el archivo de GitHub Actions está preparado, con Linux 3.12 y Windows 3.13, pero no se ejecutó en GitHub porque la versión no se publicó allí.
- **Auditoría externa:** no hubo revisión humana independiente, validación contractual bancaria ni prueba de penetración de un servicio.

La cobertura de líneas y los resultados exactos de herramientas están en `docs/VALIDACION.json`. El número de pruebas y la cobertura son evidencia sobre recorridos comprobados, no equivalentes a una certificación financiera.

## 8. Instalación, migración y publicación

La v0.3 se entrega como carpeta nueva. Debe conservarse la estructura completa de paquetes, pruebas y configuración; no basta reemplazar el antiguo `app.py`. La guía de instalación es `INICIO_RAPIDO.md` y usa el puerto **8503**, permitiendo conservar la v0.2 en 8502.

El ZIP incluye código, pruebas, licencia original, dependencias fijadas, guía, informes, cinco ejemplos XLSX ficticios y configuración de CI. No incluye entornos virtuales, cachés, archivos reales del usuario ni credenciales.

La publicación posterior en GitHub debería realizarse como una rama y solicitud de revisión cuando se compruebe el paquete en la PC. No se envió ninguna solicitud externa, no se publicó una web y no se modificó `main` durante esta entrega.
