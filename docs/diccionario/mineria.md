# Diccionario de datos: gold de minería

Gold de Minera Cuprandes, una minera ficticia: producción de mina de un tajo abierto en 27 turnos de 12 horas, del
17/09/2026 al 30/09/2026. Son datos sintéticos de una simulación de flota con semilla fija, sin fuente externa. Lo usa
el reporte de [Operaciones](../../reportes/operaciones-mineria/spec.md). Son 13 archivos Parquet que se exportan desde
Databricks y se versionan en [`reportes/operaciones-mineria/gold/`](../../reportes/operaciones-mineria/gold/), según la
[guía de operación](../../reportes/operaciones-mineria/databricks/README.md).

Convenciones:

- Las toneladas son métricas secas y enteras. Los minutos llevan un decimal.
- Un turno A va de 07:00 a 19:00 y un turno B, de 19:00 a 07:00; pertenece a la fecha en que empieza.
- `IdHora` es la hora del turno, de 1 a 12, y sirve también de hora de corte: el corte 7 de un turno A es las 14:00.
- Las categorías de tiempo son las de la guía de GMG (2020) que cita la spec.

Las dimensiones y `hecho_plan_hora` nacen en el [generador](../../generadores/mineria/__main__.py). Los ciclos y los
estados se reconstruyen en Databricks desde las lecturas de cada equipo, y los demás hechos se calculan ahí en SQL.
`pruebas/integracion/test_diccionario.py` comprueba que estas tablas nombren exactamente las columnas de los Parquet.

## `dim_turno`

27 turnos: dos por día y, el último día, solo el A. Modelo:
[dim_turno](../../reportes/operaciones-mineria/databricks/gold/dim_turno.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Clave del turno, en orden | Correlativo |
| `Fecha` | `DATE` | Día en que empieza | Parámetros del sector |
| `Letra` | `VARCHAR` | `A` de día o `B` de noche | Parámetros |
| `NombreTurno` | `VARCHAR` | Día, mes y letra, como `30/09 A` | Calculado |
| `FechaHoraInicio` | `TIMESTAMP` | Inicio del turno | Parámetros |
| `FechaHoraFin` | `TIMESTAMP` | Fin del turno | Inicio más 12 horas |
| `EsReferencia` | `BOOLEAN` | Verdadero en el turno guionado que el reporte abre | Último turno A |

## `dim_hora`

12 filas, una por hora del turno. Modelo:
[dim_hora](../../reportes/operaciones-mineria/databricks/gold/dim_hora.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdHora` | `TINYINT` | Hora del turno, de 1 a 12 | Correlativo |
| `HoraTurnoA` | `VARCHAR` | Hora de reloj en que empieza, en un turno A | Calculada |
| `CorteTurnoA` | `VARCHAR` | Hora de reloj en que termina, en un turno A | Calculada |
| `HoraTurnoB` | `VARCHAR` | Hora de reloj en que empieza, en un turno B | Calculada |
| `CorteTurnoB` | `VARCHAR` | Hora de reloj en que termina, en un turno B | Calculada |

## `dim_equipo`

28 equipos: 4 palas y 24 camiones. Modelo:
[dim_equipo](../../reportes/operaciones-mineria/databricks/gold/dim_equipo.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdEquipo` | `TINYINT` | Clave del equipo | Correlativo: palas y después camiones |
| `CodigoEquipo` | `VARCHAR` | Código sintético, como `P-03` o `C-14` | Parámetros |
| `Tipo` | `VARCHAR` | `Pala` o `Camión` | Parámetros |
| `Material` | `VARCHAR` | `Mineral` o `Desmonte` | Parámetros |
| `CapacidadNominalT` | `SMALLINT` | Carga útil nominal; vacía en las palas | Parámetros |

## `dim_categoria`

13 categorías de tiempo en jerarquía. Modelo:
[dim_categoria](../../reportes/operaciones-mineria/databricks/gold/dim_categoria.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdCategoria` | `TINYINT` | Clave de la categoría | Correlativo |
| `NombreCategoria` | `VARCHAR` | Nombre según GMG | Guía de GMG, tabla 1 |
| `IdCategoriaPadre` | `TINYINT` | Categoría que la contiene; vacía en Calendario | Guía de GMG, tabla 1 |
| `Nivel` | `TINYINT` | Profundidad, desde 1 | Calculado |
| `Orden` | `TINYINT` | Orden de la jerarquía | Igual a la clave |
| `EsProgramado` | `BOOLEAN` | Cuenta como Tiempo Programado | De la jerarquía |
| `EsDisponible` | `BOOLEAN` | Cuenta como Tiempo Disponible | De la jerarquía |
| `EsOperativo` | `BOOLEAN` | Cuenta como Tiempo Operativo | De la jerarquía |
| `EsTrabajo` | `BOOLEAN` | Cuenta como Tiempo de Trabajo | De la jerarquía |

## `dim_causa`

17 causas de tiempo, cada una en una categoría. Modelo:
[dim_causa](../../reportes/operaciones-mineria/databricks/gold/dim_causa.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdCausa` | `TINYINT` | Clave de la causa | Correlativo |
| `NombreCausa` | `VARCHAR` | Nombre de la causa | Spec, sección 7 |
| `IdCategoria` | `TINYINT` | Categoría de la causa | Spec, sección 7 |

## `dim_destino`

La chancadora primaria y dos botaderos. Modelo:
[dim_destino](../../reportes/operaciones-mineria/databricks/gold/dim_destino.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdDestino` | `TINYINT` | Clave del destino | Correlativo |
| `NombreDestino` | `VARCHAR` | Nombre del destino | Parámetros |
| `Rampa` | `VARCHAR` | Rampa por la que se llega | Parámetros |
| `AcarreoEstandarMinutos` | `DECIMAL(4,1)` | Acarreo cargado estándar de esa rampa | Parámetros |

## `dim_regla`

Las 4 reglas de la lista de acción. Modelo:
[dim_regla](../../reportes/operaciones-mineria/databricks/gold/dim_regla.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdRegla` | `TINYINT` | Clave de la regla | Correlativo |
| `CodigoRegla` | `VARCHAR` | `A1` a `A4` | Spec, sección 10 |
| `Prioridad` | `TINYINT` | 1 es la más urgente | Spec, sección 10 |
| `Forma` | `VARCHAR` | Forma con que se marca, además del color | Spec, sección 10 |
| `Condicion` | `VARCHAR` | Cuándo se cumple, en palabras | Spec, sección 10 |
| `Accion` | `VARCHAR` | Qué hacer | Spec, sección 10 |
| `UmbralMinutos` | `SMALLINT` | Minutos del umbral, si aplica | Parámetros |
| `UmbralCamiones` | `SMALLINT` | Camiones del umbral, si aplica | Parámetros |
| `UmbralPorcentaje` | `SMALLINT` | Porcentaje del umbral, si aplica | Parámetros |

## `hecho_ciclo`

9,641 filas, una por ciclo de camión que terminó su carga. Modelo:
[hecho_ciclo](../../reportes/operaciones-mineria/databricks/gold/hecho_ciclo.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | Simulación |
| `IdEquipo` | `TINYINT` | Camión | Simulación |
| `IdPala` | `TINYINT` | Pala que lo cargó | Simulación |
| `IdDestino` | `TINYINT` | Destino de la carga | Material de la pala |
| `IdHora` | `TINYINT` | Hora de la descarga; vacía si el turno terminó antes | Simulación |
| `Material` | `VARCHAR` | Material del camión | Parámetros |
| `Ruta` | `VARCHAR` | Rampa del destino | `dim_destino` |
| `FechaHoraLlegadaPala` | `TIMESTAMP` | Llegada a la pala | Simulación |
| `FechaHoraInicioCarga` | `TIMESTAMP` | Primer minuto de carga | Simulación |
| `FechaHoraFinCarga` | `TIMESTAMP` | Fin de la carga | Simulación |
| `FechaHoraLlegadaDestino` | `TIMESTAMP` | Fin del acarreo | Simulación |
| `FechaHoraFinDescarga` | `TIMESTAMP` | Fin de la descarga: ahí cuentan las toneladas | Simulación |
| `MinutosColaPala` | `DECIMAL(5,1)` | Espera en la pala, sin pausas | Simulación |
| `MinutosCarga` | `DECIMAL(5,1)` | Carga, sin pausas | Simulación |
| `MinutosAcarreo` | `DECIMAL(5,1)` | Acarreo cargado, sin pausas | Simulación |
| `MinutosColaDestino` | `DECIMAL(5,1)` | Espera en el destino, sin pausas | Simulación |
| `MinutosDescarga` | `DECIMAL(5,1)` | Descarga, sin pausas | Simulación |
| `MinutosRetorno` | `DECIMAL(5,1)` | Retorno vacío; vacío si no volvió a una pala | Simulación |
| `Toneladas` | `INTEGER` | Carga útil; 0 si no descargó | Distribución de los parámetros |

## `hecho_estado`

58,429 filas, una por intervalo continuo de un equipo en un estado. Los intervalos de un equipo no se cruzan y cubren
el turno entero. Modelo: [hecho_estado](../../reportes/operaciones-mineria/databricks/gold/hecho_estado.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | Simulación |
| `IdEquipo` | `TINYINT` | Equipo | Simulación |
| `IdCategoria` | `TINYINT` | Categoría de tiempo | De la causa |
| `IdCausa` | `TINYINT` | Causa | Simulación |
| `Lugar` | `VARCHAR` | Frente, rampa, destino o estacionamiento | Simulación |
| `FechaHoraInicio` | `TIMESTAMP` | Inicio del intervalo | Simulación |
| `FechaHoraFin` | `TIMESTAMP` | Fin del intervalo | Simulación |
| `FechaHoraFinPrevisto` | `TIMESTAMP` | Fin anunciado del mantenimiento o cambio de frente en curso | Programación del evento |
| `Minutos` | `DECIMAL(5,1)` | Duración | Fin menos inicio |

## `hecho_tiempo_hora`

36,506 filas, una por turno, hora, equipo, categoría y causa. Corta cada intervalo de `hecho_estado` en el borde de la
hora. Modelo:
[hecho_tiempo_hora](../../reportes/operaciones-mineria/databricks/gold/hecho_tiempo_hora.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | `hecho_estado` |
| `IdHora` | `TINYINT` | Hora del turno | `dim_hora` |
| `IdEquipo` | `TINYINT` | Equipo | `hecho_estado` |
| `IdCategoria` | `TINYINT` | Categoría de tiempo | `hecho_estado` |
| `IdCausa` | `TINYINT` | Causa | `hecho_estado` |
| `Minutos` | `DECIMAL(5,1)` | Minutos dentro de la hora | Suma de los tramos |

## `hecho_plan_hora`

1,296 filas, una por turno, hora y pala. Modelo:
[hecho_plan_hora](../../reportes/operaciones-mineria/databricks/gold/hecho_plan_hora.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | Parámetros |
| `IdHora` | `TINYINT` | Hora del turno | Parámetros |
| `IdPala` | `TINYINT` | Pala | Parámetros |
| `Toneladas` | `INTEGER` | Plan de la hora para la pala | Plan horario repartido entre las 4 palas |

## `hecho_estado_corte`

9,072 filas, una por turno, hora de corte y equipo. Modelo:
[hecho_estado_corte](../../reportes/operaciones-mineria/databricks/gold/hecho_estado_corte.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | `dim_turno` |
| `IdHora` | `TINYINT` | Hora de corte | `dim_hora` |
| `IdEquipo` | `TINYINT` | Equipo | `hecho_estado` |
| `IdCategoria` | `TINYINT` | Categoría del estado en el corte | `hecho_estado` |
| `IdCausa` | `TINYINT` | Causa del estado en el corte | `hecho_estado` |
| `Lugar` | `VARCHAR` | Dónde está | `hecho_estado` |
| `FechaHoraCorte` | `TIMESTAMP` | Instante del corte | Inicio del turno más la hora |
| `FechaHoraInicioEstado` | `TIMESTAMP` | Desde cuándo está en ese estado | `hecho_estado` |
| `MinutosEnEstado` | `DECIMAL(5,1)` | Minutos en el estado hasta el corte | Calculado |
| `FechaHoraFinPrevisto` | `TIMESTAMP` | Fin anunciado del evento programado | `hecho_estado` |
| `PlanCorteCamionT` | `INTEGER` | Plan al corte de un camión programado; no se suma entre camiones | Plan al corte entre camiones programados |

## `hecho_accion`

52 filas, una por turno, hora de corte, equipo y regla que se cumple. Modelo:
[hecho_accion](../../reportes/operaciones-mineria/databricks/gold/hecho_accion.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdTurno` | `TINYINT` | Turno | `hecho_estado_corte` |
| `IdHora` | `TINYINT` | Hora de corte | `hecho_estado_corte` |
| `IdEquipo` | `TINYINT` | Equipo con la acción | Regla |
| `IdRegla` | `TINYINT` | Regla que se cumple | `dim_regla` |
| `Minutos` | `DECIMAL(5,1)` | A1: detenido; A2: mayor espera; A4: lo que falta para el fin | Calculado |
| `Camiones` | `TINYINT` | A2: camiones en cola | Calculado |
| `DesvioAcarreoPct` | `DECIMAL(5,1)` | A3: acarreo de la última hora sobre el estándar, en % | Calculado |
| `FechaHoraFinPrevisto` | `TIMESTAMP` | A4: fin anunciado del evento | `hecho_estado_corte` |

## KPI y medidas

Cada KPI de la [spec, sección 5](../../reportes/operaciones-mineria/spec.md#5-kpis), las columnas del gold de las que
sale y las medidas DAX del modelo de Operaciones que lo calculan.

| KPI | De qué columnas sale | Medidas |
|---|---|---|
| K1 Toneladas reales al corte | `hecho_ciclo`: `Toneladas` con `IdHora` hasta el corte | `Toneladas`, `Toneladas al Corte`, `Toneladas del Turno` |
| K2 Plan al corte | `hecho_plan_hora`: `Toneladas` con `IdHora` hasta el corte | `Plan`, `Plan al Corte`, `Plan del Turno` |
| K3 Desvío contra el plan | K1 menos K2 | `Desvío al Corte`, `Desvío % al Corte` |
| K4 Ritmo requerido | Plan del turno menos K1, entre las horas que faltan | `Ritmo Requerido`, `Horas Restantes` |
| K5 Camiones produciendo | `hecho_estado_corte` con la categoría Productivo | `Camiones Produciendo`, `Camiones en Estado` |
| K6 Disponibilidad física | `hecho_tiempo_hora`: `Minutos` según las marcas de `dim_categoria` | `Disponibilidad Física`, `Disponibilidad al Corte`, `Disponibilidad Misma Letra` |
| K7 Uso de la disponibilidad | `hecho_tiempo_hora`: `Minutos` según las marcas de `dim_categoria` | `Uso de la Disponibilidad`, `Uso al Corte`, `Uso Misma Letra` |
| K8 Eficiencia operativa | `hecho_tiempo_hora`: `Minutos` según las marcas de `dim_categoria` | `Eficiencia Operativa`, `Eficiencia al Corte` |
| K9 Espera en cola | `hecho_ciclo`: `MinutosColaPala`; al corte, `hecho_estado_corte`: `MinutosEnEstado` | `Espera Mayor`, `Espera Media Última Hora`, `Ciclos Última Hora` |
| K10 Tiempo de ciclo | `hecho_ciclo`: suma de los minutos de cada fase | `Ciclo Medio` |
