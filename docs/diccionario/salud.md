# Diccionario de datos: gold de salud

Gold de Hospital Arvenia, un hospital ficticio: dotación, ingresos, salidas, plazas y contratos del personal de
enfermería, de enero de 2022 a setiembre de 2026, más la foto de apertura del 31/12/2021. Son datos sintéticos con
semilla fija. Lo usa el reporte de [Retención de enfermería](../../reportes/retencion-salud/spec.md). Son 11 archivos
Parquet en `reportes/retencion-salud/gold/`, exportados del Warehouse.

Convenciones:

- Los costos van en soles enteros y son estimados (spec, sección 9).
- `IdFecha` es `AAAAMMDD`.
- El corte es el 30/09/2026 y todo es de meses cerrados.
- No hay nombres, edad, sexo ni datos de salud: la persona es un código sintético.

Los datos nacen en el [generador](../../generadores/salud/__main__.py), pasan por la base del origen y la capa silver
([nb_silver](../../reportes/retencion-salud/fabric/nb_silver.Notebook/notebook-content.py)) y gold se arma en T-SQL con
[02_cargar_gold.sql](../../reportes/retencion-salud/sql/02_cargar_gold.sql).
`pruebas/integracion/test_diccionario.py` comprueba que estas tablas nombren exactamente las columnas de los Parquet.

## `dim_fecha`

Una fila por día, del 01/01/2010 al 31/12/2027: cubre los ingresos antiguos y los vencimientos posteriores al corte.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INT` | Clave del día, `AAAAMMDD` | Calendario común |
| `Fecha` | `DATE` | El día | Calendario común |
| `Anio` | `SMALLINT` | Año | De la fecha |
| `NumeroMes` | `SMALLINT` | Mes, de 1 a 12 | De la fecha |
| `NombreMes` | `VARCHAR` | Nombre del mes, con «Setiembre» | Calendario común |
| `NumeroDiaSemana` | `SMALLINT` | Día de la semana, 1 es lunes | De la fecha |
| `NombreDia` | `VARCHAR` | Nombre del día | Calendario común |
| `PrimerDiaMes` | `DATE` | Primer día de su mes | De la fecha |

## `dim_servicio`

10 servicios del hospital.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdServicio` | `SMALLINT` | Clave del servicio; su orden es el de la spec | Parámetros del sector |
| `NombreServicio` | `VARCHAR` | Nombre del servicio | Parámetros del sector |

## `dim_grupo`

2 grupos: enfermeras y técnicos.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdGrupo` | `SMALLINT` | Clave del grupo | Parámetros del sector |
| `NombreGrupo` | `VARCHAR` | `Enfermeras` o `Técnicos` | Parámetros del sector |
| `CostoSeleccion` | `INT` | Costo estimado de selección por salida | Spec, sección 9 |
| `CostoSobretiempo` | `INT` | Costo estimado de sobretiempo mientras se cubre | Spec, sección 9 |
| `CostoInduccion` | `INT` | Costo estimado de inducción de quien ingresa | Spec, sección 9 |

## `dim_persona`

1,488 personas, una fila por cada una.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `CodigoPersona` | `VARCHAR` | Código sintético | Generador |
| `FechaIngreso` | `DATE` | Primer día de trabajo; puede ser anterior a 2022 | Planilla |

## `dim_antiguedad`

4 tramos de tiempo entre el ingreso y la fecha del hecho.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdAntiguedad` | `SMALLINT` | Clave del tramo, en orden | Catálogo del generador |
| `NombreAntiguedad` | `VARCHAR` | De «Hasta 3 meses» a «Más de 3 años» | Spec, sección 5 |

## `dim_motivo`

7 motivos de salida y «No corresponde», que es la de los ingresos.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdMotivo` | `SMALLINT` | Clave del motivo; 0 es «No corresponde» | Parámetros del sector |
| `NombreMotivo` | `VARCHAR` | Lo que la persona declara al irse; no es una causa probada | Parámetros del sector |
| `Responsable` | `VARCHAR` | Quién actúa; vacío si el motivo no depende del hospital | Spec, sección 5 |
| `DaAccion` | `BIT` | Si el motivo lleva una acción | Spec, sección 5 |

## `hecho_movimiento`

Una fila por ingreso o salida posterior a la foto de apertura.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INT` | Fecha del movimiento | De `Fecha` |
| `Fecha` | `DATE` | Día del ingreso o de la salida | Planilla |
| `TipoMovimiento` | `VARCHAR` | `Ingreso` o `Salida` | Calculado |
| `IdServicio` | `SMALLINT` | Servicio de la persona | Planilla |
| `IdGrupo` | `SMALLINT` | Grupo de la persona | Planilla |
| `CodigoPersona` | `VARCHAR` | Persona | Planilla |
| `IdAntiguedad` | `SMALLINT` | Tramo al momento del movimiento | Calculado |
| `IdMotivo` | `SMALLINT` | Motivo de la salida; 0 en un ingreso | Planilla |
| `CostoSeleccion` | `INT` | Costo de selección; 0 en un ingreso | `dim_grupo` |
| `CostoSobretiempo` | `INT` | Costo de sobretiempo; 0 en un ingreso | `dim_grupo` |
| `CostoInduccion` | `INT` | Costo de inducción; 0 en un ingreso | `dim_grupo` |

## `hecho_dotacion_mes`

Una fila por persona vigente a cada fin de mes. Es una foto: se promedia entre meses y nunca se suma.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdFecha` | `INT` | Fin de mes, `AAAAMMDD` | De `FechaCierre` |
| `FechaCierre` | `DATE` | Fin de mes | `dim_fecha` |
| `IdServicio` | `SMALLINT` | Servicio de la persona | Planilla |
| `IdGrupo` | `SMALLINT` | Grupo de la persona | Planilla |
| `CodigoPersona` | `VARCHAR` | Persona | Planilla |
| `IdAntiguedad` | `SMALLINT` | Tramo al cierre | Calculado |

## `hecho_plaza`

Una fila por plaza por cubrir, desde que se abre.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdPlaza` | `INT` | Clave de la plaza | Base del origen |
| `IdFecha` | `INT` | Fecha de apertura, `AAAAMMDD` | De `FechaApertura` |
| `IdServicio` | `SMALLINT` | Servicio de la plaza | Base del origen |
| `IdGrupo` | `SMALLINT` | Grupo que la plaza pide | Base del origen |
| `FechaApertura` | `DATE` | Día en que se abre | Base del origen |
| `FechaCobertura` | `DATE` | Día en que ingresa quien la cubre; vacía si sigue abierta | Base del origen |
| `DiasParaCubrir` | `INT` | Días calendario entre apertura y cobertura; vacío si sigue abierta | Calculado |

## `hecho_contrato`

Una fila por contrato iniciado hasta el corte.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdContrato` | `INT` | Clave del contrato | Base del origen |
| `IdFecha` | `INT` | Fecha de inicio, `AAAAMMDD` | De `FechaInicio` |
| `CodigoPersona` | `VARCHAR` | Persona | Base del origen |
| `IdServicio` | `SMALLINT` | Servicio de la persona | Planilla |
| `IdGrupo` | `SMALLINT` | Grupo de la persona | Planilla |
| `IdTipoContrato` | `SMALLINT` | 1 es plazo fijo y 2, indeterminado | Base del origen |
| `FechaInicio` | `DATE` | Inicio del contrato | Base del origen |
| `FechaVencimiento` | `DATE` | Vencimiento; vacío en un indeterminado | Base del origen |
| `FechaFinEfectivo` | `DATE` | El menor entre vencimiento y salida; vacío si no tiene ninguno | Calculado |

## `aviso_calidad`

Una fila por aviso de las reglas R6 y R12, que no detienen la carga. En la carga publicada no hay ninguno.

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Regla` | `VARCHAR` | `R6` o `R12` | Carga de gold |
| `FechaCierre` | `DATE` | Fin de mes del aviso | Carga de gold |
| `Detalle` | `VARCHAR` | Qué se encontró | Carga de gold |

## KPI y medidas

Cada KPI de la [spec, sección 5](../../reportes/retencion-salud/spec.md#5-kpis), las columnas del gold de las que sale y
las medidas DAX del modelo que lo calculan.

| KPI | De qué columnas sale | Medidas |
|---|---|---|
| K1 Salidas | `hecho_movimiento`: filas `Salida` en los 12 meses | `Salidas`, `Salidas Año Anterior` |
| K2 Rotación | K1 entre el promedio de `hecho_dotacion_mes` por cierre | `Rotación`, `Dotación Promedio`, `Rotación Año Anterior` |
| K3 Salidas de más | K1 menos K1 del año anterior | `Salidas De Más` |
| K4 Salidas por motivo | K1 por `IdMotivo` | `Salidas De La Causa`, `Parte De La Causa` |
| K5 Permanencia al mes k | `hecho_movimiento`: ingresos y sus salidas | `Permanencia Mes 3`, `Permanencia Mes 12`, `Ingresos Del Grupo` |
| K6 Salidas por antigüedad | K1 por `IdAntiguedad` | `Salidas`, `Salidas Primer Año` |
| K7 Plazas por cubrir | `hecho_plaza`: abiertas al corte | `Plazas Abiertas` |
| K8 Días para cubrir una plaza | `hecho_plaza`: `DiasParaCubrir` | `Días Para Cubrir`, `Plazas Cubiertas` |
| K9 Contratos por vencer | `hecho_contrato`: vigentes que vencen en 90 días | `Contratos Por Vencer`, `Contratos Vencen 1 A 30` |
| K10 Costo estimado de reemplazo | `hecho_movimiento`: las 3 columnas de costo | `Costo Reemplazo` |
