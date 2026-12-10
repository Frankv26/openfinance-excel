# Seguridad / Security

OpenFinance Excel v0.3 está diseñado para ejecutarse en una computadora local. La configuración liga el servidor a `127.0.0.1`, mantiene CORS y XSRF habilitados y desactiva las estadísticas de uso de Streamlit. El programa no implementa autenticación de usuarios ni aislamiento para un servicio público.

Los datos del usuario se procesan en memoria de la sesión. El código no llama a servicios de inteligencia artificial, servicios financieros ni API externas. Descargar un reporte sí crea un archivo en el equipo a través del navegador. Al reiniciar la sesión se pierde el trabajo no exportado. No introduzcas contraseñas ni credenciales en las hojas.

El importador acepta únicamente XLSX con valores; aplica límites y rechaza fórmulas, macros y referencias externas. Exporta textos literales y mantiene los números como números. Estas medidas reducen riesgos concretos, no constituyen una garantía general de ausencia de vulnerabilidades. La instalación inicial de dependencias requiere conexión a PyPI.

Antes de ofrecer la aplicación en un servidor: evaluar autenticación, TLS, controles de acceso, límites de recursos por proceso, retención de datos, registros y el aislamiento entre usuarios. Esa infraestructura no forma parte de esta entrega local.

Si encuentras un fallo, prepara un archivo ficticio mínimo y una descripción de la versión y los pasos. No publiques datos financieros reales, claves o detalles de explotación de un servicio activo en un issue público. Usa el mecanismo privado de reporte del repositorio si está habilitado; de lo contrario, comunica primero una solicitud de canal privado al mantenedor sin adjuntar datos sensibles.

## English

This release is a local application. It binds to loopback, keeps CORS/XSRF enabled and disables Streamlit usage statistics. It has no public-service authentication or per-user process isolation. Financial data stays in the running session unless the user downloads it. The application makes no financial API or AI service calls; initial dependency installation contacts PyPI.

Only bounded, value-only XLSX files are accepted; formulas, macros and external references are rejected. Exported strings are literal cells. Consult the audit report for the tested scope and remaining limits. Report vulnerabilities with fictional reproductions and no private data; use the repository's private reporting mechanism if available.
