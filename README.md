# OpenFinance Excel

**v0.3.0 · Análisis financiero local · Español / English · MIT**

Una aplicación para trabajar con indicadores, inversiones, flujo de caja, préstamos y escenarios desde el navegador de tu computadora. Conserva datos aplicados por sesión, explica las convenciones financieras y permite importar y descargar archivos Excel.

**Inicio en Windows:** lee [INICIO_RAPIDO.md](INICIO_RAPIDO.md). Para la revisión de esta versión, consulta [AUDITORIA_v0.3.md](AUDITORIA_v0.3.md). La aplicación es una herramienta de análisis: no sustituye un sistema contable ni recalcula obligaciones tributarias de un país.

## Qué incluye

| Módulo | Función |
|---|---|
| Resumen ejecutivo | Comparte los datos aplicados de Análisis financiero y Flujo de caja; identifica por separado los ejemplos y las fuentes actualizadas. |
| Evaluación de inversiones | VAN en t=0, TIR convencional, recuperación simple y sensibilidad a la tasa. |
| Análisis financiero | 23 indicadores con unidades, fórmulas y saldos iniciales opcionales para promedios. |
| Flujo de caja | Editor, XLSX, ingresos, egresos, saldo inicial, evolución y exportación. |
| Préstamos | Sistemas francés/alemán, tasa efectiva periódica, céntimos y ajuste final informado. |
| Proyecciones | Tres escenarios de resultados con supuestos de crecimiento, costos, gastos e impuesto. |
| Análisis vertical/horizontal | Variación absoluta, porcentual y proporciones respecto de una cuenta base. |

Los formularios tienen un botón **Aplicar y calcular**. Navegar o cambiar el idioma conserva los datos aplicados. Las ediciones pendientes se deben aplicar antes de salir de la vista. El resumen no concilia automáticamente el saldo de efectivo del balance con el flujo de caja: son fuentes independientes que el usuario debe hacer coherentes.

## Instalación

Objetivo de compatibilidad: Python 3.12 y 3.13. La entrega se probó en Linux/Python 3.12.16. Se resolvieron y descargaron los paquetes binarios para Windows x64/Python 3.13; la ejecución en la computadora Windows del usuario sigue siendo una comprobación distinta.

En PowerShell, dentro de esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

En macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run app.py
```

Dirección local: http://127.0.0.1:8503. Para detenerla, pulsa `Ctrl+C` en la terminal. `START_WINDOWS.bat` abre la app después de la instalación. Las dependencias de ejecución están separadas de las de pruebas/desarrollo; para solo usarla, basta `requirements.txt`. Las versiones directas y el conjunto transitivo probado se fijan mediante `constraints-tested.txt`.

## Uso de Excel

1. En Flujo de caja o Análisis vertical/horizontal, abre **Importar datos de Excel**.
2. Descarga la plantilla y sustituye los ejemplos por valores. Conserva los encabezados.
3. Selecciona el XLSX y pulsa **Cargar en el editor**.
4. Revisa los datos y pulsa **Aplicar y calcular**.
5. Descarga el reporte cuando los resultados sean correctos.

Caja: `Periodo`, `Ingresos`, `Egresos`. Comparación: `Cuenta`, `Anterior`, `Actual`. También se admiten sus encabezados en inglés. Periodos/cuentas deben ser únicos; ingresos y egresos son positivos. El orden de filas de caja se conserva, por lo que debes ingresarlas en orden cronológico.

Los reportes tienen hojas **Reporte**, **Datos** y **Supuestos** (o sus nombres ingleses). La hoja Datos conserva los números y encabezados para volver a importarlos. Para reimportar cambios de un reporte, edita Datos; las hojas de presentación son copias de valores, sin fórmulas que las sincronicen. El saldo inicial de caja se documenta en Supuestos pero **debe introducirse de nuevo en el formulario**: importar movimientos no importa automáticamente todos los parámetros.

Se aceptan XLSX de valores, hasta 5 MiB, 10 000 filas y 32 columnas, sujetos también a límites de estructura y descompresión. Las fórmulas, macros, objetos incrustados, vínculos externos y nombres definidos personalizados se rechazan. Si tu archivo contiene fórmulas, pega solo sus resultados como valores en la plantilla. No se ejecutan fórmulas de Excel. No se admiten XLS, XLSM, CSV ni plantillas con imágenes o conexiones.

## Convenciones financieras

- Una sola moneda por conjunto de datos. El selector cambia la etiqueta; **no convierte divisas**.
- VAN incluye el desembolso en t=0. La tasa es efectiva por periodo y los flujos deben ser equidistantes. TIR admite inversión inicial negativa y cobros posteriores no negativos; no es XIRR ni una solución para flujos con varios cambios de signo.
- Recuperación simple con interpolación lineal, sin descuento. Un resultado no definido no significa cero.
- ROA, ROE y rotaciones usan promedios apertura/cierre si se proporcionan saldos iniciales. En otro caso se declara el uso de saldos finales. Para activar promedios en la interfaz debes introducir los cinco saldos iniciales; los campos empiezan vacíos. La prueba ácida es una aproximación por sustracción de inventario y anticipos.
- Los ratios no se anualizan automáticamente. Los días del periodo son explícitos. La variación porcentual horizontal no se interpreta si el saldo anterior es no positivo.
- Los préstamos pagan al final del periodo, con redondeo `ROUND_HALF_UP` a dos decimales. La última cuota liquida el saldo pendiente. No incluyen comisiones, seguros ni impuestos. La unidad temporal elegida es una etiqueta y no convierte por sí sola una tasa anual a mensual.
- Las proyecciones son resultados, no caja. El impuesto inicial de 0 % es un supuesto editable, no una tasa legal ni una recomendación. No se modelan pérdidas fiscales acumuladas, capital de trabajo, financiamiento o legislación tributaria.

Detalles y límites: [auditoría financiera](docs/AUDIT_FINANCE.md) y [auditoría de Excel](docs/AUDIT_EXCEL.md).

## Privacidad y seguridad

Al ejecutarse con la configuración incluida, el servidor escucha solo en `127.0.0.1`. Los datos financieros están en memoria de la sesión; la aplicación no los envía a API de IA ni a servicios financieros. Reiniciar la sesión, cerrar el servidor o pulsar Restablecer ejemplos puede perder el trabajo sin exportar. No hay cuenta de usuario, base de datos, guardado automático ni servicio multiusuario autenticado. La instalación de dependencias requiere Internet.

Lee [SECURITY.md](SECURITY.md) antes de considerar un despliegue público. Esta entrega prepara una aplicación local, no una infraestructura pública con autenticación y aislamiento.

## Desarrollo y contribución

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check app.py openfinance tests scripts
python -m ruff format --check app.py openfinance tests scripts
python -m bandit -q -r openfinance app.py
python -m pip_audit --disable-pip --no-deps -r constraints-tested.txt
```

La configuración de GitHub Actions incluye Linux/Python 3.12 y Windows/Python 3.13. Está preparada para ejecutarse cuando se publique en el repositorio; no equivale a un resultado de CI remoto ya ejecutado. No uses datos reales en tests, capturas o issues. Consulta [CONTRIBUTING.md](CONTRIBUTING.md).

| Archivo/carpeta | Responsabilidad |
|---|---|
| `app.py` | Entrada de Streamlit. |
| `openfinance/finance.py` | Cálculos y validaciones; sin interfaz ni red. |
| `openfinance/excel_io.py` | Importación/exportación acotadas en memoria. |
| `openfinance/ui.py` | Formularios, estado de sesión y vistas. |
| `openfinance/i18n.py` | Textos, unidades y encabezados ES/EN. |
| `tests/` | Casos financieros, archivos adversos, interfaz e integración. |
| `docs/` | Hallazgos detallados y evidencia de validación. |
| `examples/` | Plantillas y reportes ficticios verificables. |

La estructura cambia frente a v0.2: abre la carpeta nueva completa, con `openfinance/`, `tests/` y `.streamlit/`. No basta con sustituir únicamente `app.py`. Los nombres de las funciones financieras se conservan dentro del nuevo paquete.

## English quick start

Install Python 3.12/3.13, create a virtual environment, then run `python -m pip install -r requirements-test.txt`, `python -m pytest -q` and `python -m streamlit run app.py` using that environment's Python. Open http://127.0.0.1:8503 and choose English in the sidebar.

Use **Apply and calculate** to commit valid inputs. Applied data survives navigation/language changes within a session. The executive overview shares committed financial and cash-flow data; it does not reconcile their accounting periods. Input content is not translated. XLSX imports accept values only, with Spanish/English column aliases. Reports include a human-readable sheet, canonical Data sheet and Assumptions sheet. Edit Data to reimport; re-enter the opening cash balance explicitly. Public hosting, authentication and durable storage are outside this local release.

## Licencia

MIT — Copyright (c) 2026 Frankv26. Se conserva [LICENSE](LICENSE) del repositorio original.
