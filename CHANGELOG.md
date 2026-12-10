# Cambios

## 0.3.0 — 2026-12-06

### Corregido

- Datos duplicados del dashboard y pérdida de datos al navegar: modelo aplicado compartido por sesión.
- Cronogramas inestables con tasas diminutas y condiciones extremas; validación del dominio y cálculo decimal.
- Ratios/resultados infinitos pese a entradas finitas; rechazo de booleanos y datos ambiguos.
- Lectura silenciosa de cachés de fórmulas; encabezados duplicados y reportes no reimportables.
- Protección de títulos, encabezados y supuestos exportados como texto literal.
- Sensibilidad que podía ocultar un VAN válido cuando un escenario vecino superaba el rango.

### Mejorado

- Promedios de saldos cuando se aportan valores iniciales, con bases de cálculo explícitas.
- Redondeo monetario por periodo y ajuste final de préstamos informado.
- Validación XML/ZIP y límites de libros; porcentajes XLSX numéricos.
- Formularios con aplicación explícita, interfaz ES/EN, tablas legibles y barras agrupadas.
- Reportes con datos, supuestos y entradas que permiten revisar el cálculo.
- Módulos separados, pruebas de interfaz/integración, dependencias fijadas, documentación y CI preparada.

### Cambios de comportamiento

- El impuesto de ejemplo comienza en 0 %; el usuario debe introducir su supuesto.
- La cuota final y el interés total pueden diferir unos céntimos de v0.2 por el redondeo periódico explícito.
- Un balance inconsistente no puede aplicarse al dashboard.
- Se rechazan archivos con fórmulas, vínculos, macros, imágenes u otras estructuras fuera del formato admitido.
- Los datos aplicados sobreviven a navegación/idioma; no existe persistencia entre sesiones.
- La importación de un reporte recupera sus filas de Datos; el saldo inicial y otros parámetros se vuelven a introducir.
- Código movido de archivos planos a `openfinance/`; mantener toda la carpeta al instalar.

## 0.2

Prototipo con siete módulos y 33 pruebas iniciales. La auditoría v0.3 distingue los fallos reproducibles de las aproximaciones metodológicas documentadas.
