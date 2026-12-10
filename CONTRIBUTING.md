# Contribuir a OpenFinance Excel

Gracias por ayudar a mejorar una herramienta que debe explicar sus supuestos y producir resultados verificables.

1. Describe el problema con datos ficticios y pasos reproducibles. Indica versión de Python, sistema operativo y versión de la aplicación.
2. Crea una rama para una corrección concreta. Evita mezclar cambios financieros y cambios visuales no relacionados.
3. Mantén los cálculos en `openfinance/finance.py`, el formato XLSX en `excel_io.py` y la presentación en `ui.py`/`i18n.py`.
4. Para una fórmula nueva, documenta convención, unidad temporal, tratamiento de ceros, valores negativos y fuente primaria. Prueba un ejemplo independiente y una condición límite relevante.
5. Para texto visible, incorpora español e inglés. No traduzcas ni modifiques datos del usuario.
6. Ejecuta las pruebas, Ruff y Bandit según README. No subas `.venv`, archivos financieros privados, credenciales ni caches.
7. Explica en la solicitud de extracción el problema, la corrección, cómo se comprobó y los límites restantes.

Las contribuciones están sujetas a la licencia MIT existente. La utilidad y la evidencia de los cambios son las prioridades.

## English

Use fictional reproducible examples, keep calculation/IO/UI concerns separate, document financial conventions with primary sources, and add tests for meaningful regressions. Translate interface strings into both languages without changing user data. Run the documented checks before opening a pull request. Never commit private financial records or credentials. Contributions use the existing MIT license.
