# Producción de mina: especificación

Qué responde el reporte de Minera Cuprandes, con qué definiciones y cómo se comprueba. Los datos son sintéticos: salen de
una simulación de flota con semilla fija. Las columnas del gold están en el
[diccionario](../../docs/diccionario/mineria.md), y el detalle visual, en el [wireframe](diseno/wireframe.md).

## 1. Problema y alcance

El supervisor de turno de un tajo abierto decide cada hora a dónde mandar los camiones, a quién llamar y qué frente
priorizar. El sistema de despacho le da una lista de estados, que no dice si el turno va al ritmo del plan ni qué atender
primero.

El reporte cubre el carguío y acarreo de un tajo (4 palas, 24 camiones, una chancadora primaria y 2 botaderos) en 27 turnos de
12 horas, del 17/09/2026 a las 07:00 al 30/09/2026 a las 19:00.

Quedan fuera:

- La planta concentradora, la perforación y las leyes del mineral. La voladura entra solo como evento que detiene la flota.
- Los costos, el combustible y los neumáticos.
- El tiempo real: el reporte es la foto de un turno a una hora de corte.
- La seguridad por mina o por supervisor, que Publish to Web no admite.
- El factor de acoplamiento entre camiones y palas (sección 13).

## 2. Empresa

Minera Cuprandes S.A. es ficticia: opera un tajo abierto de cobre en los Andes, el Tajo Norte, sin ubicación real. Sus equipos,
umbrales y causas de demora son supuestos propios. Las definiciones de tiempo citan una guía pública de la industria.

## 3. Audiencia y uso

| Aspecto | Definición |
|---|---|
| Audiencia | Supervisor de turno de carguío y acarreo, en la sala de control |
| Nivel | Operativo: cifras legibles a 4 m y estados con forma además de color |
| Ritmo | Cada hora, durante el turno |
| Interacción | Turno y hora de corte, en un solo selector |
| Lectura inmediata | «¿Vamos al ritmo del plan del turno?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPI | Página |
|---|---|---|---|---|
| P1 | ¿Vamos al ritmo del plan del turno? | Pedir apoyo o reasignar frentes antes de que la brecha crezca | K1, K2, K3 | Turno en curso |
| P2 | ¿Qué equipo está detenido o lento, y por qué? | Llamar al operador, registrar la causa o mandar el equipo a mantenimiento | K5, K10, lista de acción | Las dos |
| P3 | ¿Dónde hay cola? | Mover camiones de la pala con cola a la que no la tiene | K9, lista de acción | Las dos |
| P4 | ¿A qué ritmo hay que ir para cerrar el turno en plan? | Priorizar frentes o avisar temprano que el plan no se cumple | K4 | Turno en curso |
| P5 | ¿Qué disponibilidad, uso y eficiencia deja el turno? | Qué entregar al turno siguiente y qué escalar a mantenimiento | K6, K7, K8 | Equipos |

## 5. KPIs

Las definiciones de tiempo son las de la guía de GMG (sección 13). Las demás son convención propia de este reporte.

| # | KPI | Definición | Fuente |
|---|---|---|---|
| K1 | Toneladas reales al corte | Toneladas de los ciclos que terminan su descarga antes de la hora de corte. El ciclo cuenta en la hora de su descarga | Propia |
| K2 | Plan al corte | Suma del plan horario de las horas cerradas antes del corte | Propia |
| K3 | Desvío vs el plan al corte | K1 − K2, en toneladas y en % de K2 | Propia |
| K4 | Ritmo requerido | (plan del turno − K1) / horas que faltan para el fin del turno, en t/h. Se compara con la mejor hora cerrada hasta el corte | Propia |
| K5 | Camiones produciendo | Camiones en Tiempo Productivo en el minuto del corte, sobre los 24 de la flota | GMG, «Tiempo Productivo» |
| K6 | Disponibilidad física | Tiempo Disponible / Tiempo Programado | GMG, tabla 3 |
| K7 | Uso de la disponibilidad | Tiempo Operativo / Tiempo Disponible | GMG, tabla 3 |
| K8 | Eficiencia operativa | Tiempo de Trabajo / Tiempo Operativo. Muestra el peso de las demoras | GMG, tabla 3 |
| K9 | Espera en cola | Espera más larga en una pala al corte, con su lugar. Debajo, la media por ciclo de los camiones que empezaron a cargar en la hora anterior | Propia |
| K10 | Tiempo de ciclo | Cola en pala + carga + acarreo + cola en destino + descarga + retorno, en minutos, por camión y por ruta, sin contar las pausas | Propia |

**Modelo de tiempos (GMG, tabla 1).**

- Tiempo Calendario = Tiempo Programado + Tiempo No Programado. En los 27 turnos no hay Tiempo No Programado.
- Tiempo Programado = Tiempo Disponible + Tiempo Fuera de Servicio.
- Tiempo Disponible = Tiempo Operativo + En Espera (Espera Operativa + Espera Externa).
- Tiempo Operativo = Tiempo de Trabajo + Demora Operativa.
- Tiempo de Trabajo = Tiempo Productivo + Tiempo No Productivo.

Lo que va en plan se muestra en gris. El ámbar y el rojo se usan solo en los avisos, siempre con una forma: cuadrado para
prioridad 1, círculo para prioridad 2 y triángulo para prioridad 3.

## 6. Escenarios y tiempo

| Escenario | Qué es | Origen |
|---|---|---|
| Real | Lo que pasó hasta la hora de corte | `hecho_ciclo`, `hecho_estado`, `hecho_tiempo_hora` |
| Plan | Plan horario del turno, por pala, aprobado antes de empezar | `hecho_plan_hora` |

- **Turno.** El A va de 07:00 a 19:00 y el B, de 19:00 a 07:00. Un turno B pertenece a la fecha en que empieza.
- **Hora de corte.** Una por hora del turno. Lo que pasa después del corte queda fuera de cada cifra, y así se puede repasar un
  turno hora por hora ([ADR 0013](../../docs/adr/0013-turno-y-corte-desconectados.md)).
- **Estado inicial.** Turno A del 30/09/2026 con corte a las 14:00.

## 7. Hechos y grano

Las toneladas son métricas secas, sin decimales. Los minutos llevan un decimal.

| Hecho | Grano | Filas |
|---|---|---|
| `hecho_ciclo` | Un ciclo de camión que terminó su carga | 9,641 |
| `hecho_estado` | Un intervalo continuo de un equipo en un estado | 58,429 |
| `hecho_tiempo_hora` | Turno, hora, equipo, categoría y causa, con sus minutos | 36,506 |
| `hecho_plan_hora` | Turno, hora y pala | 1,296 |
| `hecho_estado_corte` | Turno, hora de corte y equipo, con su estado en ese minuto | 9,072 |
| `hecho_accion` | Turno, hora de corte, equipo y regla que se cumple | 52 |

Las dimensiones son turno, hora, equipo, categoría de tiempo, causa, destino y regla.

**Causas y su categoría de GMG**

| Causa | Categoría | Motivo |
|---|---|---|
| Carga, acarreo, descarga y retorno | Productivo | Ciclo de carga y transporte |
| Cambio de frente y limpieza de frente | No Productivo | Son ejemplos de la guía |
| Cola en pala y cola en destino | Demora Operativa | Demora inherente a la operación |
| Espera de camión (pala sin camión que cargar) | Demora Operativa | Es la cola vista desde la pala |
| Voladura | Demora Operativa | Detiene la flota por una condición inmediata de la operación |
| Inspección de inicio de turno | Demora Operativa | Está bajo control de la supervisión |
| Detenido sin causa | Demora Operativa | Se mantiene así hasta que el operador registre la causa |
| Refrigerio y sin operador | Espera Operativa | Equipo disponible que no opera por decisión de la gerencia |
| Tormenta eléctrica | Espera Externa | Fuera del control de la operación |
| Mantenimiento programado y falla | Fuera de Servicio | La guía no los separa; la causa los distingue |

**Reglas de modelado**

- **Plan por hora y por pala.** El plan horario no es parejo, por el arranque, el refrigerio y el cierre. Nunca se prorratea por
  minuto.
- **Plan al corte de un camión.** K2 entre los camiones programados del turno, redondeado a la tonelada. No se suma entre
  camiones. En el turno inicial, a las 14:00: 44,800 / 23 = 1,948 t.
- **Tiempo completo.** Los intervalos de un equipo no se cruzan y suman 720 minutos por turno. Un estado que cruza el corte cuenta
  solo hasta el corte.
- **Precedencia.** Si dos estados caen en el mismo minuto, manda el primero de esta lista: fuera de servicio, sin operador,
  tormenta, voladura y detención sin causa, refrigerio, inspección y, al final, la fase del ciclo.
- **Pausas.** Una voladura, un refrigerio, una tormenta, una detención o una falla es su propio intervalo. Al terminar, el equipo
  retoma la fase donde la dejó, y la fase suma solo sus minutos.
- **Refrigerio.** Las palas tienen relevo y no paran. Los camiones impares paran de 12:00 a 12:30 y los pares, de 12:30 a 13:00
  (00:00 y 00:30 en el turno B).
- **Camión detenido.** Cede el puesto de carga o de descarga, queda primero en la cola y al volver termina la fase que dejó.
- **Chancadora.** Es un destino, no un equipo: su cola aparece como cola en destino de los camiones.
- **Turnos independientes.** Cada turno arranca con la flota vacía en el estacionamiento. Un ciclo cortado por el fin del turno
  cuenta toneladas solo si descargó antes.

## 8. Simulación

No hay una fuente pública que calibre la mina. Los parámetros son supuestos del orden de un tajo grande de cobre y están, uno por
uno, en [parametros.toml](../../generadores/mineria/parametros.toml). El funcionamiento de la simulación se explica en el
[ADR 0012](../../docs/adr/0012-mina-por-ciclos-y-corte-en-dbt.md). Los principales:

| Parámetro | Valor |
|---|---|
| Mineral | P-01 y P-02, con C-01 a C-12, a la chancadora por la rampa 1 |
| Desmonte | P-03 al Botadero Este y P-04 al Botadero Oeste, con C-13 a C-24, por la rampa 2 |
| Carga útil | Media de 228 t, entre 205 y 245 t |
| Ciclo | Carga de 3 a 4 min, acarreo de 16 a 20, descarga de 1.0 a 1.5 y retorno de 12 a 15 |
| Acarreo estándar | 18.0 min por rampa, la base de la regla A3 |
| Chancadora | Una descarga a la vez, sin tope de procesamiento |
| Plan horario | 07:00, 5,200 t; de 08:00 a 11:00, 6,800; 12:00, 5,600; de 13:00 a 17:00, 6,800; 18:00, 4,800. Un cuarto por pala |

Cada camión vuelve a la pala de su material con menos camiones esperando y en camino. De ahí salen las colas: ninguna se escribe a
mano. En los demás turnos, las fallas, voladuras y tormentas se sortean con la semilla.

**Turno inicial (30/09/2026, turno A).** Ningún evento se sortea: sigue este guion, y por eso C7 a C10 son exactas.

| Hora | Evento | Efecto |
|---|---|---|
| 07:00 | Empieza con 23 camiones y 4 palas; C-19 está en mantenimiento todo el turno | 720 min fuera de servicio |
| 09:40 a 10:20 | Voladura en el banco 3 | 40 min de demora operativa de 27 equipos |
| desde 10:30 | C-07 hace el acarreo cargado en 23.4 min, 30 % sobre el estándar | Cumple la regla A3 |
| 12:00 a 13:00 | Refrigerio escalonado de los camiones | 30 min de espera operativa por camión |
| 13:12 | C-14 se detiene sin registrar la causa | 48 min de demora sin causa al corte de las 14:00 |
| 13:30 | P-04 empieza un cambio de frente, con fin previsto a las 14:30 | Sus camiones pasan a P-03 |
| 13:35 a 13:55 | P-03 limpia el frente | Se forma la cola de la regla A2 |
| 14:12 | El operador de C-14 registra una falla | Fuera de servicio hasta las 15:42; luego vuelve al ciclo |
| 14:30 | P-04 termina el cambio de frente | Vuelve a recibir camiones |

El intervalo sin causa de C-14 no se reclasifica al registrarse la falla: cada corte ve lo que se sabía a esa hora.

## 9. Cifras de control

El generador en Python, la transformación en SQL y el modelo en DAX las calculan por separado y tienen que coincidir sin
tolerancia. Las que salen de la simulación deben caer, además, en un rango fijado antes de construir.

| # | Cifra | Valor o rango | Derivación |
|---|---|---|---|
| C1 | Plan del turno | 76,800 t; 19,200 t por pala | Suma del plan horario |
| C2 | Plan al corte de las 14:00 del turno inicial | 44,800 t; 11,200 t por pala | Horas de 07:00 a 13:00 |
| C3 | Tiempo calendario | 720 min por equipo y turno; 544,320 min (9,072 h) en el período | 28 equipos × 27 turnos × 720 min |
| C4 | Plan del período | 2,073,600 t | 27 turnos × C1 |
| C5 | Toneladas por ciclo | Igualdad | La suma de `hecho_ciclo` es igual al total del turno, por pala y por destino |
| C6 | Horas por estado | Igualdad | Los minutos de cada equipo y turno suman 720 en `hecho_estado` y en `hecho_tiempo_hora` |
| C7 | Eventos del turno inicial | Voladura 1,080 min; C-14 48 min al corte; P-04 30 min al corte; P-03 20 min de limpieza; C-19 720 min; refrigerio 690 min | Guion de la sección 8 |
| C8 | Disponibilidad física de los camiones al corte del turno inicial | 95.83 % | (10,080 − 420) / 10,080 |
| C9 | Uso de la disponibilidad de los camiones al corte del turno inicial | 92.86 % | (9,660 − 690) / 9,660 |
| C10 | Lista de acción del turno inicial a las 14:00 | 4 filas: C-14 (A1), P-03 (A2), C-07 (A3) y P-04 (A4) | Guion y reglas de la sección 10 |
| C11 | Toneladas reales al corte del turno inicial | De 39,424 a 43,008 t | De 12 % a 4 % bajo C2 |
| C12 | Los otros 26 turnos, como cociente de sumas | Cumplimiento del plan de 90 % a 105 %; disponibilidad física de 85 % a 97 %; uso de 80 % a 95 % | Comprueba que la simulación se comporta como una mina en marcha |
| C13 | Ritmo requerido | Igualdad | (C1 − real al corte) / horas restantes, en cada hora de corte |

El resultado del modelo está en [cuadre-modelo.json](qa/cuadre-modelo.json).

## 10. Páginas

**Turno en curso.** Responde si el turno va en plan, y se lee a 4 m.

- Titular con lo que falta y la pala que más pierde: «Faltan 2,350 t para ir en plan, y 1,435 son de P-03».
- Toneladas al corte, desvío y ritmo requerido (K1 a K4).
- Cascada del plan al real, por pala.
- Avisos por prioridad, con el equipo, qué hacer, el motivo y sus toneladas. Las de un camión y las de su pala son las mismas
  toneladas vistas dos veces: no se suman.
- Camiones produciendo (K5) y en qué están los demás.

**Desvío por equipo.** Dice qué equipo atender primero.

- Toneladas al corte, disponibilidad, uso y espera en cola. La disponibilidad y el uso se comparan con los otros turnos de la misma
  letra al mismo corte.
- Los 28 equipos, ordenados por su desvío vs el plan al corte, con su estado, su ciclo medio y sus toneladas por hora.
- Toneladas por hora y eventos del turno sobre un mismo eje. El texto dice que un evento coincide con horas bajo el plan, no que
  las causó ([ADR 0030](../../docs/adr/0030-horas-y-eventos-en-un-eje.md)).

**Lista de acción.** Las reglas son datos (`dim_regla`) y se evalúan en SQL para cada turno y hora de corte. Los umbrales son
supuestos de este reporte.

| Regla | Condición en el minuto del corte | Prioridad y forma | Acción sugerida |
|---|---|---|---|
| A1 | Equipo en «Detenido sin causa» desde hace 15 min o más | 1, cuadrado | Llamar al operador y registrar la causa |
| A2 | Pala con 3 o más camiones en cola, y el que más espera lleva 10 min o más | 2, círculo | Mover camiones a la pala con menos cola |
| A3 | Camión cuyo acarreo cargado medio, en los acarreos que terminan en la última hora antes del corte, pasa en 25 % o más el estándar de su rampa | 2, círculo | Revisar en la próxima descarga |
| A4 | Cambio de frente o mantenimiento que debe terminar en 60 min o menos | 3, triángulo | Confirmar el fin a tiempo |

## 11. Origen por lecturas

La simulación de la sección 8 también se escribe como la enviaría la mina: una lectura por equipo cada 5 segundos y los mensajes
de parada de despacho. Su carga en Databricks está en [databricks/](databricks/)
([ADR 0036](../../docs/adr/0036-mina-por-lecturas-en-databricks.md)). El gold que lee el reporte sale de ahí y se versiona en
[gold/](gold/).

**Archivos.** Texto JSON, un registro por línea, comprimido en gzip. La carpeta lleva la fecha y la letra del turno
(`2026-09-30_A`). Las fechas van sin zona horaria.

| Archivo | Contenido | Cantidad |
|---|---|---|
| `lecturas/<turno>/hora_NN.json.gz` | Lecturas de una hora del turno | 324 |
| `lecturas/<turno>/reenvio.json.gz` | Lecturas que llegan después: las de una hora sin cobertura y las que reemplazan a una dañada | 27 |
| `paradas/<turno>/hora_NN.json.gz` | Mensajes de despacho de esa hora; no se escribe si no hubo | unos 290, según el sorteo |
| `paradas/<turno>/reenvio.json.gz` | Mensajes que llegan después: correcciones de causa y aperturas atrasadas | hasta 27 |
| `control/<turno>/hora_NN.json.gz` | Lecturas que tomó cada equipo en esa hora, lleguen cuando lleguen | 324 |
| `catalogos/*.parquet` | Turno, hora, equipo, categoría, causa, destino, regla, plan por hora y ruta (el destino de cada pala) | 9 |

Son unos 42 MB. No se versionan: se regeneran con la semilla, y el manifiesto guarda sus huellas.

**Lectura.** 8,640 por equipo y turno.

| Campo | Tipo | Qué es |
|---|---|---|
| `CodigoEquipo` | texto | Como `C-14` |
| `Mensaje` | entero | Correlativo del equipo en el turno, en orden de envío |
| `FechaHora` | fecha y hora | Reloj del equipo |
| `Zona` | texto | Frente, rampa, destino o estacionamiento |
| `EnPosicion` | sí o no | En el punto de carga o de descarga. En una pala: hay un camión en su punto de carga |
| `CargaUtilT` | entero | Toneladas en la tolva; vacío en las palas. Sube por pase durante la carga y llega a su valor final al terminarla |

Un camión que cierra el turno sin descargar no tiene toneladas en la simulación: sus lecturas llevan la media, 228 t, y su ciclo
cuenta 0.

**Mensaje de parada.** Cada parada envía una apertura y un cierre, y a veces una corrección. Cada mensaje trae la parada completa.

| Campo | Tipo | Qué es |
|---|---|---|
| `IdParada` | entero | La parada |
| `Secuencia` | entero | 1 apertura, 2 cierre, 3 corrección |
| `CodigoEquipo` | texto | El equipo |
| `IdCausa` | entero | Una causa del catálogo que no sea fase del ciclo, cola ni espera de camión |
| `FechaHoraInicio`, `FechaHoraFin`, `FechaHoraFinPrevisto` | fecha y hora | El fin va vacío en la apertura; el previsto, si se conoce |

**Del registro al estado**

1. Si una parada vigente cubre la lectura, el estado es su causa.
2. Si no, en una pala: carga si `EnPosicion`, y espera de camión si no.
3. En un camión: en un frente, carga si `EnPosicion` y cola en pala si no. En una rampa o en el estacionamiento, acarreo con la
   tolva llena y retorno si no. En un destino, descarga si `EnPosicion` y cola en destino si no.
4. La tolva está llena con 205 t o más, el mínimo de la carga útil.
5. Un estado empieza en su primera lectura, redondeada hacia abajo a 6 segundos, porque la mina se mueve en décimas de minuto.
   Termina donde empieza el siguiente o, si es el último, al final de la última hora recibida del turno.
6. Un ciclo es un periodo con la tolva llena, más la cola y la carga que lo preceden y el retorno que lo sigue. Su pala sale del
   frente donde cargó; su destino, de la ruta de esa pala.

**Errores sembrados.** La carga tiene que encontrar exactamente estas cuentas.

| # | Error | Cómo se siembra | Cómo se detecta | Cuenta | Qué hace la carga |
|---|---|---|---|---|---|
| 1 | Lectura repetida | 50 bloques de 3 minutos que el equipo vuelve a enviar en el mismo archivo | Mismo equipo y misma `FechaHora` | 1,800 lecturas | Queda la de mayor `Mensaje` |
| 2 | Archivo tardío | 12 horas de un equipo sin cobertura, que llegan en el reenvío | El archivo de la hora no trae filas de ese equipo | 8,640 lecturas | Se recalcula el turno |
| 3 | Lecturas en desorden | 4 de esas 12 horas llegan de la más nueva a la más antigua | En el reenvío, `FechaHora` menor que la del mensaje anterior del equipo | 2,876 lecturas | Se ordena por `FechaHora` |
| 4 | Equipo desconocido | Dos medias horas de `C-31`, un camión fuera del catálogo | No está en el catálogo | 720 lecturas | Cuarentena |
| 5 | Reloj corrido | 5 bloques de 10 minutos con el reloj un día adelantado | `FechaHora` fuera del turno de su carpeta | 600 lecturas | Cuarentena; la correcta llega en el reenvío |
| 6 | Carga útil imposible | 8 bloques de 5 minutos, 4 con -40 t y 4 con 999 t | Menor que 0 o mayor que 400 t | 480 lecturas | Cuarentena; la correcta llega en el reenvío |
| 7 | Registro ilegible | 250 líneas cortadas a la mitad | No se puede leer como JSON | 250 líneas | Cuarentena con el texto recibido; la correcta llega en el reenvío |
| 8 | Parada corregida o cerrada antes de abrir | 24 paradas de falla o sin operador con la causa cambiada entre sí, y 12 aperturas que llegan después de su cierre | Dos causas en una parada; apertura en el reenvío | 24 y 12 paradas | Vale la de mayor `Secuencia` |

- Hay un error por equipo y hora, y ningún otro en el turno de un equipo que tuvo una hora tardía. Así cada cuenta es exacta.
- La cuarentena revisa en este orden: ilegible, equipo, reloj y carga útil. Una fila sale por la primera regla que incumple.
- La corrección de causa arregla un error de digitación y vale desde el inicio de la parada. No toca la detención sin causa de C-14
  (sección 8), que son dos paradas seguidas.
- El turno 30/09 A tiene al menos un caso de cada error, y el 29/09 B, una hora tardía. Los reenvíos de esos dos turnos llegan
  después de las 19:00 del 30/09; los demás, antes de las 07:00 de ese día.

**Conciliación.** Todas exactas.

| Control | Valor en el período |
|---|---|
| Recibidas = aceptadas + repetidas + cuarentena | 6,535,690 = 6,531,840 + 1,800 + 2,050 |
| Aceptadas = lecturas del control | 6,531,840 |
| Reenviadas = tardías + las que reemplazan a una dañada | 9,970 = 8,640 + 1,330 |
| Mensajes de parada = aperturas + cierres + correcciones | 3,960 = 1,968 + 1,968 + 24 |
| Toda parada tiene sus secuencias completas, de 1 a la última | 1,968 paradas |

Un turno al que le falta una lectura del control o un mensaje de parada está **incompleto**. No es una falla de la carga, pero
mientras haya uno no se exporta y sigue vigente el gold anterior.

**Carga en Databricks.** Un pipeline de Lakeflow y un job de tres tareas, en ese orden:

| Paso | Qué hace |
|---|---|
| Bronze | Auto Loader lee solo los archivos nuevos y guarda cada línea como texto |
| Silver | Cuatro reglas de calidad con su cuenta y una cuarentena; AUTO CDC deja una lectura por equipo y hora y la última versión de cada parada; de ahí salen `estado` y `ciclo` |
| Gold | Las 13 consultas de [databricks/gold/](databricks/gold/), con las descripciones y claves del [diccionario](../../docs/diccionario/mineria.md) |
| Conciliación | Escribe la tabla `conciliacion`; si un control no cuadra o hay un turno incompleto, el job falla y no exporta |
| Exportación | Los 13 Parquet, con sus filas en un orden fijo, al volumen `salida` |

Las funciones de PySpark, las consultas, la conciliación y la exportación se prueban con Spark local; Auto Loader, AUTO CDC y las
reglas de calidad solo corren en Databricks.

**Despliegue.** Los catálogos `mina_dev` y `mina_prod` se crean una vez con `CREATE CATALOG`. Después, desde
[databricks/](databricks/): `databricks bundle deploy -t dev --profile <perfil>` y `databricks bundle run carga -t dev --profile <perfil>`.
El destino `prod` solo se despliega desde `main`. La dirección del workspace no está en el repo: sale del perfil del CLI.

## 12. Decisiones

Las de arquitectura están en los [ADR](../../docs/adr/README.md). Aquí van las propias del reporte.

| # | Decisión | Alternativa descartada | Motivo |
|---|---|---|---|
| D4 | Un turno inicial con guion, sobre la simulación | Todo al azar | El reporte abre con una situación conocida y verificable |
| D5 | Plan guardado por hora y pala | Plan del turno prorrateado en DAX | El plan horario no es parejo, y guardado se puede cuadrar |
| D6 | Lista de acción y estado al corte calculados en SQL | Reglas en DAX | Se prueban y se cuadran; DAX solo filtra |
| D7 | Disponibilidad y uso según GMG | La fórmula de un fabricante | Es una guía pública, con versión oficial en español |
| D8 | Tonelada contada en la hora de su descarga | Contada al cargar | Es cuando el material llega a su destino |
| D9 | Rangos para lo que sale de la simulación | Fijar el total primero | Forzar el total le quitaría sentido a la simulación |
| D11 | A3 compara el acarreo cargado con el estándar de la rampa | El ciclo entero, o la mediana del turno | El acarreo es la mitad del ciclo: 30 % más lento en el acarreo mueve el ciclo solo de 12 % a 15 % |
| D13 | Chancadora sin tope de procesamiento | Un tope en t/h | Con tope, un camión puede no cerrar un acarreo en la última hora, y la regla A3 deja de ser exacta |
| D15 | C12 en el período | Por turno | Por turno, el cumplimiento va de 72 % a 114 % (percentiles 1 y 99) |
| D17 | K9 muestra primero la espera más larga | La media de la última hora | A las 14:00 la media es 1.7 min y la mayor, 21.4 min en P-03: la media ocultaba la cola que pide acción |
| D18 | K4 se compara con la mejor hora hasta el corte | La mejor hora del turno completo | Al corte no se conoce una hora que todavía no pasó |
| D19 | Los eventos no listan las colas | Un evento por cola | Ya las muestran la regla A2, la espera y la tabla de equipos |

## 13. Fuentes

Consultadas el 2026-12-08.

- Global Mining Guidelines Group (GMG), [«A Standardized Time Classification Framework for Mobile Equipment in Surface
  Mining»](https://gmggroup.org/a-standardized-time-classification-framework-for-mobile-equipment-in-surface-mining-operational-definitions-time-usage-model-and-key-performance-indicators/),
  2020. Se usa la [versión oficial en español](https://gmggroup.org/wp-content/uploads/2024/08/MARCO-NORMALIZADO-DE-CLASIFICACION.pdf):
  tabla 1, categorías de tiempo, y tabla 3, indicadores. La guía presenta sus definiciones como recomendaciones, no como
  estándar de la industria.
- Burt y Caccetta, [«Match factor for heterogeneous truck and loader fleets»](https://doi.org/10.1080/17480930701388606),
  International Journal of Mining, Reclamation and Environment 21(4), 2007. Solo está abierto el resumen, y por eso el factor de
  acoplamiento queda fuera.
