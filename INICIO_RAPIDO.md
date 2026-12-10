# Abrir OpenFinance Excel v0.3 en Windows

Esta guía parte de tu situación: ya tienes Python 3.13.5 y Visual Studio Code. Conserva la carpeta v0.2 como respaldo.

## 1. Abre la carpeta correcta

Extrae el ZIP en una carpeta nueva. En VS Code: **Archivo → Abrir carpeta**. Selecciona la carpeta donde están `app.py`, `requirements-test.txt` y las carpetas `openfinance` y `tests`. No abras solo un archivo individual.

## 2. Abre una terminal

En VS Code: **Terminal → Nueva terminal**. Ejecuta estos comandos **de uno en uno**, esperando a que termine cada uno.

Primero crea el entorno:

```powershell
python -m venv .venv
```

Instala la aplicación y las herramientas de pruebas:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

No necesitas activar el entorno ni cambiar la política de ejecución de PowerShell. La instalación requiere Internet y puede tardar unos minutos. Si el comando devuelve un error, revisa el mensaje antes de continuar.

## 3. Comprueba las pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

El número exacto y el resultado de la entrega están en `AUDITORIA_v0.3.md`. Debe terminar con `passed` sin fallos. Que pase esta suite no convierte la herramienta en un sistema contable certificado.

## 4. Abre la aplicación

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
```

Abre http://127.0.0.1:8503 si el navegador no se abre solo. Mantén abierta la terminal. Si el puerto está ocupado por una ejecución anterior de v0.3, detén aquella con `Ctrl+C`; alternativamente usa `--server.port 8504` y abre ese puerto.

Después de instalar, también puedes hacer doble clic en `START_WINDOWS.bat`.

## 5. Prueba rápida con datos ficticios

1. En **Análisis financiero**, cambia Ventas netas de 800 a 1600 y pulsa **Aplicar y calcular**.
2. Regresa al **Resumen ejecutivo**: debe mostrar ventas de 1600 y margen neto de 6,25 %.
3. Cambia a inglés y vuelve al módulo: las ventas aplicadas deben conservarse.
4. En **Flujo de caja**, abre el apartado de importación, descarga la plantilla y prueba con datos ficticios.
5. Pulsa **Cargar en el editor**, revisa y pulsa **Aplicar y calcular**.
6. Descarga el reporte y abre las hojas Reporte, Datos y Supuestos. Para volver a importar cambios, modifica Datos y vuelve a indicar el saldo inicial en el formulario.

Los importes de las capturas anteriores pueden cambiar en préstamos por el redondeo a céntimos y en proyecciones porque el impuesto inicial ahora es 0 % como supuesto editable. Las convenciones se explican junto a los controles.

## Si algo no funciona

- **No se encuentra requirements-test.txt:** la terminal no está en la carpeta del proyecto. Abre la carpeta correcta desde VS Code.
- **No existe .venv\Scripts\python.exe:** el primer comando no terminó o se ejecutó en otra carpeta.
- **No se encuentra streamlit:** la instalación no terminó o se está usando otro Python. Copia el comando completo que incluye `.venv`.
- **Excel contiene fórmulas:** pega solo valores en la plantilla. El importador no recalcula fórmulas.
- **Datos no cambian:** pulsa Aplicar y calcular. Los resultados inferiores corresponden a los últimos datos aplicados, no a los borradores del formulario.
- **Cambios perdidos al cerrar:** no hay guardado automático; exporta los reportes antes de cerrar la sesión.

La v0.3 es una carpeta independiente. La entrega no modifica tu instalación anterior ni publica cambios en GitHub.
