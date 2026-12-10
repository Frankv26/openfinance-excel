# Auditoría de Excel y manejo de archivos — v0.2 → v0.3

Fecha de revisión: 6 de diciembre de 2026. Alcance: código `excel_io.py` del ZIP v0.2 suministrado y su sustitución por `openfinance/excel_io.py`. Se combinaron lectura del código, reproducciones pequeñas y pruebas automatizadas. Este informe no certifica un despliegue público ni equivale a una prueba de penetración de infraestructura.

## Hallazgos reproducidos y correcciones

| ID | Prioridad | Evidencia en v0.2 | Efecto | Corrección en v0.3 |
|---|---|---|---|---|
| EX-01 | Alta, integridad | Una celda con fórmula `=1+1` y valor almacenado `999` se importó como `999`. Se modificó solo el valor de caché del XML del XLSX de prueba. | Una fórmula sin recalcular podía alimentar resultados financieros obsoletos. La librería no calcula fórmulas. | Rechazo de fórmulas de celda en cualquier hoja antes de abrir el libro; se pide pegar solo valores. No se utiliza `data_only=True`. |
| EX-02 | Alta, integridad | Dos encabezados `Ingresos`, con valores `100` y `999`, se admitían y se seleccionaba `100`; pandas renombraba el segundo encabezado. | Ambigüedad silenciosa en los importes importados. | Validación de encabezados originales, incluidos espacios, mayúsculas y alias ES/EN; los duplicados se rechazan antes de crear el DataFrame. |
| EX-03 | Media, funcionalidad | `importar_excel(reporte(tabla,...), columnas)` fallaba porque el reporte tenía encabezados en la tercera fila y el lector esperaba la primera. | No era posible reimportar directamente el propio reporte. | Hoja `Datos`/`Data` con esquema canónico en fila 1, además de hoja de presentación y de supuestos. El lector selecciona la hoja de datos. |
| EX-04 | Media, endurecimiento de utilidad | Un título `=1+1` o un encabezado `=2+2` se exportaba con tipo de celda `f`. Las celdas de datos ya tenían protección literal. | La utilidad no era segura para títulos/encabezados no confiables. **La interfaz v0.2 usaba títulos constantes; no se demostró un camino de explotación mediante esos formularios.** | Todas las cadenas —títulos, encabezados, datos, supuestos— se escriben explícitamente como texto, sin hipervínculos automáticos. |
| EX-05 | Media, disponibilidad | Existían límites de 5 MB comprimidos, 40 MB declarados descomprimidos y 10 000 filas; faltaban límites de columnas, coordenadas, texto y proporción de compresión, y no se declaraba `defusedxml`. | Cobertura incompleta frente a archivos malformados o costosos de analizar. No se afirma que haya ocurrido un ataque. | Validación estructural OOXML, lectura XML con DTD/entidades externas prohibidas, límites adicionales y rechazo de paquetes ZIP ambiguos. |
| EX-06 | Media, usabilidad | El `except Exception` convertía cualquier error de importación en un mensaje genérico bilingüe. | Se perdía la distinción entre un archivo incorrecto y las validaciones esperadas. | `ExcelValidationError` con código estable y mensaje en el idioma elegido; captura limitada de errores conocidos del archivo. |

Los hallazgos se reproducen con datos ficticios; no se accedió a archivos financieros privados ni se ejecutaron macros. La lectura de una macro por openpyxl no implica ejecutarla. La v0.3 rechaza ese contenido como política explícita del formato admitido.

## Contrato de importación

- Se admiten libros XLSX de valores. No se recalculan ni se aceptan fórmulas almacenadas, aunque exista una caché numérica.
- Si existe exactamente una hoja llamada `Datos` o `Data`, se usa esa hoja. Si existen ambas, se pide al usuario resolver la ambigüedad. Si no existe ninguna, se usa la primera hoja.
- Los encabezados van en la primera fila de la hoja de datos. Para caja: `Periodo`, `Ingresos`, `Egresos`. Para comparación: `Cuenta`, `Anterior`, `Actual`.
- Se aceptan los alias ingleses `Period`, `Income`, `Expenses`, `Account`, `Previous`, `Current`, además de algunos equivalentes explícitos. El resultado conserva el esquema solicitado por el motor.
- Se descartan filas completamente vacías dentro del límite. Las celdas ausentes de una fila con datos permanecen ausentes; el motor financiero decide si son obligatorias.
- Se rechazan errores de Excel, encabezados ambiguos, vínculos externos, macros, objetos incrustados, conexiones, consultas y nombres definidos personalizados. Solo se permite el nombre interno de un filtro que contenga una referencia literal y acotada a celdas.
- Se ignoran las dimensiones declaradas no confiables y se revisan las coordenadas reales. Un libro que declara `A1:A1` pero contiene más filas no oculta esas filas al lector.
- No hay lectura por URL, ejecución de fórmulas ni extracción del ZIP al sistema de archivos. Los datos se procesan en memoria.

### Límites explícitos

| Recurso | Límite |
|---|---:|
| Archivo comprimido | 5 MiB |
| Suma de tamaños descomprimidos del paquete | 40 MiB |
| Una parte XML | 16 MiB |
| Entradas del ZIP | 512 |
| Proporción descomprimido/comprimido de una parte | 200 |
| Hojas | 10 |
| Filas de datos seleccionadas | 10 000 |
| Columnas por hoja | 32 |
| Celdas del libro | 700 000 |
| Elementos XML procesados | 2 000 000 |
| Longitud de texto por celda | 1 024 caracteres |
| Valor absoluto numérico exportable/importable | 10¹⁵ |

Son límites de operación del producto, no promesas de procesar cualquier archivo que mida menos de 5 MiB. Un archivo legítimo muy complejo, con imágenes o funciones no admitidas, debe simplificarse copiando valores a la plantilla. Los controles reducen recursos máximos procesados, pero no sustituyen aislamiento del proceso, límites de CPU/memoria y control de acceso si se transforma la herramienta local en un servicio público.

## Contrato de exportación

El reporte contiene tres hojas:

1. **Reporte/Report:** presentación, moneda, filtros, paneles congelados, números con dos decimales y porcentajes reales. Los gráficos de barras, cuando corresponden, son agrupados.
2. **Datos/Data:** valores y encabezados canónicos desde fila 1 para reimportar. No contiene fórmulas vivas.
3. **Supuestos/Assumptions:** versión, moneda, significado de celdas vacías y supuestos proporcionados por cada módulo.

Los porcentajes se guardan como números, por ejemplo `0.125` con formato `0.00%`, de modo que Excel muestre `12.50%` y mantenga su utilidad para cálculos posteriores. Los indicadores mixtos permiten asignar formato por fila a `Valor`. Un indicador no definido queda vacío y puede acompañarse de un estado explicativo; no se convierte en cero.

Todos los textos se fuerzan a tipo literal. Esto conserva exactamente cadenas como `=1+1` sin convertirlas en fórmulas. Se rechazan controles XML inválidos, sustitutos Unicode aislados, `U+FFFE`, `U+FFFF`, infinitos y valores extremos antes de serializar. Los archivos generados pasan el mismo control OOXML que los importados para evitar entregar reportes que no cumplan la propia política de lectura.

La hoja de presentación puede editarse para uso humano, pero para reimportar cambios se debe editar **Datos/Data**. No existe sincronización de hojas mediante fórmulas: son copias de valores del mismo cálculo al exportar.

## Pruebas ejecutadas

En esta revisión, `tests/test_excel_io.py` superó **45 pruebas** en el entorno Python 3.12 utilizado. Incluyen:

- Ida y vuelta de plantillas y reportes en español/inglés, con importes numéricos preservados.
- Ida y vuelta de un reporte de 10 000 filas.
- Encabezados duplicados, incluidos alias bilingües.
- Fórmulas en la hoja seleccionada y en hojas no seleccionadas; caché numérica incorrecta comprobada antes del rechazo.
- Títulos, encabezados y metadatos con apariencia de fórmulas, conservados como texto.
- Porcentajes y ratios mixtos con formato numérico y valores ausentes.
- Archivos inválidos, errores de celda, macros ficticias, hipervínculos externos, DTD/entidades XML y miembros ZIP duplicados.
- Exceso de compresión, tamaño y columnas; coordenadas de filas dispersas excesivas; dimensiones que intentan ocultar datos.
- Celdas con Unicode inválido y números demasiado grandes.

Este conjunto no demuestra que no existan vulnerabilidades en las dependencias, ni verifica la visualización de todas las versiones de Microsoft Excel o LibreOffice. El informe principal documenta el entorno completo de validación y los límites restantes.

## Referencias técnicas primarias

- [openpyxl: Security](https://openpyxl.readthedocs.io/en/stable/) recomienda `defusedxml` para endurecer el procesamiento de XML.
- [openpyxl: Tutorial](https://openpyxl.readthedocs.io/en/stable/tutorial.html) describe lectura/escritura y explica que `data_only` entrega el último valor almacenado de una fórmula, no un nuevo cálculo.
- [Python: XML Processing Modules](https://docs.python.org/3.12/library/xml.html) documenta amenazas XML y descompresión, y las diferencias entre protección del parser y límites de recursos.
- [OWASP: File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) recomienda validar contenido y formato, limitar tamaños y aplicar controles complementarios.
- [OWASP: CSV Injection](https://github.com/OWASP/www-community/blob/master/pages/attacks/CSV_Injection.md) describe la interpretación de entradas no confiables como fórmulas. La corrección aplicada aquí usa tipos literales XLSX; no promete que técnicas de escape CSV sean equivalentes.
