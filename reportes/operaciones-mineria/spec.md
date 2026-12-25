# Spec V2: Operaciones de carguío y acarreo de Minera Cuprandes

Estado: **firmada por Jurgen** (2026-12-08), con las **enmiendas 1, 2 y 3** firmadas el mismo día y la **enmienda 4**
aprobada en el pitch de R5 (2026-12-09), secciones 15 a 18. Es el paso R1 de la receta de cada reporte de la vitrina; el siguiente es R2 (datos). Los datos son sintéticos:
salen de una simulación de flota con semilla fija y de los parámetros de la sección 8, sin fuente externa. Las
definiciones de disponibilidad y uso se citan de la guía pública de GMG (sección 5).

## 1. Problema y alcance

El supervisor de turno de un tajo abierto decide cada hora a dónde mandar los camiones, a quién llamar y qué frente
priorizar. El dato está en el despacho de la flota, pero llega como una lista de estados que no dice si el turno va
al ritmo del plan ni qué atender primero.

**Dentro del alcance**

- Mina sintética Cuprandes: generador con semilla que simula cada ciclo de camión, staging y marts en dbt, gold en
  Parquet con sus cifras de control, modelo de Power BI y un reporte de 2 páginas con nivel operativo.
- Carguío y acarreo de un tajo: 4 palas, 24 camiones, una chancadora primaria y 2 botaderos.
- 27 turnos de 12 horas, del 17/09/2026 a las 07:00 al 30/09/2026 a las 19:00. El reporte abre en el último turno
  A, el del 30/09/2026, con corte a las 14:00.

**Fuera del alcance (camino de crecimiento, se documenta y no se construye)**

- Planta concentradora, perforación y leyes del mineral. La voladura entra solo como evento que detiene la flota.
- Costos, consumo de combustible y neumáticos.
- Tiempo real: el reporte es la foto de un turno con hora de corte elegible, no un tablero que se refresca solo.
- Seguridad por mina o por supervisor (Publish to Web no admite RLS).
- Factor de acoplamiento camión y pala: no se pudo leer su definición en una fuente primaria abierta (sección 14).

## 2. Empresa ficticia

**Minera Cuprandes S.A.**, operadora de un tajo abierto de cobre en los Andes, sin región ni ubicación real. El
nombre junta cobre y Andes, en el estilo corporativo de la vitrina. El tajo se llama «Tajo Norte».

Comprobación del 2026-12-08:

- Búsqueda web del nombre exacto: ninguna minera, empresa ni proyecto se llama así. Lo más cercano es Cuprum
  Resources, de Chile, que no se confunde.
- Descartados en la misma comprobación: Quenual (Minera Los Quenuales opera en el Perú), Antawasi (sin coincidencia
  exacta, pero se parece a Antamina y Antapaccay, dos tajos de cobre reales), Cobrenova y Altavira (sin coincidencia
  exacta; Jurgen eligió Cuprandes).
- Lista de términos prohibidos del autor: 0 coincidencias.

La minería es el sector de clientes reales del autor, así que la regla de oro se aplica con más cuidado: ningún
nombre de unidad, estructura de flota, umbral, causa de demora ni KPI viene de una mina real. Los códigos de equipo
(P-01, C-14) son sintéticos y cada definición cita una fuente pública.

## 3. Audiencia, nivel y ritmo

| Aspecto | Definición |
|---|---|
| Audiencia | Supervisor de turno de carguío y acarreo, en la sala de control |
| Nivel | Operativo: una lectura dominante, cifras legibles a 4 m, estado con forma además de color |
| Ritmo | Cada hora, durante el turno |
| Interacción | Mínima: turno y hora de corte en un solo selector en panel que abre la cabecera, sin fila de filtros, y una pestaña por página (enmiendas 3 y 4) |
| Prueba de los 5 segundos | «¿Vamos al ritmo del plan del turno?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPIs (sección 5) | Página |
|---|---|---|---|---|
| P1 | ¿Vamos al ritmo del plan del turno? | Pedir apoyo o reasignar frentes antes de que la brecha crezca | K1, K2, K3 | Turno en curso |
| P2 | ¿Qué equipo está detenido o lento, y por qué? | Llamar al operador, registrar la causa o mandar el equipo a mantenimiento | K5, K10, lista de acción | Turno en curso; Equipos |
| P3 | ¿Dónde hay cola? | Mover camiones de la pala con cola a la que no la tiene | K9, lista de acción | Turno en curso; Equipos |
| P4 | ¿A qué ritmo hay que ir para cerrar el turno en plan? | Priorizar frentes o avisar temprano que el plan no se cumple | K4 | Turno en curso |
| P5 | ¿Qué disponibilidad, uso y eficiencia deja el turno? | Qué entregar al turno siguiente y qué escalar a mantenimiento | K6, K7, K8 | Equipos |

## 5. KPIs

Las definiciones de tiempo citan la guía de GMG «Marco normalizado de clasificación del tiempo para equipos móviles
en la minería a cielo abierto» (2020), en su versión oficial en español (sección 14). Donde la vitrina fija una
convención propia, lo dice.

| # | KPI | Definición | Fuente pública |
|---|---|---|---|
| K1 | Toneladas reales al corte | Suma de las toneladas de los ciclos que terminan su descarga antes de la hora de corte. Convención propia: el ciclo cuenta en la hora de su descarga | Convención propia |
| K2 | Plan al corte | Suma del plan horario de las horas cerradas antes del corte | Convención propia; el plan se guarda por hora (sección 7) |
| K3 | Desvío contra el plan al corte | K1 − K2, en toneladas y en % de K2 | Convención propia |
| K4 | Ritmo requerido | (plan del turno − K1) / horas que faltan para el fin del turno, en t/h | Convención propia |
| K5 | Camiones produciendo | Camiones en Tiempo Productivo en el minuto del corte, sobre los 24 de la flota | Categoría «Tiempo Productivo» de GMG |
| K6 | Disponibilidad física | Tiempo Disponible / Tiempo Programado | GMG, tabla 3 |
| K7 | Uso de la disponibilidad | Tiempo Operativo / Tiempo Disponible | GMG, tabla 3 |
| K8 | Eficiencia operativa | Tiempo de Trabajo / Tiempo Operativo. Muestra el peso de las demoras (cola, voladura, detenciones) | GMG, tabla 3 |
| K9 | Espera en cola | Minutos que un camión espera en la pala antes de cargar. Se reporta la espera más larga al corte, con su lugar, y debajo la media por ciclo de los que empiezan a cargar en la hora anterior al corte (enmienda 3) | Convención propia |
| K10 | Tiempo de ciclo | Cola en pala + carga + acarreo + cola en destino + descarga + retorno, en minutos, por camión y por ruta. Los minutos de cada fase excluyen las pausas (sección 7) | Convención propia |

**Modelo de uso del tiempo (GMG, tabla 1).** Tiempo Calendario = Tiempo Programado + Tiempo No Programado. Tiempo
Programado = Tiempo Disponible + Tiempo Fuera de Servicio. Tiempo Disponible = Tiempo Operativo + En Espera (Espera
Operativa + Espera Externa). Tiempo Operativo = Tiempo de Trabajo + Demora Operativa. Tiempo de Trabajo = Tiempo
Productivo + Tiempo No Productivo. En los 27 turnos no hay Tiempo No Programado: el Tiempo Programado es igual al
Tiempo Calendario, y K6 usa ese denominador.

**Notación.** Gris para lo que va en plan. Ámbar y rojo solo en lo que pide acción, y siempre con forma: cuadrado
para prioridad 1, círculo para prioridad 2 y triángulo para prioridad 3, para no depender del color.

## 6. Escenarios y tiempo

| Escenario | Qué es | Origen |
|---|---|---|
| Real | Lo que pasó hasta la hora de corte | `hecho_ciclo`, `hecho_estado`, `hecho_tiempo_hora` |
| Plan | Plan horario del turno, por pala, tal como se aprobó antes del turno | `hecho_plan_hora` |

- **Turnos.** A de 07:00 a 19:00 y B de 19:00 a 07:00. Un turno B pertenece a la fecha en que empieza.
- **Hora de corte.** Se elige en la cabecera, de 08:00 a 19:00 en el turno A (de 20:00 a 07:00 en el B), con una
  tabla desconectada, el mismo patrón del mes de cierre de Finanzas (ADR 0009). Por defecto, 14:00. Todo lo que
  pasa después del corte queda fuera de cada cifra: así el reporte publicado deja repasar un turno hora por hora.
- **Turno.** Se elige en la cabecera; por defecto, el turno A del 30/09/2026.

## 7. Hechos y grano

Toneladas en toneladas métricas secas, sin decimales en el gold. Tiempos en minutos con un decimal.

| Hecho | Grano | Turno | Hora | Equipo | Pala | Categoría de tiempo | Causa | Destino | Filas esperadas |
|---|---|---|---|---|---|---|---|---|---|
| `hecho_ciclo` | Una fila por ciclo de camión | ✓ | ✓ | ✓ | ✓ | | | ✓ | ~10,000 |
| `hecho_estado` | Un intervalo continuo de un equipo en un estado | ✓ | | ✓ | | ✓ | ✓ | | ~60,000 |
| `hecho_tiempo_hora` | Una fila por turno, hora, equipo, categoría y causa, con sus minutos | ✓ | ✓ | ✓ | | ✓ | ✓ | | ~60,000 |
| `hecho_plan_hora` | Una fila por turno, hora y pala | ✓ | ✓ | | ✓ | | | | 1,296 |
| `hecho_estado_corte` | Una fila por turno, hora de corte y equipo, con su estado en ese minuto | ✓ | ✓ | ✓ | | ✓ | ✓ | | 9,072 |
| `hecho_accion` | Una fila por turno, hora de corte, equipo y regla que se cumple | ✓ | ✓ | ✓ | | | | | se mide en R2 |

**Columnas principales**

- `hecho_ciclo`: turno, camión, pala, destino, material (mineral o desmonte), ruta (rampa 1 o rampa 2), llegada a la
  pala, inicio y fin de carga, llegada y fin de descarga, hora de la descarga, minutos de cada fase y toneladas.
- `hecho_estado`: turno, equipo, inicio, fin, minutos, categoría de tiempo, causa y lugar (frente, rampa o destino).
  Cada fase de un ciclo es un intervalo; los intervalos de un equipo no se cruzan y cubren el turno entero.
- `hecho_tiempo_hora`: se deriva en dbt de `hecho_estado`, cortando cada intervalo en el borde de la hora. Con esto,
  K6 a K8 al corte son una suma de las horas cerradas.
- `hecho_plan_hora`: turno, pala, hora y toneladas de plan.
- `hecho_estado_corte` y `hecho_accion`: se calculan en dbt para cada hora de corte (sección 10). DAX solo filtra.

**Dimensiones**

| Dimensión | Miembros |
|---|---|
| `dim_turno` | 27 turnos, con fecha, letra (A o B), inicio, fin y la marca del turno de referencia |
| `dim_hora` | Horas 1 a 12 del turno, con su etiqueta de reloj según la letra del turno; también sirve de hora de corte |
| `dim_equipo` | P-01 a P-04 (palas) y C-01 a C-24 (camiones), con tipo, capacidad nominal y material asignado a cada pala y a cada camión (sección 8) |
| `dim_categoria` | Jerarquía de GMG: Calendario, Programado, No Programado, Disponible, Fuera de Servicio, En Espera (Operativa y Externa), Operativo, Demora Operativa, Trabajo, Productivo y No Productivo, con nivel y orden |
| `dim_causa` | Causas de la tabla de abajo, cada una con su categoría |
| `dim_destino` | Chancadora primaria (rampa 1), Botadero Este y Botadero Oeste (rampa 2), con su rampa y el acarreo estándar de esa rampa en minutos (sección 8) |
| `dim_regla` | Reglas de la lista de acción (sección 10), con umbral, prioridad, forma y texto |

**Causas y su categoría de GMG**

| Causa | Categoría | Por qué |
|---|---|---|
| Carga, acarreo, descarga y retorno | Productivo | Ciclo de carga y transporte (GMG, «Tiempo Productivo») |
| Cambio de frente y limpieza de frente | No Productivo | Ejemplos de GMG para Tiempo No Productivo |
| Cola en pala y cola en destino | Demora Operativa | Demora inherente a la operación |
| Espera de camión (pala sin camión que cargar) | Demora Operativa | Se «evitó su trabajo debido a demoras inherentes a la operación» (GMG, tabla 1); es la cola vista desde la pala |
| Voladura | Demora Operativa | Detiene la flota por una condición inmediata de la operación |
| Inspección de inicio de turno | Demora Operativa | Bajo control de la supervisión operativa |
| Detenido sin causa | Demora Operativa | Se mantiene así hasta que el operador registre la causa; dispara la regla A1 |
| Refrigerio y sin operador | Espera Operativa | Equipo disponible sin intención inmediata de operar, por decisión de la gerencia |
| Tormenta eléctrica | Espera Externa | Fuera del control de la gerencia operativa |
| Mantenimiento programado y falla | Fuera de Servicio | GMG no separa subcategorías; la causa las distingue |

**Reglas de modelado**

- **El plan vive por hora y por pala**, guardado como se aprobó: el plan horario no es parejo (arranque, refrigerio
  y cierre). Nunca se prorratea por minuto.
- **Plan al corte de un camión**: K2 dividido entre los camiones programados del turno (los que no tienen
  mantenimiento programado el turno entero), redondeado a la tonelada. Se calcula en dbt, en `hecho_estado_corte`,
  y no se suma entre camiones: el plan de la mina es K2. En el turno de referencia a las 14:00: 44,800 / 23 = 1,948 t.
- **Los intervalos de cada equipo suman 720 minutos por turno** (cifra C3). Un estado que cruza el corte cuenta solo
  hasta el corte.
- **Precedencia de estados.** Si dos estados caen en el mismo minuto, queda el de más arriba: fuera de servicio, sin
  operador, tormenta, voladura y detención sin causa, refrigerio, inspección y, al final, la fase del ciclo.
- **Los minutos de una fase excluyen las pausas.** Una voladura, un refrigerio, una tormenta, una detención o una
  falla es su propio intervalo; al terminar, el equipo retoma la fase donde la dejó. La fase suma solo sus minutos.
- **Las palas no paran por refrigerio**: tienen relevo. Los camiones paran 30 minutos en el lugar donde estén: los
  de número impar de 12:00 a 12:30 y los de número par de 12:30 a 13:00 (00:00 y 00:30 en el turno B).
- **Un camión detenido cede el puesto** (enmienda 2, D16). Si se detiene mientras carga en la pala o descarga en la
  chancadora, por cualquier parada (falla, refrigerio, detención sin causa u otra), no se mueve, pero el puesto queda
  libre: la pala carga por el otro lado y la chancadora recibe al siguiente. El camión queda primero en la cola de ese
  puesto y, al volver, termina la fase que dejó.
- **La chancadora es un destino, no un equipo**: su cola aparece como «cola en destino» de los camiones.
- **Los turnos son independientes.** Cada turno arranca con la flota vacía en el estacionamiento; un ciclo cortado
  por el fin del turno cuenta toneladas solo si descargó antes.

## 8. Parámetros de la simulación

No hay una fuente pública que calibre la mina: los parámetros son supuestos escritos y van a
`generadores/mineria/parametros.toml`. Ninguno viene de una mina real; son magnitudes del orden de un tajo grande de
cobre.

| Parámetro | Valor | Uso |
|---|---|---|
| Semilla | fija, una por sector | Dos corridas dan los mismos bytes |
| Flota | 4 palas, 24 camiones | P-01 y P-02 cargan mineral para la chancadora; P-03 y P-04, desmonte para los botaderos |
| Reparto y rutas | C-01 a C-12 llevan mineral (P-01 y P-02, a la chancadora por la rampa 1); C-13 a C-24, desmonte (P-03 al Botadero Este y P-04 al Botadero Oeste, por la rampa 2) | Material de cada camión y rampa de cada destino |
| Carga útil del camión | nominal 230 t; real normal con media de 228 t y desviación de 9 t, acotada entre 205 y 245 t | Toneladas de cada ciclo |
| Carga en pala | 4 pases, de 3.0 a 4.0 min | Fase de carga |
| Acarreo cargado | de 16 a 20 min por la rampa 1 o la 2 | Fase de acarreo |
| Acarreo estándar | 18.0 min por rampa: la mediana del acarreo cargado | Base de la regla A3, en `dim_destino` |
| Descarga | de 1.0 a 1.5 min | Fase de descarga |
| Chancadora | un punto de descarga, una descarga a la vez, sin tope de procesamiento | Su cola sale de los camiones que llegan juntos |
| Botaderos | descarga sin espera | Sin cola en destino |
| Retorno vacío | de 12 a 15 min | Fase de retorno |
| Inicio del turno | tras la inspección, cada camión va vacío del estacionamiento a su pala en 17 a 22 min (calibrado en la enmienda 2; antes, 15 a 20) | Fase de retorno; la pala espera camión |
| Asignación | cada camión vuelve a la pala con menos camiones esperando y en camino, dentro de su material; si empatan, sorteo con la semilla | Forma las colas |
| Pala fuera de servicio | los camiones en su cola o en camino van a la otra pala de su material, con 3 min de traslado (retorno); un camión detenido no se mueve | Falla o cambio de frente de una pala |
| Plan horario del turno | 5,200; 6,800 × 4; 5,600; 6,800 × 5; 4,800 t | Igual en cada turno; un cuarto por pala |
| Inspección de inicio | 15 min por equipo al empezar el turno | Demora operativa |
| Refrigerio | 30 min por camión operativo, por paridad del número (sección 7) | Espera operativa |
| Voladura | 40 min en los turnos A de los días pares (18 a 30/09); en los turnos sin guion empieza a una hora sorteada de 09:00 a 15:00, en múltiplos de 10 min | Demora operativa de toda la flota operativa |
| Fallas de camión | tiempo entre fallas exponencial, con media de 30 h (calibrada en la enmienda 2; antes, 40 h); reparación de 2 a 6 h | Fuera de servicio en los turnos sin guion |
| Fallas de pala | tiempo entre fallas exponencial, con media de 120 h; reparación de 1 a 3 h | Fuera de servicio en los turnos sin guion |
| Mantenimiento programado | en cada turno A sin guion, un camión de 07:00 a 15:00: C-01 el 17/09, C-02 el 18/09 y así hasta C-13 el 29/09 | Fuera de servicio |
| Sin operador | en cada turno sin guion, 2 o 3 camiones sorteados, desde el inicio del turno, de 3 a 6 h; al llegar el operador hacen la inspección y salen | Espera operativa |
| Limpieza de frente | en cada turno sin guion, 0, 1 o 2 por pala, de 10 a 20 min | No productivo de la pala; sus camiones esperan en cola |
| Cambio de frente | en cada turno sin guion, 25 % de probabilidad por pala, de 45 a 90 min, desde las 2 h hasta las 10 h del turno; fin previsto igual al fin real | No productivo de la pala; sus camiones pasan a la otra |
| Tormenta eléctrica | en 2 o 3 turnos del período, de 20 a 60 min | Espera externa |

Cada rango «de X a Y» sin otra distribución dicha es uniforme. Las fallas y los eventos que pasan el fin del turno se
cortan ahí (los turnos son independientes).

**Margen de calibración de R2.** Si el generador no deja C11 y C12 en su rango con estos valores, R2 puede mover solo
dos parámetros y lo declara en su ADR: el viaje de inicio del turno, de 12 a 22 min (centra C11), y la media entre
fallas de camión, de 30 a 60 h (centra C12). El resto queda fijo. R2 usó los dos (enmienda 2): el viaje de inicio
quedó en 17 a 22 min y la media entre fallas de camión en 30 h, el borde inferior del margen.

El plan horario se escribe por hora del turno: 07:00 5,200; de 08:00 a 11:00 6,800; 12:00 5,600; de 13:00 a 17:00
6,800; 18:00 4,800. El arranque y el cierre van bajos por la inspección y el cambio de turno; el mediodía, por el
refrigerio. La voladura no se descuenta del plan: el desvío la muestra.

**Turno de referencia guionado (30/09/2026, turno A).** Encima de la simulación se fijan estos eventos, que cuentan la
historia del canvas firmado:

| Hora | Evento | Efecto |
|---|---|---|
| 07:00 | Inicio con 23 camiones y 4 palas; C-19 en mantenimiento programado todo el turno | 720 min fuera de servicio |
| 09:40 a 10:20 | Voladura en el banco 3 | 40 min de demora operativa de 27 equipos |
| desde 10:30 | C-07 hace el acarreo cargado de la rampa 1 en 23.4 min, 30 % sobre el acarreo estándar (18.0 min) | Su acarreo pasa la regla A3 |
| 12:00 a 13:00 | Refrigerio escalonado de los camiones | 30 min de espera operativa por camión |
| 13:12 | C-14 se detiene sin registrar causa donde esté: en la rampa 2 si va en acarreo o en retorno | 48 min de demora sin causa al corte de las 14:00 |
| 13:30 | P-04 empieza un cambio de frente, con fin previsto a las 14:30 | Sus camiones pasan a P-03 |
| 13:35 a 13:55 | P-03 limpia el frente | Los camiones de P-03 y los que llegan de P-04 forman cola |
| 14:12 | El operador de C-14 registra la causa: falla | Fuera de servicio hasta las 15:42; luego termina la fase interrumpida y vuelve al ciclo |
| 14:30 | P-04 termina el cambio de frente | Vuelve a recibir camiones por la asignación |

El intervalo sin causa de C-14 (13:12 a 14:12) no se reclasifica cuando se registra la falla: cada corte ve lo que
se sabía a esa hora.

## 9. Cifras de control

Se acuerdan antes de construir. El generador (Python), dbt (SQL) y el modelo (DAX) las calculan por separado y tienen
que coincidir sin tolerancia. Las de tipo **exacta** salen de parámetros y valen desde ya. Las de tipo **rango** salen
de la simulación: la spec fija el rango, R2 congela el valor en el manifiesto y desde ahí también cuadran sin
tolerancia.

| # | Cifra | Tipo | Valor | Derivación |
|---|---|---|---|---|
| C1 | Plan del turno | exacta | 76,800 t; 19,200 t por pala | Suma del plan horario de la sección 8 |
| C2 | Plan al corte de las 14:00 del turno de referencia | exacta | 44,800 t; 11,200 t por pala | Horas de 07:00 a 13:00 del plan horario |
| C3 | Tiempo calendario | exacta | 720 min por equipo y turno; 544,320 min (9,072 h) en el período | 28 equipos × 27 turnos × 720 min |
| C4 | Plan del período | exacta | 2,073,600 t | 27 turnos × C1 |
| C5 | Toneladas por ciclo | igualdad | | La suma de toneladas de `hecho_ciclo` es igual al total del turno, por pala y por destino, en el manifiesto, en dbt y en DAX |
| C6 | Horas por estado | igualdad | | En cada turno, los minutos de `hecho_tiempo_hora` de cada equipo suman 720, y los de `hecho_estado` también |
| C7 | Eventos del turno de referencia | exacta | voladura 1,080 min; C-14 48 min al corte; P-04 30 min al corte; P-03 20 min de limpieza; C-19 720 min; refrigerio 690 min | Guion de la sección 8 (27 equipos × 40 min; 23 camiones × 30 min) |
| C8 | Disponibilidad física de los camiones al corte del turno de referencia | exacta | 95.83 % | (10,080 − 420) / 10,080: 24 camiones × 420 min, menos C-19 |
| C9 | Uso de la disponibilidad de los camiones al corte del turno de referencia | exacta | 92.86 % | (9,660 − 690) / 9,660 |
| C10 | Lista de acción del turno de referencia a las 14:00 | exacta | 4 filas: C-14 (A1), P-03 (A2), C-07 (A3) y P-04 (A4) | Guion y reglas de la sección 10 |
| C11 | Toneladas reales al corte del turno de referencia | rango | de 39,424 a 43,008 t | De 12 % a 4 % bajo C2 (enmienda 1: cubre la variación entre semillas) |
| C12 | Turnos sin guion, en el período | rango | cumplimiento del plan entre 90 % y 105 %; disponibilidad física de los camiones entre 85 % y 97 %; uso de la disponibilidad entre 80 % y 95 % | Cociente de sumas de los 26 turnos sin guion, no promedio de turnos. Prueba de que la simulación se ve como una mina en marcha |
| C13 | Ritmo requerido | igualdad | | (C1 − real al corte) / horas restantes, igual en SQL y en DAX para cada hora de corte |

## 10. Páginas

Plantilla de chrome `operativo`, modo oscuro, lienzo de 1920 × 1080 en la grilla de 12 px. Turno y hora de corte en la
cabecera, sin fila de filtros. La cabecera lleva el monograma de la empresa, el título del reporte y una pestaña por
página; la navegación de páginas de Power BI va apagada (enmienda 3). Cifras con el estándar del autor: coma de miles
y punto decimal (`41,320 t`). Pie de cada página: «Fuente: simulación de flota de Minera Cuprandes con semilla fija.
Datos sintéticos.» y el turno con su hora de corte.

**Página 1. Turno en curso (dirección O2, muro de sala).** Pensada para leerse a 4 m.

- Título de hallazgo dinámico, por ejemplo: «2,350 t bajo el plan a las 14:00; hace falta ir a 6,870 t/h para
  cerrar en plan».
- Tres cifras grandes: toneladas al corte con su desvío (K1 a K3), ritmo requerido contra la mejor hora cerrada
  hasta el corte (K4, enmienda 3) y camiones produciendo (K5), con el desglose de detenidos, en cola y en taller.
- Barra del turno en toneladas, sin eje de horas: real acumulado, marca del plan al corte y plan del turno
  (enmienda 3).
- «Qué hacer ahora»: la lista de acción ordenada por prioridad, con equipo, qué pasa y qué hacer.

**Página 2. Equipos por desvío (dirección O3, lista de acción primero).**

- Cuatro cifras: toneladas al corte, disponibilidad física, uso de la disponibilidad y espera en cola. Disponibilidad
  y uso van en gris, con los otros turnos de la misma letra al mismo corte como referencia (enmienda 3).
- Tabla de equipos ordenada por desvío en toneladas contra su plan al corte (el de una pala, de `hecho_plan_hora`;
  el de un camión, la regla de la sección 7), con estado en el minuto del corte, toneladas, barra de desvío, el
  ciclo medio de cada camión (K10, enmienda 3) y una línea de las toneladas por hora. Rojo y ámbar solo en las
  filas con acción; el resto, en gris.
- Toneladas por hora contra el plan horario.
- Eventos del turno: inicio, voladura, detenciones, cambios de frente, mantenimientos y limpiezas, con su hora. Las
  colas se ven en la regla A2 (enmienda 3).

**Lista de acción.** Las reglas viven como datos en `dim_regla` y se evalúan en dbt para cada turno y cada hora de
corte:

| Regla | Condición en el minuto del corte | Prioridad y forma | Acción sugerida |
|---|---|---|---|
| A1 | Equipo en «Detenido sin causa» desde hace 15 min o más | 1, cuadrado | Llamar al operador y registrar la causa |
| A2 | Pala con 3 o más camiones en «cola en pala», y el que más espera lleva 10 min o más en ese estado | 2, círculo | Mover camiones a la pala con menos cola |
| A3 | Camión cuyo acarreo cargado medio, en los acarreos que terminan en la última hora antes del corte, pasa en 25 % o más el acarreo estándar de su rampa | 2, círculo | Revisar en la próxima descarga |
| A4 | Evento programado (cambio de frente o mantenimiento) que debe terminar en 60 min o menos | 3, triángulo | Confirmar el fin a tiempo |

Los umbrales son parámetros de la vitrina, no de una operación real.

**Overlays.** «¿Cómo leer?» (qué es el corte, cómo se cuenta una tonelada, formas y colores de la prioridad, el
modelo de tiempos de GMG y tres lecturas que no son errores, enmienda 3) y «Origen y cifras de control» (semilla,
guion del turno de referencia, C1 a C13 con su estado y la cita de GMG).

## 11. Supuestos del generador

- Simulación de eventos discretos por ciclo: cola en pala, carga, acarreo, cola en destino, descarga y retorno. Los
  tiempos de cada fase salen de distribuciones acotadas con la semilla (sección 8).
- La asignación dinámica forma las colas; nada fija una cola a mano. En el turno de referencia, la cola de P-03 sale
  de un evento del guion (la limpieza de frente de 13:35 a 13:55) y de la asignación, no de un número escrito.
- Fallas, voladuras y tormentas se sortean con la semilla en los turnos sin guion. En el turno de referencia no se
  sortea ninguna: solo pasa el guion, y por eso C7 a C10 son exactas.
- Las toneladas reales salen de la simulación y no se fuerzan a un total. Por eso C11 y C12 son rangos hasta R2.
- El generador escribe el raw en Parquet con manifiesto sha256, igual que banca (ADR 0002).

## 12. Decisiones

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D1 | Nombre Cuprandes (Jurgen, 2026-12-08) | Cobrenova y Altavira | Jurgen eligió el que menos se parece a una entidad real |
| D2 | Tajo de cobre sin región real | Una mina o región reales | La regla de oro; la minería es el sector del cliente |
| D3 | 27 turnos con turno y hora de corte elegibles en una tabla desconectada | Un solo turno | Sin otros turnos no hay contra qué comparar la mejor hora y el selector queda vacío |
| D4 | Turno de referencia guionado sobre la simulación | Puro azar | El reporte necesita una historia que contar a las 14:00, la del canvas firmado |
| D5 | Plan guardado por hora y pala | Plan del turno prorrateado en DAX | El plan horario no es parejo; guardarlo permite cuadrarlo (C2) |
| D6 | Lista de acción y estado al corte calculados en dbt | Reglas en DAX | En SQL se prueban y se cuadran (C10); DAX solo filtra |
| D7 | Disponibilidad y uso según GMG (2020) | La fórmula de un fabricante | Guía pública de la industria, con versión oficial en español |
| D8 | Tonelada contada en la hora de su descarga | Contada al cargar | Es cuando el material llega a destino; la regla es la misma en Python, SQL y DAX |
| D9 | Cifras exactas por parámetros y rangos para lo que sale de la simulación | Totales primero, como en banca | Forzar el total le quitaría la simulación; el rango se congela en R2 |
| D10 | Factor de acoplamiento fuera | Incluirlo citando de memoria | No se pudo leer su definición en una fuente primaria abierta; la cola ya responde P3 |
| D11 | A3 compara el acarreo cargado contra un estándar de la rampa (enmienda 1) | El ciclo entero, o la mediana del turno | El acarreo es la mitad del ciclo: 30 % más lento en el acarreo mueve el ciclo solo 12 % a 15 %. Contra la mediana del turno, C-07 queda entre 25.7 % y 33.7 %, a 0.7 puntos del umbral; contra el estándar, en 30.0 % exacto |
| D12 | La cola de P-03 sale de una limpieza de frente en el guion (enmienda 1) | Una cola escrita a mano o buscar una semilla | Sin evento, A2 se cumple en 11 % a 14 % de las semillas; con la limpieza, en todas. Una semilla buscada se rompe con cualquier ajuste |
| D13 | Chancadora sin tope de procesamiento (enmienda 1) | Un tope en t/h | Con tope, C-07 a veces no cierra un acarreo en la última hora y C10 baja a 98 % o 99 % |
| D14 | C11 de 12 % a 4 % bajo C2 (enmienda 1) | De 10 % a 6 % | Las toneladas al corte varían 583 t entre semillas: el rango firmado cubría 87.8 %; el nuevo, 99.8 % |
| D15 | C12 en el período, como cociente de sumas (enmienda 1) | Por turno | Por turno, el cumplimiento va de 72 % a 114 % (p1 y p99) y un turno B sin fallas pasa 97 % de disponibilidad: exigirlo por turno obliga a buscar semilla |
| D16 | Un camión detenido cede el puesto, sin excepciones (enmienda 2) | Ocuparlo siempre, u ocuparlo solo en refrigerio | Ocupándolo, C-14 se detiene mientras P-03 lo carga y la bloquea de 13:12 a 15:42: P-03 sale «sin camión» con 10 camiones en cola. Ocuparlo solo en refrigerio para la pala 30 min, contra el relevo de las palas (sección 7) |
| D17 | K9 muestra la espera más larga al corte como cifra principal (enmienda 3) | La media de la última hora como cifra principal | A las 14:00 la media es 1.7 min y la mayor, 21.4 min en P-03: la media tapaba la cola que pide acción |
| D18 | K4 se compara con la mejor hora cerrada hasta el corte (enmienda 3) | La mejor hora del turno completo | Una hora que todavía no pasó no se conoce al corte: el reporte repasa el turno hora por hora |
| D19 | Los eventos del turno no listan las colas (enmienda 3) | Un evento por cola | Las colas salen de la asignación minuto a minuto; ya las muestran A2, la espera y la tabla de equipos |
| D20 | Pestañas propias en la cabecera y navegación de Power BI apagada (enmienda 3) | Las pestañas de página de Power BI | Regla de la vitrina para todo tablero: la navegación es parte del diseño, con la página activa marcada y el área de cada botón calculada |

## 13. Enmiendas a la arquitectura aprobada

La arquitectura del pitch (2026-12-07) se cambia en tres puntos:

1. Páginas: «Turno en curso» y «Equipos por desvío», como las direcciones O2 y O3 firmadas en el canvas de V0, en
   lugar de «Turno en curso» y «Detalle de equipo». El detalle de equipo podía volver como tooltip en R3; no volvió,
   porque la tabla de la página 2 ya lo da (enmienda 3).
2. La chancadora es un destino y no tiene modelo de tiempos propio: su efecto aparece como cola en destino (sección 7).
3. Hechos nuevos `hecho_estado_corte` y `hecho_accion`, que precalculan el corte en dbt (D6).

## 14. Fuentes consultadas el 2026-12-08

- Global Mining Guidelines Group (GMG), «A Standardized Time Classification Framework for Mobile Equipment in Surface
  Mining: Operational Definitions, Time Usage Model, and Key Performance Indicators», publicada el 31/08/2020:
  https://gmggroup.org/a-standardized-time-classification-framework-for-mobile-equipment-in-surface-mining-operational-definitions-time-usage-model-and-key-performance-indicators/
- Versión oficial en español, «Marco normalizado de clasificación del tiempo para equipos móviles en la minería a
  cielo abierto» (tabla 1, categorías de tiempo; tabla 3, indicadores clave):
  https://gmggroup.org/wp-content/uploads/2024/08/MARCO-NORMALIZADO-DE-CLASIFICACION.pdf. La guía dice que sus
  categorías y definiciones «no pretenden ser estándares de la industria», sino recomendaciones.
- Factor de acoplamiento: Burt y Caccetta, «Match factor for heterogeneous truck and loader fleets», International
  Journal of Mining, Reclamation and Environment 21(4), 2007, https://doi.org/10.1080/17480930701388606. Solo se
  leyó el resumen; el texto no está abierto (D10).

## 15. Enmienda 1 (2026-12-08)

R2 se detuvo antes de escribir código: con el guion firmado, C10 no podía ser exacta. Las reglas A3 (C-07) y A2
(P-03) casi nunca se cumplían. La enmienda resuelve eso y los vacíos que dejaba la spec, sin buscar semilla.

**Qué cambió**

- A3 compara el acarreo cargado contra el acarreo estándar de la rampa (D11), y C-07 lo hace en 23.4 min.
- El guion suma la limpieza de frente de P-03 de 13:35 a 13:55, que forma la cola de A2 (D12). A2 queda escrita
  sin ambigüedad, y su acción ya no exige el mismo material: a las 14:00, P-03 es la única pala de desmonte en marcha.
- Causa nueva «Espera de camión» para la pala sin camión (sección 7), con la definición de Demora Operativa de GMG.
- Plan al corte de un camión, precedencia de estados, fases sin pausas, refrigerio por paridad y turnos
  independientes (sección 7).
- C-14: se detiene donde esté, registra falla a las 14:12 y vuelve a las 15:42 (sección 8).
- Parámetros de flota y de los turnos sin guion, con el margen de calibración de R2 (sección 8).
- C7 suma la limpieza de P-03; C11 pasa a de 12 % a 4 % bajo C2 (D14); C12 se mide en el período (D15).

**Comprobación.** Se hizo con una simulación desechable de eventos discretos, con estos parámetros; no se versionó,
porque R2 vuelve a medir todo con su generador. Esa simulación dejaba al camión detenido ocupando su puesto: la
enmienda 2 lo cambia y vuelve a medir C11, C12 y A2 (sección 16).

| Prueba | Semillas | Resultado |
|---|---|---|
| Guion firmado, sin la limpieza de P-03 | 300 | A2 solo en P-03: 11 % a 14 % (repite el hallazgo) |
| C10 con la enmienda | 1,000 | 100 %. P-03 a las 14:00: 4 camiones en cola como mínimo y 7 de mediana; espera mayor de 11.4 min como mínimo y 19.3 de mediana. C-07 en 30.0 % en todas; otro camión no puede pasar A3 (su acarreo más largo, 20 min, queda 11 % sobre el estándar) |
| C11 con la enmienda | 1,000 | Media 41,275 t (7.9 % bajo C2), desviación 583 t; 99.8 % dentro del rango |
| C12 en el período | 100 × 26 turnos | Cumplimiento 98.6 % (de 93.9 % a 102.6 %), disponibilidad física 91.1 % (de 88.7 % a 92.5 %), uso 91.4 % (de 91.0 % a 92.0 %): todas las semillas en rango |
| C-14 en la rampa a las 13:12 | 1,000 | 81.7 %; por eso el guion dice «donde esté» |

**Cómo se lee.** El plan horario descuenta la disponibilidad y el uso esperados, así que un turno sin fallas corre
sobre el plan en sus horas llenas. En el turno de referencia, la mejor hora sale cerca de 9,000 t/h, y el ritmo
requerido de las 14:00, cerca de 7,100 t/h: K4 dice que el plan todavía se puede cerrar si se atiende la lista de
acción. La spec no fija la mejor hora.

## 16. Enmienda 2 (2026-12-08)

R2 se detuvo con el generador escrito hasta el guion: la spec no decía si un camión detenido mientras carga o
descarga sigue ocupando la pala o la chancadora. La simulación de la enmienda 1 lo dejaba ocupando el puesto. Con la
semilla del sector, C-14 se detiene a las 13:12 mientras P-03 lo carga: P-03 queda bloqueada hasta las 15:42 y
figura en «Espera de camión» con 10 camiones en cola, y su cola ya no sale de la limpieza del guion (D12).

**Qué cambió**

- Un camión detenido cede el puesto, sin excepciones (sección 7, D16).
- R2 usa los dos parámetros del margen de calibración (sección 8): media entre fallas de camión de 30 h (antes, 40 h)
  y viaje de inicio de 17 a 22 min (antes, 15 a 20). Con el puesto libre la mina produce más: con 40 h, el
  cumplimiento de C12 queda sobre 105 % en 17 % de las semillas, y C11 se acerca al tope de su rango.
- Las cifras de control y sus rangos (sección 9) no cambian. La evidencia de la sección 15 queda como la de la
  enmienda 1: ya no la reproduce el generador.

**Comprobación.** Con el generador de R2 y una sonda desechable que no se versionó, sobre los parámetros calibrados.

| Prueba | Semillas | Resultado |
|---|---|---|
| C11 | 30 | 42,450 t con la semilla del sector (5.2 % bajo C2); de 41,505 a 42,904 t, todas en rango |
| C12 en el período | 30 | Con la semilla del sector: cumplimiento 102.21 %, disponibilidad física 89.31 % y uso 91.63 %. Entre semillas, de 98.96 % a 103.11 %, de 87.57 % a 90.08 % y de 90.90 % a 92.13 %: todas en rango |
| A2 en P-03 a las 14:00 | 100 | 99 de 100. Con la semilla del sector, 7 camiones en cola y 21.4 min de espera mayor |
| Sin calibrar, puesto libre | 30 | C12 de 102.08 % a 106.03 %: 83 % en rango |
| Puesto ocupado, semilla del sector | 1 | C11 41,107 t y C12 97.85 %, con P-03 bloqueada por C-14 |

A1 (C-14), A3 (C-07) y A4 (P-04) salen del guion y no dependen de la calibración. C10 completa se comprueba en dbt,
en R2.

## 17. Enmienda 3 (2026-12-08)

R3 terminó con el prototipo firmado por Jurgen sobre el gold real. La firma cambia cómo se muestran cuatro KPIs y
la cabecera; ninguna definición de cálculo, cifra de control ni regla de acción cambia.

**Qué cambió**

- K9 muestra primero la espera más larga al corte, con su lugar, y debajo la media de la última hora (sección 5, D17).
- K4 se compara con la mejor hora cerrada hasta el corte (sección 10, D18).
- Disponibilidad y uso van en gris, con los otros turnos de la misma letra al mismo corte como referencia; la tabla
  de equipos suma el ciclo medio de cada camión (K10); los eventos no listan las colas (sección 10, D19).
- La barra del turno es una escala de toneladas, sin el eje de horas del canvas O2: el plan horario no es parejo.
- El ejemplo de titular usa las cifras del gold: 2,350 t bajo el plan a las 14:00 y 6,870 t/h.
- La cabecera lleva el monograma de Minera Cuprandes, el título del reporte («Carguío y acarreo») y una pestaña por
  página, con la navegación de Power BI apagada (secciones 3 y 10, D20). «¿Cómo leer?» suma tres lecturas que no son
  errores.
- El tooltip de detalle de equipo de la sección 13 no entra: la tabla de la página 2 ya da ese detalle.

**Comprobación.** `extraer_prototipo` cuadra 28 de 28 cifras de control contra el manifiesto, sin tolerancia, y las
capturas a 1920 x 1080 de los cortes de las 08:00, 14:00, 17:00 y 19:00 cubren los cuatro estados del titular. El
detalle de cada bloque, con su posición y su cifra a las 14:00, está en el [wireframe](diseno/wireframe.md).

## 18. Enmienda 4 (2026-12-09)

R5 construyó las 2 páginas y halló que dos puntos del wireframe firmado no se pueden construir como estaban escritos.
Ninguna definición de cálculo, cifra de control ni regla de acción cambia: las 80 medidas de R4 siguen igual y el cuadre
sigue en 12,804 de 12,804.

**Qué cambió**

- **Un solo selector «Turno ▸ hora» en un panel, en lugar de dos selectores en la cabecera.** Con dos segmentadores sobre
  la tabla `Corte` desconectada, Power BI no limpia una selección que el otro deja fuera: al pasar del turno A al B la
  hora diría 14:00 con las cifras de las 02:00. El hueco de la cabecera muestra el turno y la hora con medidas y abre un
  panel con un segmentador jerárquico en lista. Elegir solo el turno deja la hora en la séptima (14:00 en el A, 02:00 en
  el B), por la regla de R4. El slicer va sin `general.filter`: el estado inicial lo ponen las medidas.
- **Navegación sin pestañas nativas con la página 2 oculta en la vista de lectura** (`HiddenInViewMode`), y un botón
  transparente sobre cada pestaña del SVG. Es la elección que el wireframe dejaba a R5.
- **«Origen y cifras de control» muestra Python, SQL y DAX en vivo**, sin la columna «Este reporte» del prototipo: en el
  PBIP, el valor de este reporte es el DAX, evaluado sin la selección de `Corte`, así que no cambia al cambiar el corte.
- **Tecnología confirmada por bloque:** HTML Content en todos, salvo «Toneladas por hora» en Deneb escrito en Vega.

**Comprobación.** `cuadre_modelo` da 12,804 de 12,804 cifras con Desktop; la medida del origen da el mismo HTML sin
selección y con `29/09 B` a las 22:00, y sus 45 filas dicen «Cuadra». Las alternativas descartadas del selector están en
el [ADR 0015](../../docs/adr/0015-selector-en-panel-y-navegacion-propia.md).

## 19. Enmienda 5 (firmada, 2026-12-24)

Rediseño con la marca de Cuprandes y el estándar de la vitrina. **Firmada por Jurgen.** No cambia ninguna definición de cálculo,
cifra de control, regla de acción ni umbral.

**Qué cambia**

- **La página 1 explica la brecha.** Suma una cascada por pala, del plan al corte al real, que cierra exacta en los 324
  cortes del período. Antes, 279 de esos cortes no tenían avisos y la mitad inferior quedaba vacía, y en 299 de los 314 con
  una pala atrasada, la que más perdía no tenía aviso propio.
- **Cada aviso lleva las toneladas de su equipo.** Las de un camión y las de su pala son las mismas toneladas vistas dos
  veces: no se suman, y «¿Cómo leer?» lo dice.
- **K4 deja de ponerse en ámbar.** El ámbar y el rojo quedan solo para los avisos. La mejor hora sigue escrita al lado.
- **Horas y eventos comparten eje** ([ADR 0030](../../docs/adr/0030-horas-y-eventos-en-un-eje.md)). El texto dice que un
  evento coincide con horas bajo el plan, nunca que las causó.
- **Navegación en el riel** en lugar de pestañas, y dos filtros bajo la cabecera, Turno y Corte.
- **Nombre y vocabulario llanos.** «Carguío y acarreo» pasa a «Producción de mina, Cuprandes» y el estado «Acarreo» se
  muestra como «Viaje cargado». Son términos correctos en operaciones, pero no todo lector los conoce. El modelo, sus
  datos y sus reglas conservan los nombres.
- **Sale el overlay «Origen y cifras de control».** El cuadre sigue en las pruebas y en el README.

El detalle por bloque está en el [wireframe](diseno/wireframe.md), sección «Rediseño R8».

**Por resolver en la reconstrucción.** La enmienda 4 descartó dos segmentadores sobre `Corte` porque Power BI no limpia una
selección que el otro deja fuera. Los dos filtros de la cabecera se dibujan sobre el selector jerárquico único ya probado, y no
con dos segmentadores.
