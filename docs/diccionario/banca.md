# Diccionario de datos: gold de banca

Gold de Plenabank, un banco ficticio: datos sintéticos con semilla fija, calibrados con el agregado «Empresas
Bancarias» de BCRPData. Lo usa [Planeamiento financiero](../../reportes/finanzas-banca/spec.md) y lo comparte el
reporte Comercial. Son 12 archivos Parquet en `gold/banca/`, que se reproducen con
`python -m herramientas.construir_datos`.

Convenciones:

- Los montos van en millones de soles, `DECIMAL(18,4)`: la unidad mínima es 100 soles.
- En el estado de resultados, un ingreso es positivo y un gasto, negativo.
- `IdFecha` es `AAAAMMDD`. En los hechos mensuales es el primer día del mes.
- El real va de enero de 2025 a setiembre de 2026.

Cada columna nace en el [generador](../../generadores/banca/__main__.py) y pasa por un modelo de dbt sin cambiar de
nombre ni de valor. `pruebas/integracion/test_diccionario.py` comprueba que estas tablas nombren exactamente las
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

## KPI y medidas

Cada KPI de la [spec, sección 5](../../reportes/finanzas-banca/spec.md#5-kpis) y las medidas DAX del modelo de
Finanzas que lo calculan.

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
