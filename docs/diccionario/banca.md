# Diccionario de datos: gold de banca

Gold de Plenabank, un banco ficticio: datos sintéticos con semilla fija, calibrados con el agregado «Empresas
Bancarias» de BCRPData. Lo usan [Planeamiento financiero](../../reportes/finanzas-banca/spec.md) y
[Seguimiento comercial](../../reportes/comercial-banca/spec.md). Son 15 archivos Parquet en `gold/banca/`, que se
reproducen con `python -m herramientas.construir_datos`; Finanzas usa 12 y Comercial suma los 3 del embudo.

Convenciones:

- Los montos van en millones de soles, `DECIMAL(18,4)`: la unidad mínima es 100 soles.
- En el estado de resultados, un ingreso es positivo y un gasto, negativo.
- `IdFecha` es `AAAAMMDD`. En los hechos mensuales es el primer día del mes.
- El real va de enero de 2025 a setiembre de 2026. Las solicitudes ingresan desde el 02/12/2024.

Cada columna nace en el [generador](../../generadores/banca/__main__.py) y pasa por un modelo de dbt sin cambiar de
nombre ni de valor, salvo `hecho_solicitud_dia` y `dim_cartera_ejecutivo`, que dbt calcula. `pruebas/integracion/test_diccionario.py` comprueba que estas tablas nombren exactamente las
columnas de los Parquet.

## `dim_fecha`

Una fila por día, de diciembre de 2024 a diciembre de 2026. Generador:
[calendario común](../../generadores/comun/calendario.py) y [dimensiones](../../generadores/banca/dimensiones.py).
Modelo: [banca_dim_fecha](../../transformacion/modelos/banca/marts/banca_dim_fecha.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Clave del día, `AAAAMMDD` | Calculada de la fecha |
| `Fecha` | `DATE` | El día | Rango fijo del sector |
| `Anio` | `SMALLINT` | Año | De la fecha |
| `NumeroMes` | `TINYINT` | Mes, de 1 a 12 | De la fecha |
| `NombreMes` | `VARCHAR` | Nombre del mes, con «Setiembre» | Calendario común |
| `NumeroDiaSemana` | `TINYINT` | Día de la semana, 1 es lunes | De la fecha |
| `NombreDia` | `VARCHAR` | Nombre del día | Calendario común |
| `PrimerDiaMes` | `DATE` | Primer día de su mes | De la fecha |
| `EsDiaHabil` | `BOOLEAN` | Falso en sábado, domingo y feriado nacional | Feriados de la calibración |

## `dim_agencia`

121 filas: 120 agencias y la sede central. Generador: [dimensiones](../../generadores/banca/dimensiones.py).
Modelo: [banca_dim_agencia](../../transformacion/modelos/banca/marts/banca_dim_agencia.sql). El modelo de Finanzas
no la carga.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdAgencia` | `SMALLINT` | Clave de la agencia; 0 es la sede central | Correlativo |
| `CodigoAgencia` | `VARCHAR` | Código sintético: sigla de la zona y número | Siglas de la calibración |
| `NombreAgencia` | `VARCHAR` | «Agencia» más el código, o «Sede central» | Del código |
| `Zona` | `VARCHAR` | Una de 6 zonas, o «Sede central» | Calibración |
| `OrdenZona` | `TINYINT` | Orden de la zona; 0 es la sede | Posición en la calibración |
| `EsSede` | `BOOLEAN` | Verdadero solo en la sede central | Fijo |

## `dim_ejecutivo`

1,200 códigos sintéticos. Generador: [dimensiones](../../generadores/banca/dimensiones.py). Modelo:
[banca_dim_ejecutivo](../../transformacion/modelos/banca/marts/banca_dim_ejecutivo.sql). El modelo de Finanzas no la
carga.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdEjecutivo` | `SMALLINT` | Clave del ejecutivo | Correlativo |
| `CodigoEjecutivo` | `VARCHAR` | `EJ` y cuatro dígitos | De la clave |
| `IdAgencia` | `SMALLINT` | Agencia donde trabaja | Red de agencias del generador |

## `dim_producto`

5 filas: 4 productos de crédito y «Sin producto». Generador:
[dimensiones](../../generadores/banca/dimensiones.py). Modelo:
[banca_dim_producto](../../transformacion/modelos/banca/marts/banca_dim_producto.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdProducto` | `TINYINT` | Clave del producto; 5 es «Sin producto» | Correlativo |
| `NombreProducto` | `VARCHAR` | Empresas, MYPE, Consumo, Hipotecario o «Sin producto» | Calibración |
| `DescripcionProducto` | `VARCHAR` | Qué agrupa | Calibración |

## `dim_segmento`

4 segmentos de cliente. Generador: [dimensiones](../../generadores/banca/dimensiones.py). Modelo:
[banca_dim_segmento](../../transformacion/modelos/banca/marts/banca_dim_segmento.sql). El modelo de Finanzas no la
carga.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdSegmento` | `TINYINT` | Clave del segmento | Correlativo |
| `NombreSegmento` | `VARCHAR` | Banca Empresa, Pequeña Empresa, Personas Masivo o Personas Preferente | Lista fija |

## `dim_rubro`

16 filas: 9 líneas del estado de resultados, 4 totales sin filas en los hechos y 3 metas. Generador:
[dimensiones](../../generadores/banca/dimensiones.py). Modelo:
[banca_dim_rubro](../../transformacion/modelos/banca/marts/banca_dim_rubro.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdRubro` | `TINYINT` | Clave del rubro; sigue el orden del estado de resultados | Posición en la lista |
| `CodigoRubro` | `VARCHAR` | Código estable, como `ingresos_financieros` | Lista fija |
| `NombreRubro` | `VARCHAR` | Nombre que se muestra | Lista fija |
| `Signo` | `TINYINT` | 1 si suma a la utilidad, -1 si resta | Lista fija |
| `Tipo` | `VARCHAR` | `Resultado` o `Meta` | Lista fija |
| `EsTotal` | `BOOLEAN` | Total que se calcula en una medida, no en el dato | Lista fija |
| `NivelTotal` | `TINYINT` | Orden del total, de 1 a 4; 0 si no es total | Lista fija |
| `EsSaldo` | `BOOLEAN` | Meta de saldo: no se suma en el tiempo | Lista fija |

## `dim_escenario`

3 escenarios. Generador: [dimensiones](../../generadores/banca/dimensiones.py). Modelo:
[banca_dim_escenario](../../transformacion/modelos/banca/marts/banca_dim_escenario.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdEscenario` | `TINYINT` | 1 real, 2 plan, 3 forecast | Fijo |
| `CodigoEscenario` | `VARCHAR` | `AC`, `PL` o `FC` | Lista fija |
| `NombreEscenario` | `VARCHAR` | Real, Plan o Forecast | Lista fija |

## `hecho_desembolso`

Una fila por operación desembolsada, solo en días hábiles. Generador:
[desembolsos](../../generadores/banca/desembolsos.py). Modelo:
[banca_hecho_desembolso](../../transformacion/modelos/banca/marts/banca_hecho_desembolso.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdDesembolso` | `INTEGER` | Clave de la operación, en orden de fecha | Correlativo |
| `CodigoOperacion` | `VARCHAR` | `OP` y siete dígitos | De la clave |
| `IdFecha` | `INTEGER` | Día del desembolso | Sorteo entre los días hábiles del mes |
| `IdAgencia` | `SMALLINT` | Agencia que desembolsa | Sorteo con el peso de cada agencia en el producto |
| `IdEjecutivo` | `SMALLINT` | Ejecutivo a cargo | Sorteo entre los de la agencia para ese producto |
| `IdProducto` | `TINYINT` | Producto | Operaciones por mes y estacionalidad de la calibración |
| `IdSegmento` | `TINYINT` | Segmento del cliente | Sorteo con el peso de cada segmento en el producto |
| `Monto` | `DECIMAL(18,4)` | Monto, en millones de soles | Distribución lognormal acotada por producto |
| `TasaEfectivaAnual` | `DECIMAL(7,4)` | Tasa en puntos porcentuales | Serie de tasas del BCRP según producto y plazo, con ruido acotado |
| `PlazoMeses` | `SMALLINT` | Plazo | Distribución lognormal acotada por producto |

## `hecho_cartera`

Foto de fin de mes: una fila por mes, ejecutivo, producto, segmento y estado. Generador:
[cartera](../../generadores/banca/cartera.py). Modelo:
[banca_hecho_cartera](../../transformacion/modelos/banca/marts/banca_hecho_cartera.sql). Un saldo no se suma en el
tiempo: se toma el último mes del período.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Mes de la foto | Eje del sector |
| `IdAgencia` | `SMALLINT` | Agencia del ejecutivo | Red de agencias |
| `IdEjecutivo` | `SMALLINT` | Ejecutivo a cargo | Red de agencias |
| `IdProducto` | `TINYINT` | Producto | Mix de la calibración |
| `IdSegmento` | `TINYINT` | Segmento | Peso de cada segmento en el producto |
| `Estado` | `VARCHAR` | `Vigente`, `Refinanciado`, `Vencido` o `Judicial` | Transiciones mensuales por producto |
| `Saldo` | `DECIMAL(18,4)` | Saldo de créditos, en millones de soles | Retrocede desde el saldo de corte con las series del BCRP y se reparte conservando la suma |
| `NumeroCreditos` | `INTEGER` | Créditos de la fila | Saldo entre el ticket de cartera del producto, mínimo 1 |
| `SaldoProvisiones` | `DECIMAL(18,4)` | Provisiones acumuladas, en millones de soles | Cobertura objetivo sobre la cartera atrasada |

## `hecho_resultado`

El real: una fila por mes, agencia, producto y rubro. Generador:
[estado de resultados](../../generadores/banca/estado_resultados.py). Modelo:
[banca_hecho_resultado](../../transformacion/modelos/banca/marts/banca_hecho_resultado.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Mes contable | Eje del sector |
| `IdAgencia` | `SMALLINT` | Agencia, o la sede central | Reparto del total de cada línea |
| `IdProducto` | `TINYINT` | Producto, o «Sin producto» | Reparto por saldo, atraso o gasto |
| `IdRubro` | `TINYINT` | Línea del estado de resultados; sin totales ni metas | `dim_rubro` |
| `Monto` | `DECIMAL(18,4)` | Importe con su signo, en millones de soles | Primero el total de cada línea, después el reparto |

## `hecho_plan`

El plan aprobado (2025 y 2026) y el forecast de 2026: una fila por mes, escenario, agencia, producto y rubro o meta.
Generador: [plan](../../generadores/banca/plan.py). Modelo:
[banca_hecho_plan](../../transformacion/modelos/banca/marts/banca_hecho_plan.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Mes planeado | Eje del sector |
| `IdAgencia` | `SMALLINT` | Agencia, o la sede central | Forma del real del año anterior |
| `IdProducto` | `TINYINT` | Producto, o «Sin producto» | Forma del real del año anterior |
| `IdRubro` | `TINYINT` | Línea del estado de resultados o meta | `dim_rubro` |
| `IdEscenario` | `TINYINT` | 2 plan, 3 forecast | Fijo por bloque |
| `Monto` | `DECIMAL(18,4)` | Importe, en millones de soles | Plan: cifras fijadas en la calibración. Forecast: real hasta setiembre y, después, plan por la razón entre real y plan |

## `hecho_patrimonio`

Una fila por mes y escenario. Generador: [plan](../../generadores/banca/plan.py). Modelo:
[banca_hecho_patrimonio](../../transformacion/modelos/banca/marts/banca_hecho_patrimonio.sql). Se usa para el ROE.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Mes de cierre; el real empieza en diciembre de 2024 | Eje del sector |
| `IdEscenario` | `TINYINT` | 1 real, 2 plan, 3 forecast | Fijo por bloque |
| `PatrimonioCierre` | `DECIMAL(18,4)` | Patrimonio al cierre del mes, en millones de soles | Apertura más utilidad menos dividendos |
| `Dividendo` | `DECIMAL(18,4)` | Dividendo pagado en el mes, en millones de soles | Calibración; se paga una vez al año |

## `dim_cartera_ejecutivo`

1,200 filas, una por ejecutivo, 1 a 1 con `dim_ejecutivo`. Modelo:
[banca_dim_cartera_ejecutivo](../../transformacion/modelos/banca/marts/banca_dim_cartera_ejecutivo.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdEjecutivo` | `SMALLINT` | Clave del ejecutivo | `dim_ejecutivo` |
| `Cartera` | `VARCHAR` | `Empresa` (120), `Pyme` (240) o `Personas` (840) | Productos que coloca en `hecho_desembolso` |

## `hecho_solicitud`

Una fila por solicitud de crédito, con su estado al 30/09/2026. Generador:
[solicitudes](../../generadores/banca/solicitudes.py). Modelo:
[banca_hecho_solicitud](../../transformacion/modelos/banca/marts/banca_hecho_solicitud.sql). La regla está en el
[ADR 0018](../adr/0018-embudo-derivado-de-los-desembolsos.md).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdSolicitud` | `INTEGER` | Clave de la solicitud, en orden de ingreso | Correlativo |
| `CodigoSolicitud` | `VARCHAR` | `SOL` y siete dígitos | De la clave |
| `IdAgencia` | `SMALLINT` | Agencia | La de la operación, o la de una convertida de su mes |
| `IdEjecutivo` | `SMALLINT` | Ejecutivo a cargo | Igual que la agencia |
| `IdProducto` | `TINYINT` | Producto | Igual que la agencia |
| `IdSegmento` | `TINYINT` | Segmento del cliente | Igual que la agencia |
| `IdFechaIngreso` | `INTEGER` | Día hábil en que ingresa | Hacia atrás desde el desembolso |
| `IdFechaDecision` | `INTEGER` | Día de la aprobación o el rechazo; vacío sin decisión al corte | Ingreso más la respuesta |
| `IdFechaDesembolso` | `INTEGER` | Día del desembolso; solo en las desembolsadas | Fecha de la operación |
| `IdDesembolso` | `INTEGER` | Operación que resulta; solo en las desembolsadas | `hecho_desembolso` |
| `Estado` | `VARCHAR` | Uno de seis: `Desembolsada`, `Aprobada sin desembolso`, `Aprobada por desembolsar al corte`, `Rechazada`, `Desistida en evaluación` o `En evaluación al corte` | Tasas de la spec y fechas contra el corte |
| `MontoSolicitado` | `DECIMAL(18,4)` | Monto, en millones de soles | El de la operación, o la distribución de su producto |
| `DiasRespuesta` | `SMALLINT` | Días hábiles del ingreso a la decisión; vacío sin decisión | Rango y estándar de cada producto |

## `hecho_solicitud_dia`

El embudo agregado, que es lo que importa el modelo: una fila por día de ingreso, agencia, ejecutivo, producto,
segmento y estado. Modelo:
[banca_hecho_solicitud_dia](../../transformacion/modelos/banca/marts/banca_hecho_solicitud_dia.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INTEGER` | Día de ingreso de las solicitudes | `IdFechaIngreso` |
| `IdAgencia` | `SMALLINT` | Agencia | Grano |
| `IdEjecutivo` | `SMALLINT` | Ejecutivo | Grano |
| `IdProducto` | `TINYINT` | Producto | Grano |
| `IdSegmento` | `TINYINT` | Segmento | Grano |
| `Estado` | `VARCHAR` | Estado al corte | Grano |
| `NumeroSolicitudes` | `INTEGER` | Solicitudes de la fila | Conteo |
| `MontoSolicitado` | `DECIMAL(18,4)` | Monto solicitado, en millones de soles | Suma |
| `MontoDesembolsado` | `DECIMAL(18,4)` | Monto de las operaciones, en millones de soles | Suma de `hecho_desembolso` |
| `DiasRespuestaTotal` | `INTEGER` | Días de respuesta de las decididas | Suma |
| `DecididasEnEstandar` | `INTEGER` | Decididas dentro del estándar de su producto | Conteo |

## KPI y medidas

Cada KPI de la spec de su reporte y las medidas DAX del modelo que lo calculan.

### Planeamiento financiero

Los KPI de la [spec de Finanzas, sección 5](../../reportes/finanzas-banca/spec.md#5-kpis).

| KPI | Medidas |
|---|---|
| K1 Utilidad neta | `Utilidad Neta Real`, `Utilidad Neta Plan`, `Utilidad Neta Año Anterior`, `Utilidad Neta Forecast` |
| K2 ROE | `ROE Real`, `ROE Plan`, `ROE Año Anterior` |
| K3 Colocaciones | `Colocaciones Real`, `Colocaciones Plan`, `Colocaciones Año Anterior` |
| K4 Morosidad | `Morosidad Real`, `Morosidad Plan`, `Morosidad Año Anterior` |
| K5 Eficiencia | `Eficiencia Real`, `Eficiencia Plan`, `Eficiencia Año Anterior` |
| K6 Cobertura | `Cobertura Real`, `Cobertura Año Anterior` |
| K7 Margen financiero bruto | `Margen Financiero Bruto Real`, `Margen Financiero Bruto Plan` |
| K8 Palancas del puente | `Puente Volumen`, `Puente Mix`, `Puente Tasa`, `Puente Riesgo de Crédito`, `Puente Gastos`, `Puente Otros` |

### Seguimiento comercial

Los KPI de la [spec de Comercial, sección 5](../../reportes/comercial-banca/spec.md#5-kpis). La meta de la semana y
la del mes a la fecha salen de repartir el plan de cada mes por sus días hábiles. La mediana de los pares de un
ejecutivo (D6 de la spec) va con K2.

| KPI | Medidas |
|---|---|
| K1 Avance de desembolsos | `Desembolsos Semana`, `Meta Semana`, `Desembolsos Avance Semana`, `Desembolsos Mes a la Fecha`, `Meta Mes a la Fecha`, `Desembolsos Avance Mes`, `Meta Prorrateada` |
| K2 Operaciones y ticket | `Desembolsos Operaciones Semana`, `Desembolsos Operaciones Mes a la Fecha`, `Equipo Operaciones`, `Equipo Ticket`, `Pares Mediana Monto`, `Pares Mediana Operaciones` |
| K3 Solicitudes ingresadas | `Solicitudes Ingresadas`, `Solicitudes Ingresadas Año Anterior` |
| K4 Tasa de aprobación | `Solicitudes Aprobadas`, `Solicitudes Decididas`, `Solicitudes Aprobación`, `Solicitudes Aprobación Año Anterior` |
| K5 Conversión a desembolso | `Solicitudes Desembolsadas`, `Solicitudes Sin Desembolso`, `Solicitudes Conversión`, `Solicitudes Conversión Año Anterior` |
| K6 Tiempo de respuesta | `Solicitudes Respuesta Días`, `Solicitudes En Estándar`, `Estándar Respuesta Días` |
| K7 Colocaciones contra meta | `Colocaciones Saldo`, `Colocaciones Meta`, `Colocaciones Avance` |
| Fotos de producto (página 1) | `Foto Producto`, `Foto Monto`, `Foto Avance`, `Foto Variacion`, `Foto Contexto`, `Foto Orden` |
