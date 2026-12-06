# OpenFinance Excel

Aplicación open source para análisis financiero. Prototipo v0.1.

## Instalación local (Windows)

Instala Python 3.11 o 3.12 desde python.org. Abre PowerShell en la carpeta del proyecto:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

## Módulos
- VAN, TIR y recuperación simple para flujos convencionales periódicos.
- Ratios de liquidez, deuda, margen, ROA y ROE con saldos finales.
- Flujo de caja con importación y exportación XLSX. Primera hoja con encabezados Periodo, Ingresos, Egresos. Orden cronológico requerido.

## Pruebas

```powershell
.venv\Scripts\python.exe -m pytest -q
```

## Privacidad y limitaciones
Ejecutar localmente; no publicar datos financieros privados en GitHub. No hay conversión de monedas, auditoría contable, impuestos ni proyecciones automáticas en esta versión. Los resultados requieren revisión profesional. No usar como única base para decisiones financieras. La licencia MIT del repositorio original debe conservarse.
