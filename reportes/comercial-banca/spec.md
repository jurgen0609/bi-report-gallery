# Spec V3: Seguimiento comercial de Plenabank

Estado: **firmada por Jurgen** (2026-12-11); enmienda de R2 (D18 a D20, arranque del embudo) aprobada el
2026-12-11; enmienda de R3 (D21 a D24: ranking de agencias, alcance, ventana de ejecutivos y madurez) firmada con el
prototipo el 2026-12-11; enmienda de R5 (D25 y D26: la agencia y la zona se eligen en sus chips, sin
drill-through) aprobada por Jurgen el 2026-12-11. Es el paso R1 de la receta de cada reporte de la vitrina;
el siguiente es R2 (datos). Comercial reusa el gold de banca de V1 sin cambiar un byte y suma el embudo de
solicitudes. Las cifras medidas salen del gold de `main` (`b4bd4d7`, con las 12 huellas de `a675fea`) y se
recalcularon por script el 2026-12-11. Montos en millones de soles.

## 1. Problema y alcance

La gerencia comercial de un banco se reúne cada lunes a revisar la semana que cerró: si se llegó a la meta de
desembolsos, quién se quedó atrás y por qué. La meta vive al mes, la reunión es por semana y las semanas no
respetan el borde del mes. El dato existe en los desembolsos, las solicitudes y el plan, pero cada jefe arma su
propio corte en una hoja de cálculo.

**Dentro del alcance**

- El mismo banco sintético de V1: generador nuevo de solicitudes, staging y marts en dbt, gold en Parquet con sus
  cifras de control, modelo de Power BI propio (ADR 0017) y un reporte de 2 páginas con nivel táctico.
- Desembolsos contra la meta semanal y mensual de 2026, embudo de solicitudes, ejecutivos contra sus pares, tiempo
  de respuesta y colocaciones contra la meta de saldo por agencia.
- Real de enero de 2025 a setiembre de 2026, con corte fijo el miércoles 30/09/2026.

**Fuera del alcance (camino de crecimiento, se documenta y no se construye)**

- Tarjeta de crédito (D7 de Finanzas) y metas de 2025 (D9).
- Meta por ejecutivo o por segmento: el plan no baja a ese nivel (spec de V1, sección 7).
- Seguridad por agencia o por zona: Publish to Web no admite RLS. En producción, roles sobre `dim_agencia`.
- Refresco diario: el reporte es la foto del corte. La medida de prorrateo ya calcula la meta a la fecha.

## 2. Empresa ficticia

**Plenabank S.A.**, la de V1 (sección 2 de su spec, con la comprobación del nombre del 2026-12-07). Mismas 120
agencias en 6 zonas, 1,200 ejecutivos y 4 productos con colocación. Ninguna cifra, estructura ni nombre viene de un
banco real.

## 3. Audiencia, nivel y ritmo

| Aspecto | Definición |
|---|---|
| Audiencia | Gerencia comercial, jefes zonales y jefes de agencia |
| Nivel | Táctico: pocas cifras con su meta, un ranking que dice a quién llamar y el detalle a un clic |
| Ritmo | Semanal: la reunión del lunes revisa la semana cerrada; la semana en curso se mira como avance |
| Interacción | Chips Semana, Zona, Producto y Agencia en la cabecera, cada uno con su panel; la agencia elegida vale en las 2 páginas (D25) |
| Prueba de los 5 segundos | «¿Llegamos a la meta de la semana y quién nos dejó atrás?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPIs (sección 5) | Página |
|---|---|---|---|---|
| P1 | ¿Llegamos a la meta de desembolsos de la semana y cómo va el mes? | Pedir un cierre de mes con campaña o mantener el ritmo | K1, K2 | Metas de la semana |
| P2 | ¿Qué zona, agencia o producto se quedó atrás? | A quién llama la gerencia el lunes y dónde se pone el apoyo de la semana | K1, K7 | Metas de la semana |
| P3 | ¿Falta demanda o falta aprobación? | Campaña de captación, o revisar con Riesgos la política y la evaluación del producto | K3, K4, K5 | Metas de la semana |
| P4 | ¿Qué ejecutivos van bajo sus pares? | Acompañamiento del jefe de agencia o reasignación de cartera | K2 por ejecutivo | Tendencia y equipo |
| P5 | ¿Respondemos a tiempo? | Escalar la cola de evaluación del producto que pasa su estándar | K6 | Tendencia y equipo |

## 5. KPIs

Cada definición cita su base pública. Donde la vitrina fija una convención propia, lo dice. Los estados del embudo
siguen las categorías de «action taken» de HMDA (sección 13), adaptadas a un banco que coloca créditos de consumo y
de empresa.

| # | KPI | Definición | Fuente pública |
|---|---|---|---|
| K1 | Avance de desembolsos | Monto desembolsado / meta de desembolsos del mismo período. La meta de una semana, o de un mes a la fecha, es el plan de cada mes que toca repartido por sus días hábiles (sección 6) | Plan: rubro `meta_desembolsos` de `hecho_plan` (V1). Prorrateo por días hábiles: convención propia, la regla del plan de V1 |
| K2 | Operaciones y ticket | Operaciones desembolsadas y monto promedio por operación | Convención propia sobre `hecho_desembolso` |
| K3 | Solicitudes ingresadas | Solicitudes con fecha de ingreso en el período (cohorte) | Convención propia; «application» de HMDA |
| K4 | Tasa de aprobación | Aprobadas / decididas. Decididas = aprobadas + rechazadas; las desistidas y las que siguen en evaluación no entran | Categorías 1, 2 y 3 de «action taken» de HMDA («Loan originated», «Application approved but not accepted», «Application denied»). Dejar fuera el retiro es convención propia |
| K5 | Conversión a desembolso | Desembolsadas / (desembolsadas + aprobadas sin desembolso). Las aprobadas por desembolsar al corte no entran | Categorías 1 y 2 de HMDA; convención propia |
| K6 | Tiempo de respuesta | Días hábiles de la fecha de ingreso a la de decisión: promedio y % de decididas dentro del estándar del producto (sección 8) | Convención propia; HMDA pública no trae fechas |
| K7 | Colocaciones contra meta | Saldo de colocaciones a fin de mes de la agencia / meta de saldo (`meta_saldo_colocaciones` de `hecho_plan`). Es la K3 de Finanzas por agencia | Series PN00552MM y PN00573MM del BCRP (spec de V1, sección 5) |

**Pares de un ejecutivo (D6).** La mediana de los ejecutivos de la misma cartera y la misma zona. La cartera sale de
los productos que coloca: empresa (Empresas), pyme (MYPE) y personas (Consumo e Hipotecario). No hay meta por
ejecutivo: el visual dice «contra la mediana de sus pares», nunca «contra su meta».

**Notación.** Real sólido, meta en contorno y año anterior en gris, como en Finanzas. Verde y rojo solo en las
varianzas, que llevan además el signo. La semana en curso lleva la marca «en curso» y su meta a la fecha.

## 6. Escenarios y tiempo

| Escenario | Qué es | Origen |
|---|---|---|
| Real | Desembolsos, solicitudes y saldos hasta el corte | `hecho_desembolso`, `hecho_solicitud_dia`, `hecho_cartera` |
| Meta | Plan de 2026 tal como se aprobó, al mes | `hecho_plan`, escenario PL |
| Año anterior | El real de la misma semana ISO, o del mismo mes, de 2025 | El real de 2025; no es un dato aparte |

- **Semana ISO 8601 (D4).** De lunes a domingo; la semana 1 es la que contiene el primer jueves del año. La S40 de
  2026 va del lunes 28/09 al domingo 04/10. El chip dice «S39, 21 al 27/09».
- **Meta semanal.** Una medida: la meta de cada mes repartida por día hábil, sumada en los días de la semana. Nunca
  se guarda. S40 = 1,748.57 × 3/22 + 1,794.93 × 2/21 = 238.44 + 170.95 = **409.4**. La S01 de 2026 toma 3 días
  hábiles de diciembre de 2025 y 1 de enero.
- **Meta a la fecha.** En la semana en curso, solo los días hábiles hasta el corte: 238.4 en la S40.
- **Semana inicial (D5).** El reporte abre en la S39, la última cerrada. La S40 aparece como «en curso».
- **Metas solo de 2026 (D9).** Una semana o un mes de 2025 muestra real y año anterior, sin meta.
- **Corte.** 30/09/2026. Las solicitudes llevan su estado a esa fecha (sección 7).
- **Primera semana (D19).** Los desembolsos de V1 empiezan el 02/01/2025, y el 30 y el 31/12/2024 son días hábiles
  sin operaciones. La S01 de 2025 es parcial: 4,118 operaciones y 128.9, contra 12,772 y 377.1 en la S01 de 2026, con
  4 días hábiles en cada una. Por eso K1 a K6 de la S01 de 2026 van sin ΔPY: la medida devuelve vacío y «¿Cómo leer?»
  lo explica. El chip Semana empieza en la S01 de 2025, marcada «semana parcial»; las semanas de 2024 no se listan.

## 7. Hechos y grano

Matriz de bus: se suman 2 filas y ninguna dimensión cambia. Las 12 tablas de `gold/banca/` conservan su sha256.

| Hecho | Grano | Fecha | Agencia | Producto | Segmento | Ejecutivo | Lo usa |
|---|---|---|---|---|---|---|---|
| `hecho_desembolso` | Una fila por operación (1,191,776) | desembolso | ✓ | ✓ | ✓ | ✓ | los dos |
| `hecho_cartera` | Foto de fin de mes (312,480) | mes | ✓ | ✓ | ✓ | ✓ | los dos |
| `hecho_plan` | Mes, agencia, producto, rubro o meta, escenario | mes | ✓ | ✓ | | | los dos |
| `hecho_solicitud` | Una fila por solicitud, con su estado al corte (se mide en R2, del orden de 2.3 M) | ingreso | ✓ | ✓ | ✓ | ✓ | gold y cifras de control |
| `hecho_solicitud_dia` | Día de ingreso, agencia, ejecutivo, producto, segmento y estado | ingreso | ✓ | ✓ | ✓ | ✓ | Comercial |

Además, una tabla derivada de apoyo, que no es dimensión nueva: `dim_cartera_ejecutivo` (D14).

**Primera cohorte (D18).** Ninguna solicitud ingresa antes del 02/12/2024, el primer día hábil de `dim_fecha`. Las
cohortes van del 02/12/2024 al corte.

**Columnas principales**

- `hecho_solicitud`: `IdSolicitud`, `CodigoSolicitud` sintético, claves de agencia, ejecutivo, producto y segmento,
  `IdFechaIngreso`, `IdFechaDecision` (vacía si no hay decisión al corte), `IdFechaDesembolso` e `IdDesembolso`
  (solo en las desembolsadas), `Estado`, `MontoSolicitado` y `DiasRespuesta` (días hábiles, vacío sin decisión).
- `hecho_solicitud_dia`: las claves del grano, número de solicitudes, monto solicitado, monto desembolsado y suma de
  días de respuesta de las decididas, más el número de decididas dentro del estándar. Con esto K3 a K6 son sumas.

**Estados al corte (D12).** Seis, cada uno con su categoría de HMDA:

| Estado | Grupo | HMDA |
|---|---|---|
| Desembolsada | aprobada, decidida | 1, Loan originated |
| Aprobada sin desembolso | aprobada, decidida | 2, Application approved but not accepted |
| Aprobada por desembolsar al corte | aprobada, decidida | sin equivalente: la acción final todavía no ocurre |
| Rechazada | decidida | 3, Application denied |
| Desistida en evaluación | no decidida | 4, Application withdrawn by applicant |
| En evaluación al corte | no decidida | sin equivalente: la acción final todavía no ocurre |

**Embudo por cohorte de ingreso (D11).** El día de `hecho_solicitud_dia` es el de ingreso. K3 a K6 cuentan la
cohorte de la semana; K1 y K2 cuentan los desembolsos por su fecha. Por eso «desembolsadas» del embudo de la S39 no
es igual a las operaciones de K2 en la S39. «¿Cómo leer?» lo dice.

**Cartera del ejecutivo (D14).** `dim_ejecutivo` no la trae y no puede cambiar (huella). Se deriva en dbt de los
productos que coloca: 120 de empresa, 240 de pyme y 840 de personas (1, 2 y 7 por agencia). Cada zona tiene un
grupo de pares por cartera, de 12 (empresa, Centro) a 182 (personas, Lima Centro). Sale como tabla
`dim_cartera_ejecutivo` (`IdEjecutivo`, `Cartera`) en `gold/banca/`: 1,200 filas, 1 a 1 con `dim_ejecutivo`. Sus
pruebas de dbt piden una sola cartera por ejecutivo y 120, 240 y 840 por cartera.

**Reglas de modelado**

- **El plan vive al mes** (V1). La meta semanal es una medida; el gold guarda el plan aprobado.
- **El plan no baja a ejecutivo ni a segmento** (V1). Filtrar por segmento muestra el real sin meta y lo dice.
- **Un saldo no se suma en el tiempo** (V1): K7 toma el último mes del período.
- **Una solicitud desembolsada enlaza a una sola operación** por `IdDesembolso`, con la misma agencia, ejecutivo,
  producto, segmento y monto. Cada operación de `hecho_desembolso` tiene su solicitud.

## 8. Parámetros del embudo e historia

No hay serie pública del embudo de la banca peruana: los parámetros son supuestos escritos y van al bloque
`[solicitud]` de `generadores/banca/calibracion.toml`. Ninguno viene de un banco real.

| Producto | Aprobación 2025 | Aprobación 2026 | Desistidas en evaluación (de las ingresadas) | Conversión | Respuesta en días hábiles | Estándar | Dentro del estándar 2025 / 2026 | Aprobación a desembolso, días hábiles |
|---|---|---|---|---|---|---|---|---|
| Empresas | 82 % | 82 % | 4 % | 93 % | 3 a 12 | 8 | 88 % / 88 % | 1 a 10 |
| MYPE | 70 % | 64 % | 7 % | 90 % | 0 a 4 | 2 | 88 % / 82 % | 0 a 3 |
| Consumo | 66 % | 59 % | 9 % | 88 % | 0 a 2 | 1 | 88 % / 82 % | 0 a 2 |
| Hipotecario | 74 % | 74 % | 12 % | 80 % | 5 a 20 | 15 | 88 % / 88 % | 10 a 40 |

- La respuesta es uniforme entre el mínimo y el estándar con la probabilidad de «dentro del estándar», y uniforme
  entre el estándar más 1 y el máximo con el resto. El día 0 es el mismo día del ingreso.
- Aprobación a desembolso: uniforme en su rango. Solo días hábiles en las tres fechas.
- Monto solicitado: el de la operación en las desembolsadas; en el resto, el ticket de su producto con la lognormal
  acotada de `calibracion.toml` (V1).
- Las tasas de 2026 rigen para las solicitudes que ingresan desde el 01/01/2026. Las de 2025, para las que ingresan
  antes, incluida la cohorte de diciembre de 2024 (D19).

**Historia (D13).** Sale del dato de V1 y el embudo la explica. Enero a setiembre de 2026, el real es 14,755.3 contra
una meta de 15,790.8 (93.4 %), y casi igual a 2025 (14,896.9). La brecha tiene dos causas:

1. **Consumo y MYPE: se aprueba menos.** En 2026 la aprobación baja 7 puntos en Consumo y 6 en MYPE. Las solicitudes
   crecen, pero los desembolsos quedan como en 2025 (Consumo 4,225.3, MYPE 3,319.0) y la mora de los dos baja
   (Consumo de 5.00 % a 4.01 %, MYPE de 8.09 % a 6.49 %, a setiembre). Con la aprobación de 2025, por construcción,
   Consumo habría desembolsado 4,726.6 contra su meta de 4,432.6 y MYPE 3,630.2 contra 3,515.3. La respuesta se
   alarga: menos decididas dentro del estándar. Une los dos reportes: Finanzas ve la mora bajar y Comercial ve por
   qué no llega la meta.
2. **Empresas: el ticket.** El embudo no cambia. Las operaciones son casi las mismas (5,315 contra 5,299, +0.3 %) y el
   ticket baja 3.2 %: 159.8 menos que en 2025 y la brecha más grande, 495.0 contra la meta (91.6 %).

Hipotecario queda estable (92.9 %). Consumo (95.3 %) y MYPE (94.4 %) son los productos más cerca de su meta: la
historia no dice que vayan peor, sino que con la aprobación de antes la habrían pasado.

**Lo que R2 puede mover.** Si el generador no deja las cifras de rango de la sección 9 dentro de su rango, R2 mueve
solo la regla de reparto de las solicitudes no desembolsadas entre ejecutivos y días, y la declara en el ADR 0018.
Las tasas de esta tabla quedan fijas.

## 9. Cifras de control

Se acuerdan antes de construir. Python, dbt y DAX las calculan por separado y coinciden sin tolerancia. Las de tipo
**exacta** salen del gold de V1 y valen desde ya; las de **igualdad** se prueban en cada corrida; las de **rango**
salen del generador nuevo: la spec fija el rango, R2 congela el valor en el manifiesto y desde ahí cuadran sin
tolerancia.

| # | Cifra | Tipo | Valor | Derivación |
|---|---|---|---|---|
| C1 | Meta de la S40 | exacta | 409.4 (238.44 de setiembre y 170.95 de octubre) | 1,748.57 × 3/22 + 1,794.93 × 2/21 |
| C2 | S39, del 21 al 27/09/2026 | exacta | 347.6 de 397.4: 87.5 %; 12,924 operaciones; −7.6 % contra la S39 de 2025 (376.1) | `hecho_desembolso` y meta prorrateada |
| C3 | S40 al corte, del 28 al 30/09 | exacta | 227.2 de 238.4: 95.3 %; 7,700 operaciones | Meta a la fecha, solo setiembre |
| C4 | Setiembre de 2026 | exacta | 1,660.1 de 1,748.6: 94.9 %; 56,820 operaciones | Mes cerrado |
| C5 | Avance de la S39 por zona | exacta | Centro 61.0 %, Lima Centro 82.1 %, Lima Norte 84.4 %, Sur 86.7 %, Lima Sur y Este 98.4 %, Norte 104.5 % | Ranking de «Toda la red» |
| C6 | Avance de la S39 por producto | exacta | Empresas 76.0 %, MYPE 97.8 %, Consumo 94.5 %, Hipotecario 86.7 % | Avance por producto |
| C7 | Trece semanas, S28 a S40 | exacta | De 81.8 % (S33) a 107.1 % (S38); S40 al corte 95.3 % | Tendencia de la página 2 |
| C8 | Colocaciones a setiembre de 2026 | exacta | 39,716.97 de 39,200.00: 101.3 %; por agencia, de 97.0 % a 106.2 % | K7; el total es la C4 de Finanzas |
| C9 | Prorrateo semanal | igualdad | | En cada mes cerrado de 2026, por agencia y producto, las partes de las semanas que lo tocan suman su meta (4,224 celdas, 0 diferencias). Amplía la C9 de Finanzas |
| C10 | Desembolsadas | igualdad | | Filas y monto de las solicitudes desembolsadas iguales a `hecho_desembolso` por mes, agencia y producto |
| C11 | Identidades del embudo | igualdad | | Por cohorte, desde la de diciembre de 2024: ingresadas = decididas + desistidas en evaluación + en evaluación al corte; decididas = aprobadas + rechazadas; aprobadas = desembolsadas + aprobadas sin desembolso + aprobadas por desembolsar al corte |
| C12 | Agregado diario | igualdad | | `hecho_solicitud_dia` suma exacto `hecho_solicitud` en solicitudes, montos, días de respuesta y decididas dentro del estándar, sin excepción de cohorte |
| C13 | Embudo por producto y año | rango | Aprobación, desistimiento y conversión a ±1.0 punto del parámetro (±1.5 en Empresas e Hipotecario); dentro del estándar a ±2.0 | Cohortes de 2025 y de enero a agosto de 2026, que ya maduraron. La de diciembre de 2024 queda fuera (D19) |
| C14 | Fechas | igualdad | | Ingreso ≤ decisión ≤ desembolso, todas en días hábiles; ningún ingreso antes del 02/12/2024; ninguna solicitud con decisión o desembolso después del corte |
| C15 | Finanzas intacta | igualdad | | Los 12 Parquet de `gold/banca/` con el sha256 de `a675fea`, y C1 a C12 de Finanzas sin cambios |

Además, una prueba de rangos: los días de respuesta y de aprobación a desembolso caen en los rangos de la sección 8.

## 10. Páginas

**Rediseño visual (R3b, firmado el 2026-12-15).** El [wireframe](diseno/wireframe.md) describe el diseño nuevo: riel ancho con
Año, Mes, Zona y Agencia (D27, D29), fotos de producto que filtran (D28), selector de producto en la página 2 (D30) y
lenguaje llano (D33). Lo que sigue describe el reporte construido en R4 y R5, vigente hasta la reconstrucción.

Plantilla de chrome `ejecutivo-84` en claro, lienzo de 1920 × 1080 en la grilla de 12 px. Cabecera con el monograma
«P», el título «Seguimiento comercial», el subtítulo común y 2 pestañas propias; la navegación de Power BI va apagada
(ADR 0016). Fila de chips: Semana, Zona, Producto y Agencia, cada uno con su panel por bookmark. Cifras con coma de
miles y punto decimal, M y K. Pie: «Fuente: generador sintético de banca, semilla fija, calibrado con el agregado
«Empresas Bancarias» de BCRPData. Datos sintéticos.» y el corte, 30/09/2026.

**Página 1. Metas de la semana (dirección T2).**

- Titular de hallazgo dinámico, por ejemplo: «La red cerró la S39 en 87.5 % de su meta; Centro quedó en 61.0 %».
- Cuatro cifras: desembolsos de la semana contra meta con su ΔPY (K1, K2), mes a la fecha contra meta (K1),
  solicitudes ingresadas de la semana con su ΔPY (K3) y tasa de aprobación con la del año anterior (K4).
- Ranking de avance de menor a mayor: 6 zonas con «Toda la red»; las agencias de la zona al elegirla (D7).
  La zona se elige en el chip Zona y la agencia en el chip Agencia, que vale en las 2 páginas (D25, D26).
- Embudo de la cohorte de la semana: ingresadas, decididas, aprobadas y desembolsadas, con K4 y K5.
- Avance por producto.

**Página 2. Tendencia y equipo (dirección T1).**

- Trece semanas de desembolsos contra meta, con la S40 marcada «en curso» y el año anterior en gris.
- Ejecutivos de la agencia elegida contra la mediana de sus pares (D15, D23): monto y operaciones de la ventana fija
  S36 a S39, que es la de la S39 y la S40; con otra semana elegida, el panel dice que la ventana es fija. Sin agencia
  elegida, la tabla muestra las zonas con K7.
- Tiempo de respuesta por producto (K6): promedio y % dentro del estándar, contra el año anterior.

**Lo que R3 decidió con este dato (D21).** En la S39 el avance por agencia va de 14.9 % a 544.1 % (de 33.2 % a
235.6 % en setiembre): una operación de Empresas de cerca de 1 M mueve la semana de una agencia. El ranking de
agencias ordena por el mes a la fecha, con la semana como punto y las dos etiquetas; el de zonas ordena por la
semana. La página 1 baja hasta zona y producto (D22) y las tasas de una cohorte sin madurar van atenuadas (D24). El
detalle de cada bloque está en el [wireframe](diseno/wireframe.md).

**Overlays.** «¿Cómo leer?» (semana ISO, meta prorrateada y meta a la fecha, cohorte de ingreso contra fecha de
desembolso, por qué no hay meta por ejecutivo, los seis estados y la S01 de 2025 como semana parcial) y «Origen y cifras de control» (semilla, parámetros
del embudo, C10 a C13 con su estado, la cita de HMDA y el corte).

## 11. Supuestos del generador

- `generadores/banca/solicitudes.py` lee los desembolsos ya generados y nunca reescribe los 12 Parquet de V1. Su
  flujo aleatorio se deriva de la semilla del sector con una etiqueta propia (D3).
- **Hacia atrás desde cada desembolso.** Cada operación crea su solicitud desembolsada: fecha de decisión = fecha
  de desembolso menos los días de aprobación a desembolso; fecha de ingreso = decisión menos los días de respuesta.
- **El resto del embudo, por cohorte.** Por producto y año, las tasas de la sección 8 fijan cuántas solicitudes
  aprobadas sin desembolso, rechazadas y desistidas acompañan a las desembolsadas. Se reparten entre los ejecutivos y
  los días con peso igual a sus desembolsadas del mes; la regla exacta va al ADR 0018.
- **Cohortes del final.** Las solicitudes que se habrían desembolsado después del corte no tienen operación en V1.
  El generador las crea con el ritmo de setiembre de 2026 de cada ejecutivo y producto (operaciones por día hábil),
  hasta el plazo máximo del producto: quedan «Aprobada por desembolsar al corte» o «En evaluación al corte» según su
  fecha de decisión. Sin esto, las ingresadas de las últimas semanas caerían, sobre todo en Hipotecario.
- **Arranque (D18).** Si el ingreso calculado hacia atrás desde una operación cae antes del 02/12/2024, el plazo de
  aprobación a desembolso y la respuesta se sortean condicionados a caber, dentro de sus rangos; la regla exacta va
  al ADR 0018. Medido con una sonda en R2: unas 448 solicitudes de Hipotecario, contra 8,386 operaciones de
  Hipotecario en 2025 (5.3 %). En el peor caso, con todas dentro del estándar, ese porcentaje de Hipotecario 2025 sube
  0.6 puntos, dentro del ±2.0 de C13. R2 mide el efecto real en K6 y C13.
- **Cohorte de diciembre de 2024 (D19).** Sigue la regla de toda cohorte, con las tasas de 2025: sus aprobadas sin
  desembolso, rechazadas y desistidas acompañan, en proporción, a las desembolsadas que tiene. Su cola no se completa:
  las solicitudes que se habrían desembolsado en diciembre de 2024 serían «Desembolsada» sin operación en
  `hecho_desembolso` y romperían C10. Su volumen queda corto y sus tasas no cambian.
- **Fechas que no se guardan (D20).** La aprobada que no convierte sortea una fecha de desembolso hipotética, igual
  que una desembolsada: si cae después del corte, queda «Aprobada por desembolsar al corte». La desistida sortea su
  fecha de retiro como una respuesta: si cae después del corte, queda «En evaluación al corte», igual que la rechazada
  con decisión después del corte. Ninguna de las dos fechas se guarda: `IdFechaDesembolso` va solo en las
  desembolsadas, y la desistida lleva `IdFechaDecision` y `DiasRespuesta` vacíos.
- El generador escribe el raw en Parquet con manifiesto sha256 (ADR 0002) y dos corridas dan los mismos bytes.

## 12. Decisiones

D1 a D10 son las del plan aprobado el 2026-12-10, con el resultado del paso 0. D11 a D17 son de esta spec, D18 a
D20 de su enmienda de R2, D21 a D24 de su enmienda de R3, D25 y D26 de su enmienda de R5 y D27 a D33 del rediseño
visual (R3b, firmadas el 2026-12-15 con el [wireframe](diseno/wireframe.md)). D34 a D38 son del rediseño que Jurgen firmó el
2026-12-21.

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D1 | Un modelo por reporte, con copia del TMDL común y prueba de conformidad (ADR 0017) | Modelo `plenabank` compartido | La prueba 3 del paso 0 no pasó: Finanzas no se puede pasar a delgado sin cambiar su URL |
| D2 | `hecho_solicitud` en el gold y `hecho_solicitud_dia` en el modelo | Importar cada solicitud | Ninguna pregunta táctica abre una solicitud, y Desktop en el asiento topa con 4 GB |
| D3 | `solicitudes.py` parte de los desembolsos, con flujo aleatorio propio | Regenerar el sector | Un sorteo nuevo en el flujo común movería los 12 Parquet y obligaría a recuadrar Finanzas |
| D4 | Semana ISO y meta semanal en una medida | Semanas 1 a 5 de cada mes | La semana del mes rompe la serie de 13 semanas y esconde el reto de la meta partida |
| D5 | Abre en la S39; la S40 como en curso | Abrir en la semana en curso | La reunión del lunes revisa la semana cerrada; 3 días de 5 no bastan para juzgar una agencia |
| D6 | Ejecutivos contra la mediana de sus pares de cartera y zona | Repartir la meta de la agencia | El plan no baja a ejecutivo: repartirlo inventa un dato |
| D7 | Ranking de 6 zonas, o de las agencias de la zona elegida | Las 120 agencias | 120 barras no caben en 1080 px ni se leen |
| D8 | Embudo con parámetros declarados y una historia | Ruido sin historia | No hay serie pública del embudo; la historia une los dos reportes |
| D9 | Metas solo de 2026; 2025 como año anterior | Rehacer el plan de 2025 | La meta de 2025 es su propio real más 6 %; rehacerla cambia el gold de Finanzas |
| D10 | Drill-through de la agencia a la página 2 (reemplazada por D25) | Chip de agencia | Pasó la prueba 4 del paso 0 en el enlace público |
| D11 | Embudo por cohorte de ingreso | Cada estado contado en la fecha de su evento | Las identidades de C11 son de cohorte, y un solo día en el agregado cumple D2. La fecha de desembolso ya la tiene K1 |
| D12 | Seis estados al corte | Los cinco del pitch, con lo pendiente dentro de «Aprobada sin desembolso» | Lo pendiente al corte no es un desistimiento: mezclarlo baja K5 en las últimas semanas sin motivo de negocio |
| D13 | Historia con dos causas: aprobación en Consumo y MYPE, ticket en Empresas | Solo la aprobación de Consumo y MYPE | El dato de V1 pone la brecha mayor en Empresas, con las mismas operaciones y menor ticket; contar solo la aprobación la contradice |
| D14 | Cartera del ejecutivo derivada en dbt | Una columna nueva en `dim_ejecutivo` | La dimensión tiene huella fija; la cartera sale sin ambigüedad de los productos que coloca |
| D15 | Ejecutivos sobre 4 semanas cerradas; la ventana la fija D23 | Solo la semana elegida | Un ejecutivo de empresa coloca 1 o 2 operaciones por semana: la semana sola lo ordena al azar |
| D16 | La S01 toma su parte de diciembre de 2025 | Cortar la S01 en el 01/01 | La medida es la misma para toda semana; el plan de diciembre de 2025 existe en el gold |
| D17 | Aprobación sobre decididas, con los estados de HMDA | Aprobadas / ingresadas | Las desistidas y las pendientes no son una decisión del banco; mezclarlas mide otra cosa |
| D18 | Ningún ingreso antes del 02/12/2024: los plazos de las operaciones afectadas se sortean condicionados a caber | Fechas anteriores a `dim_fecha` en `hecho_solicitud` | `dim_fecha` tiene huella fija; una fecha sin fila rompe la integridad con la dimensión conformada y acota C10 y C12. El sesgo cabe en C13 |
| D19 | Cohorte de diciembre de 2024 con las tasas de 2025 y sin completar su cola; la S01 de 2025 es parcial y no sirve de año anterior | Solo desembolsadas, fuera del agregado | Las identidades y el agregado valen sin excepción. La S01 de 2025 ya es parcial en los desembolsos de V1 (desde el 02/01/2025), así que el embudo no la puede salvar |
| D20 | Fechas hipotéticas, no guardadas, para la aprobada que no convierte y para la desistida | Decidir su estado sin fecha | Sin fecha, en las semanas recientes las que convierten quedan pendientes y las que no ya cuentan: K5 se hunde contra D12 |
| D21 | Ranking de agencias por el avance del mes a la fecha, con la semana como punto | Por el avance de la semana | En la S39 la semana va de 14.9 % a 544.1 % por agencia: una operación de Empresas ordena el ranking. El mes a la fecha de la S39 va de 35.5 % a 256.5 % y la semana sigue a la vista |
| D22 | La página 1 baja hasta zona y producto; el detalle de una agencia está en la página 2 | Cada cifra de la página 1 por agencia y producto | En una agencia, la semana de un producto son pocas operaciones y no ordena nada; el chip Agencia marca la agencia en el ranking y el detalle se ve en la página 2 (D25) |
| D23 | Ejecutivos en la ventana fija S36 a S39, la de la S39 y la S40 | Una ventana móvil de 4 semanas hasta la elegida | La reunión del lunes mira a los ejecutivos con lo último cerrado; otra semana elegida no mueve la ventana y el panel lo dice |
| D24 | Con menos de 80 % de la cohorte decidida, la tasa va atenuada, con el aviso «Cohorte en evaluación: N % decidida» y sin ΔPY (tarjetas de solicitudes y aprobación, embudo y K6). K4 a K6 no cambian de definición | Comparar a la misma edad de la cohorte | En la S39 están decididas el 40 % de Empresas y el 8 % de Hipotecario: su aprobación sale cerca de 100 % contra un año anterior ya maduro. Comparar a la misma edad pide fechas por solicitud en el modelo, contra D2 |
| D25 | La agencia se elige en un chip sincronizado en las 2 páginas; en la página 1 solo marca su fila del ranking y «Ver sus ejecutivos ▸» navega a la página 2 | Drill-through nativo desde el ranking (D10) | En Deneb el drill-through pide clic derecho, y junto a un segmentador sobre la misma columna se intersectan en la página 2 ([ADR 0021](../../docs/adr/0021-chips-en-panel-con-la-agencia-sincronizada.md)) |
| D26 | La zona se elige solo en el chip Zona; con ella, el ranking baja a sus agencias | Clic en la zona del ranking | Un visual no se filtra a sí mismo: el chip no se enteraría y habría dos estados de zona |
| D27 | Año y Mes, en el riel, eligen la semana: la última cerrada cuyo último día hábil cae en el mes. Reemplaza al chip Semana | Chip Semana con las 92 semanas | El marco común del rediseño lleva Año y Mes en toda vitrina con fecha; la reunión del lunes sigue mirando la última semana cerrada (D5) |
| D28 | El producto se elige con las 4 fotos de la página 1; otro clic lo quita. Reemplaza al chip Producto | Chip Producto | Decisión firmada del rediseño (fotos de categoría que filtran); la foto muestra además el avance de cada producto |
| D29 | La zona se elige en la lista del riel (D26 sigue): las barras del ranking y los pasos de solicitudes no filtran. Ajusta la regla 7 del rediseño para V3 | Clic en la barra de la zona o en un paso | Con zona elegida el ranking muestra sus agencias: la barra de la zona desaparece al filtrar. Un paso es un estado de las mismas solicitudes: filtrarlo deja las tarjetas sin sentido |
| D30 | En la página 2, un selector compacto (Todos y los 4 productos, sin foto) filtra solo la tendencia | Repetir las fotos en la página 2 | Las fotos son el esqueleto de la página 1; ejecutivos y tiempo de respuesta ya se leen por producto o no lo necesitan |
| D31 | La semana en curso aparece solo en la tendencia, rayada y contra su meta al corte | Abrir la página 1 en la semana en curso | La página 1 muestra la última semana cerrada (D5); 3 días de 5 no ordenan un ranking |
| D32 | El ranking de agencias muestra las 12 más atrasadas en el mes y resume el resto («y N agencias más, todas sobre X %»); la agencia elegida reemplaza a la 12.ª si estaba fuera | Todas las agencias de la zona | Lima Centro tiene 26 agencias: en 330 px quedan filas de 12 px que no se leen |
| D33 | Texto visible en lenguaje llano: semana por fechas, «contra el año pasado», «puntos», «monto promedio», «solicitudes que entraron», «con respuesta» y «Datos de ejemplo» | Número ISO de la semana, ΔPY, pp, cohorte, ticket y «datos sintéticos» | Decisión firmada del rediseño: el lector es de negocio y de otra área. Las definiciones de K1 a K7 no cambian |
| D34 | Las zonas se ordenan por los millones que les faltan para su meta, no por el porcentaje. Las barras parten de cero: lo que falta a la izquierda y lo que sobra a la derecha | Ordenar por avance | El titular mandaba a Centro (61.0 % de su meta) cuando a Lima Centro le falta más: 20.5 M contra 15.1 M |
| D35 | Las agencias se ordenan por los millones que faltan en el mes a la fecha, con 8 a la vista. Reemplaza el orden y la cantidad de D21 y D32; el mes sigue mandando, para que una operación grande no ordene la lista | Por porcentaje, con 12 a la vista | El porcentaje pone arriba a agencias chicas. Con las llamadas del lunes en el mismo panel, 12 filas no se leen |
| D36 | «Llamadas del lunes»: los 2 cruces de zona y producto a los que más les faltó en la semana, con lo que cambió frente al año pasado (operaciones o monto promedio) y sus 12 semanas | Dejar que el lector cruce fotos y ranking | Es la acción que sale de la reunión: a quién llamar y qué preguntar |
| D37 | El titular nombra a quien explica la falta: una zona si tiene la mitad o más, dos si la suman juntas, ninguna si está repartida. Con zona elegida, nombra productos | Nombrar siempre a la más atrasada | Una falta repartida no tiene un culpable, y decir uno manda la llamada equivocada |
| D38 | Cabecera con página, reporte, filete, titular y contexto; riel ancho con ícono por página; un decimal bajo 100 y ninguno desde 100; «vs» en lugar de «contra»; sin «Origen y cifras de control» ni «Datos de ejemplo» en el reporte. Los créditos de las fotos van al final de «¿Cómo leer?» | Mantener la cabecera y el pie de R3b | Estándares de la vitrina del 2026-12-21. El origen y las cifras de control siguen en esta spec y en el README |

## 13. Fuentes consultadas el 2026-12-11

- CFPB y FFIEC, «Public HMDA - LAR Data Fields», campo `action_taken` (1 «Loan originated», 2 «Application approved
  but not accepted», 3 «Application denied», 4 «Application withdrawn by applicant», 5 «File closed for
  incompleteness»): https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/
- CFPB, Regulation C, 12 CFR 1003.4, y su interpretación oficial (cómo se reporta la acción tomada):
  https://www.consumerfinance.gov/rules-policy/regulations/1003/4/
- ISO 8601: semana de lunes a domingo y semana 1 con el primer jueves del año. La norma es de pago y no se leyó su
  texto; la regla se aplica con las funciones ISO de DuckDB, y el script comprueba que la S40 de 2026 va del 28/09 al
  04/10.
- BCRPData: las series de colocaciones de la spec de V1 (sección 14 de esa spec).
