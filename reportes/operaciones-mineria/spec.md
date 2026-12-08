# Spec V2: Operaciones de carguío y acarreo de Minera Cuprandes

Estado: **borrador para firma** (2026-12-08). Es el paso R1 de la receta de cada reporte de la vitrina; el siguiente
es R2 (datos). Los datos son sintéticos: salen de una simulación de flota con semilla fija y de los parámetros de la
sección 8, sin fuente externa. Las definiciones de disponibilidad y uso se citan de la guía pública de GMG (sección 5).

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
| Interacción | Mínima: turno y hora de corte en la cabecera, sin fila de filtros |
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
| K9 | Espera en cola | Minutos que un camión espera en la pala antes de cargar. Se reporta la media por ciclo de la última hora y la espera más larga al corte | Convención propia |
| K10 | Tiempo de ciclo | Cola en pala + carga + acarreo + cola en destino + descarga + retorno, en minutos, por camión y por ruta | Convención propia |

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
| `dim_equipo` | P-01 a P-04 (palas) y C-01 a C-24 (camiones), con tipo, capacidad nominal y material asignado a cada pala |
| `dim_categoria` | Jerarquía de GMG: Calendario, Programado, No Programado, Disponible, Fuera de Servicio, En Espera (Operativa y Externa), Operativo, Demora Operativa, Trabajo, Productivo y No Productivo, con nivel y orden |
| `dim_causa` | Causas de la tabla de abajo, cada una con su categoría |
| `dim_destino` | Chancadora primaria, Botadero Este y Botadero Oeste |
| `dim_regla` | Reglas de la lista de acción (sección 10), con umbral, prioridad, forma y texto |

**Causas y su categoría de GMG**

| Causa | Categoría | Por qué |
|---|---|---|
| Carga, acarreo, descarga y retorno | Productivo | Ciclo de carga y transporte (GMG, «Tiempo Productivo») |
| Cambio de frente y limpieza de frente | No Productivo | Ejemplos de GMG para Tiempo No Productivo |
| Cola en pala y cola en destino | Demora Operativa | Demora inherente a la operación |
| Voladura | Demora Operativa | Detiene la flota por una condición inmediata de la operación |
| Inspección de inicio de turno | Demora Operativa | Bajo control de la supervisión operativa |
| Detenido sin causa | Demora Operativa | Se mantiene así hasta que el operador registre la causa; dispara la regla A1 |
| Refrigerio y sin operador | Espera Operativa | Equipo disponible sin intención inmediata de operar, por decisión de la gerencia |
| Tormenta eléctrica | Espera Externa | Fuera del control de la gerencia operativa |
| Mantenimiento programado y falla | Fuera de Servicio | GMG no separa subcategorías; la causa las distingue |

**Reglas de modelado**

- **El plan vive por hora y por pala**, guardado como se aprobó: el plan horario no es parejo (arranque, refrigerio
  y cierre). Nunca se prorratea por minuto.
- **Los intervalos de cada equipo suman 720 minutos por turno** (cifra C3). Un estado que cruza el corte cuenta solo
  hasta el corte.
- **Las palas no paran por refrigerio**: tienen relevo. Los camiones paran 30 minutos entre las 12:00 y las 13:00
  (00:00 y 01:00 en el turno B), escalonados.
- **La chancadora es un destino, no un equipo**: su cola aparece como «cola en destino» de los camiones.

## 8. Parámetros de la simulación

No hay una fuente pública que calibre la mina: los parámetros son supuestos escritos y van a
`generadores/mineria/parametros.toml`. Ninguno viene de una mina real; son magnitudes del orden de un tajo grande de
cobre.

| Parámetro | Valor | Uso |
|---|---|---|
| Semilla | fija, una por sector | Dos corridas dan los mismos bytes |
| Flota | 4 palas, 24 camiones | P-01 y P-02 cargan mineral para la chancadora; P-03 y P-04, desmonte para los botaderos |
| Carga útil del camión | nominal 230 t; real con media de 228 t, acotada entre 205 y 245 t | Toneladas de cada ciclo |
| Carga en pala | 4 pases, de 3.0 a 4.0 min | Fase de carga |
| Acarreo cargado | de 16 a 20 min por la rampa 1 o la 2 | Fase de acarreo |
| Descarga | de 1.0 a 1.5 min | Fase de descarga |
| Retorno vacío | de 12 a 15 min | Fase de retorno |
| Asignación | cada camión vuelve a la pala con menos camiones esperando y en camino, dentro de su material | Forma las colas |
| Plan horario del turno | 5,200; 6,800 × 4; 5,600; 6,800 × 5; 4,800 t | Igual en cada turno; un cuarto por pala |
| Inspección de inicio | 15 min por equipo al empezar el turno | Demora operativa |
| Refrigerio | 30 min por camión operativo | Espera operativa |
| Voladura | 40 min en los turnos A de días alternos | Demora operativa de toda la flota operativa |
| Fallas | tiempo entre fallas y de reparación por tipo de equipo, con semilla | Fuera de servicio en los turnos sin guion |
| Tormenta eléctrica | en 2 o 3 turnos del período, de 20 a 60 min | Espera externa |

El plan horario se escribe por hora del turno: 07:00 5,200; de 08:00 a 11:00 6,800; 12:00 5,600; de 13:00 a 17:00
6,800; 18:00 4,800. El arranque y el cierre van bajos por la inspección y el cambio de turno; el mediodía, por el
refrigerio. La voladura no se descuenta del plan: el desvío la muestra.

**Turno de referencia guionado (30/09/2026, turno A).** Encima de la simulación se fijan estos eventos, que cuentan la
historia del canvas firmado:

| Hora | Evento | Efecto |
|---|---|---|
| 07:00 | Inicio con 23 camiones y 4 palas; C-19 en mantenimiento programado todo el turno | 720 min fuera de servicio |
| 09:40 a 10:20 | Voladura en el banco 3 | 40 min de demora operativa de 27 equipos |
| desde 10:30 | C-07 hace el acarreo cargado de la rampa 1 un 30 % más lento | Su ciclo pasa la regla A3 |
| 12:00 a 13:00 | Refrigerio escalonado de los camiones | 30 min de espera operativa por camión |
| 13:12 | C-14 se detiene en la rampa 2 sin registrar causa | 48 min de demora sin causa al corte de las 14:00 |
| 13:30 | P-04 empieza un cambio de frente, con fin previsto a las 14:30 | Sus camiones pasan a P-03 y forman cola |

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
| C7 | Eventos del turno de referencia | exacta | voladura 1,080 min; C-14 48 min al corte; P-04 30 min al corte; C-19 720 min; refrigerio 690 min | Guion de la sección 8 (27 equipos × 40 min; 23 camiones × 30 min) |
| C8 | Disponibilidad física de los camiones al corte del turno de referencia | exacta | 95.83 % | (10,080 − 420) / 10,080: 24 camiones × 420 min, menos C-19 |
| C9 | Uso de la disponibilidad de los camiones al corte del turno de referencia | exacta | 92.86 % | (9,660 − 690) / 9,660 |
| C10 | Lista de acción del turno de referencia a las 14:00 | exacta | 4 filas: C-14 (A1), P-03 (A2), C-07 (A3) y P-04 (A4) | Guion y reglas de la sección 10 |
| C11 | Toneladas reales al corte del turno de referencia | rango | de 40,320 a 42,112 t | De 10 % a 6 % bajo C2 |
| C12 | Turnos sin guion | rango | cumplimiento del plan entre 90 % y 105 %; disponibilidad física de los camiones entre 85 % y 97 %; uso de la disponibilidad entre 80 % y 95 % | Prueba de que la simulación se ve como una mina en marcha |
| C13 | Ritmo requerido | igualdad | | (C1 − real al corte) / horas restantes, igual en SQL y en DAX para cada hora de corte |

## 10. Páginas

Plantilla de chrome `operativo`, modo oscuro, lienzo de 1920 × 1080 en la grilla de 12 px. Turno y hora de corte en la
cabecera, sin fila de filtros. Cifras con el estándar del autor: coma de miles y punto decimal (`41,320 t`). Pie de
cada página: «Fuente: simulación de flota de Minera Cuprandes con semilla fija. Datos sintéticos.» y el turno con su
hora de corte.

**Página 1. Turno en curso (dirección O2, muro de sala).** Pensada para leerse a 4 m.

- Título de hallazgo dinámico, por ejemplo: «3,480 t bajo el plan a las 14:00; hace falta ir a 7,096 t/h para
  cerrar en plan».
- Tres cifras grandes: toneladas al corte con su desvío (K1 a K3), ritmo requerido contra la mejor hora del turno
  (K4) y camiones produciendo (K5), con el desglose de detenidos, en cola y en taller.
- Barra del turno de 07:00 a 19:00: real acumulado, marca del plan al corte y plan del turno.
- «Qué hacer ahora»: la lista de acción ordenada por prioridad, con equipo, qué pasa y qué hacer.

**Página 2. Equipos por desvío (dirección O3, lista de acción primero).**

- Cuatro cifras: toneladas al corte, disponibilidad física, uso de la disponibilidad y espera en cola.
- Tabla de equipos ordenada por desvío contra su plan al corte, con estado en el minuto del corte, toneladas, barra
  de desvío y una línea de las toneladas por hora. Rojo y ámbar solo en las filas con acción; el resto, en gris.
- Toneladas por hora contra el plan horario.
- Eventos del turno: inicio, voladura, detenciones, cambios de frente y colas, con su hora.

**Lista de acción.** Las reglas viven como datos en `dim_regla` y se evalúan en dbt para cada turno y cada hora de
corte:

| Regla | Condición en el minuto del corte | Prioridad y forma | Acción sugerida |
|---|---|---|---|
| A1 | Equipo en «Detenido sin causa» desde hace 15 min o más | 1, cuadrado | Llamar al operador y registrar la causa |
| A2 | Pala con 3 o más camiones esperando y una espera de 10 min o más | 2, círculo | Mover camiones a la pala de su material con menos cola |
| A3 | Camión cuyo ciclo de la última hora pasa en 25 % o más la mediana de su ruta | 2, círculo | Revisar en la próxima descarga |
| A4 | Evento programado (cambio de frente o mantenimiento) que debe terminar en 60 min o menos | 3, triángulo | Confirmar el fin a tiempo |

Los umbrales son parámetros de la vitrina, no de una operación real.

**Overlays.** «¿Cómo leer?» (qué es el corte, cómo se cuenta una tonelada, formas y colores de la prioridad, y el
modelo de tiempos de GMG) y «Origen y cifras de control» (semilla, guion del turno de referencia, C1 a C13 con su
estado y la cita de GMG).

## 11. Supuestos del generador

- Simulación de eventos discretos por ciclo: cola en pala, carga, acarreo, cola en destino, descarga y retorno. Los
  tiempos de cada fase salen de distribuciones acotadas con la semilla (sección 8).
- La asignación dinámica forma las colas; nada fija una cola a mano salvo el guion del turno de referencia.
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

## 13. Enmiendas a la arquitectura aprobada

La arquitectura del pitch (2026-12-07) se cambia en tres puntos:

1. Páginas: «Turno en curso» y «Equipos por desvío», como las direcciones O2 y O3 firmadas en el canvas de V0, en
   lugar de «Turno en curso» y «Detalle de equipo». El detalle de equipo puede volver como tooltip en R3.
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
