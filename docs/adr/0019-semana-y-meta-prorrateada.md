# ADR 0019: La semana ISO, la meta prorrateada y las selecciones son medidas del modelo de Comercial

- Estado: aceptada
- Fecha: 2026-12-11
- Tramo: V3 Comercial, R4

## Contexto

El prototipo firmado de Comercial trabaja por semana ISO, con una meta que el plan fija por mes. El gold no trae la
semana (`dim_fecha`, 761 días, sin semana ISO) ni la meta por día. Las selecciones de zona, producto y agencia viven
en el panel del reporte, no en un segmentador sobre las dimensiones. El modelo tiene que dar sin tolerancia las mismas
cifras que `datos.json` (ADR 0014) y que las 92 cifras del manifiesto de banca.

## Decisión

- **Semana en el modelo.** `Fecha` suma `AnioIso`, `SemanaIso` y `ClaveSemana` (columnas calculadas). `Semana` es una
  tabla calculada desconectada con las 92 semanas de la S01 de 2025 a la S40 de 2026, ordenada por `Orden` (año ISO
  por 100 más semana). `EsParcial` marca la S01 de 2025. El corte es la medida `PA Fecha Corte` (30/09/2026); sin
  selección, la semana es la última cuyo `Fin` no pasa del corte.
- **Selecciones desconectadas.** `SelectorZona`, `SelectorProducto` y `SelectorAgencia` son tablas calculadas sin
  relaciones. Cada medida filtra la dimensión con `FILTER( VALUES( col ), NOT ISFILTERED( selector ) || col IN VALUES(
  selector ) )` y la aplica con `TREATAS`. No se usa `IF` con una tabla en cada rama: DAX no la tipa como tabla para
  `TREATAS` ni para `IN`. Las medidas del ranking de agencias ignoran `SelectorProducto`.
- **Meta prorrateada.** `Meta Desembolsos` (copia de Finanzas) suma el plan del mes. `Meta Prorrateada` recorre los
  meses presentes en el contexto (`VALUES( Fecha[PrimerDiaMes] )`) y reparte la meta del mes por días hábiles. De ella
  salen la meta de la semana, la de la semana a la fecha y la del mes a la fecha. La meta de una semana de 2025 va
  vacía (`ConMeta`).
- **Madurez.** `Umbral Madurez` vale 0.8. Con la cohorte decidida por debajo del umbral, los ΔPY de aprobación,
  conversión, en estándar y respuesta, y la variación de ingresadas, devuelven vacío. `Solicitudes Variación Año
  Anterior Bruta` queda oculta: sirve al cuadre de `datos.json`, que guarda la variación sin la regla de madurez.
- **Un filtro de fecha dentro de `CALCULATE` borra los demás de `Fecha`.** Las medidas de ventana usan `DATESBETWEEN`
  con bordes explícitos o `MAXX( FILTER( ... ) )`.
- **Cifras que el prototipo guarda con la precisión de DuckDB.** La mediana de monto de los pares (`Pares Mediana
  Monto`) se trunca a 4 decimales, que es lo que hace `MEDIAN` de DuckDB sobre un decimal fijo: el promedio de los dos
  valores centrales pierde el quinto decimal. El modelo replica la fuente (`TRUNC( ROUND( x, 6 ), 4 )`) y no la
  corrige. Los conteos y las sumas de las tasas usan `COALESCE( ..., 0 )` donde el SQL da 0 y DAX da vacío.
- **Cuadre partido.** El motor de Desktop topa cerca de 4 GB y acumula memoria entre consultas. `qa/cuadre*.dax` se
  parte en una consulta por familia (red, zona, producto y zona por producto del embudo; ejecutivos; pares;
  colocaciones; control; referencias) y `cuadrar_modelo.ps1` vacía la caché del motor antes de cada una y reintenta
  una vez si falla. `c14_fechas_invalidas` sale de `qa/cuadre.json`: pide las fechas de cada solicitud, que el
  agregado diario no trae, y la cubre la prueba dbt.

## Excepciones del BPA

Las declara la anotación `BestPracticeAnalyzer_IgnoreRules` del objeto. Todo lo demás pasa sin excepción.

| Objeto | Regla | Motivo |
|---|---|---|
| `Semana`, `SelectorZona`, `SelectorProducto`, `SelectorAgencia`, `EstadoSolicitud` | `REDUCE_USAGE_OF_CALCULATED_TABLES` | Son dimensiones pequeñas de apoyo que no existen en el gold; llevarlas al gold las separaría de la medida que las lee. |
| `Semana`, selectores | `ENSURE_TABLES_HAVE_RELATIONSHIPS` | Son desconectadas a propósito (ADR 0013). |
| `Ejecutivo` (partición) | `MINIMIZE_POWER_QUERY_TRANSFORMATIONS` | La cartera del ejecutivo se une al cargar, porque `dim_ejecutivo` y `dim_cartera_ejecutivo` son tablas distintas del gold. |
| `PA` y `LA` de fechas, claves y textos | `INTEGER_FORMATTING` | No son enteros. |
| `PA` y `LA` de soporte sin otro consumidor, y las medidas `Control ...` | `UNNECESSARY_MEASURES` | Las lee el reporte por su rol (R5) o la consulta de cuadre; sin visuales todavía no tienen otro consumidor. |

## Alternativas

- Agregar la semana ISO a `dim_fecha` en dbt: cambia el gold de V1 y su huella, que R4 no toca.
- Un segmentador sobre `Agencia[Zona]`: obliga a deshacer el filtro en las comparaciones y en el ranking, como el
  turno en el ADR 0013.
- Corregir la mediana al redondeo comercial: el modelo dejaría de cuadrar con `datos.json` sin que ninguna cifra
  visible cambie.
- Una sola consulta de cuadre: falla por memoria en el motor de Desktop.

## Consecuencias

- El PBIP de Comercial lleva unas 110 medidas por carpeta (Soporte, Meta, Desembolsos, Agencias, Embudo, Equipo,
  Colocaciones, Control) y todas las cifras de `qa/cuadre.json` cuadran sin tolerancia.
- `cuadrar_modelo.ps1` admite varios `cuadre*.dax`: Finanzas, Operaciones y los `cero-*` no cambian, tienen uno solo.
- R5 consume `PA Zona Elegida`, `PA Producto Elegido` y `PA Agencia Elegida` desde el reporte; si el drill-through hacia
  la página 2 no funciona sobre `SelectorAgencia[CodigoAgencia]`, lo anota y vuelve a Opus.
