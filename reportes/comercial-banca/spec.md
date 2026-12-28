# Seguimiento comercial: especificación

Qué responde el reporte comercial de Plenabank, con qué definiciones y cómo se comprueba. Reusa el gold de banca de
Planeamiento financiero sin cambiar un byte y suma el embudo de solicitudes. Los datos son sintéticos. Las columnas del
gold están en el [diccionario](../../docs/diccionario/banca.md), y el detalle visual, en el
[wireframe](diseno/wireframe.md). Los montos van en millones de soles.

## 1. Problema y alcance

La gerencia comercial de un banco se reúne cada lunes a revisar la semana que cerró: si se llegó a la meta de
desembolsos, quién se quedó atrás y por qué. La meta vive al mes, la reunión es por semana y las semanas no respetan el
borde del mes. El dato existe en los desembolsos, las solicitudes y el plan, pero cada jefe arma su propio corte en una
hoja de cálculo.

El reporte cubre, en 2 páginas de nivel táctico, los desembolsos contra la meta semanal y mensual de 2026, el embudo de
solicitudes, los ejecutivos contra sus pares, el tiempo de respuesta y las colocaciones contra la meta de saldo por
agencia. El real va de enero de 2025 a setiembre de 2026, con corte fijo el miércoles 30/09/2026.

Quedan fuera:

- Tarjeta de crédito (D7 de Finanzas) y metas de 2025 (D9).
- Metas por ejecutivo o por segmento: el plan no baja a ese nivel.
- Seguridad por agencia o por zona, que Publish to Web no admite. En producción irían roles sobre `dim_agencia`.
- Refresco diario: el reporte es la foto del corte, y la medida de prorrateo ya calcula la meta a la fecha.

## 2. Empresa

Plenabank S.A., la ficticia de [Planeamiento financiero](../finanzas-banca/spec.md): 120 agencias en 6 zonas, 1,200
ejecutivos y 4 productos con colocación. Ninguna cifra, estructura ni nombre viene de un banco real.

## 3. Audiencia y uso

| Aspecto | Definición |
|---|---|
| Audiencia | Gerencia comercial, jefes zonales y jefes de agencia |
| Nivel | Táctico: pocas cifras con su meta, un orden que dice a quién llamar y el detalle a un clic |
| Ritmo | Semanal: la reunión del lunes revisa la semana cerrada; la semana en curso se mira como avance |
| Interacción | Año, Mes, Zona y Agencia en el riel, fotos de producto que filtran la página 1 y un selector de producto en la 2 |
| Lectura inmediata | «¿Llegamos a la meta de la semana y quién nos dejó atrás?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPI | Página |
|---|---|---|---|---|
| P1 | ¿Llegamos a la meta de desembolsos de la semana y cómo va el mes? | Pedir un cierre de mes con campaña o mantener el ritmo | K1, K2 | Metas de la semana |
| P2 | ¿Qué zona, agencia o producto se quedó atrás? | A quién llama la gerencia el lunes y dónde pone el apoyo de la semana | K1, K7 | Metas de la semana |
| P3 | ¿Falta demanda o falta aprobación? | Campaña de captación, o revisar con Riesgos la política y la evaluación del producto | K3, K4, K5 | Metas de la semana |
| P4 | ¿Qué ejecutivos van bajo sus pares? | Acompañamiento del jefe de agencia o reasignación de cartera | K2 por ejecutivo | Tendencia y equipo |
| P5 | ¿Respondemos a tiempo? | Escalar la cola de evaluación del producto que pasa su estándar | K6 | Tendencia y equipo |

## 5. KPIs

Cada definición cita su base pública. Donde el reporte fija una convención propia, lo dice. Los estados del embudo siguen
las categorías de «action taken» de HMDA (sección 13), adaptadas a un banco que coloca créditos de consumo y de empresa.

| # | KPI | Definición | Fuente |
|---|---|---|---|
| K1 | Avance de desembolsos | Monto desembolsado / meta del mismo período. La meta de una semana, o de un mes a la fecha, es el plan de cada mes que toca repartido por sus días hábiles (sección 6) | Plan: rubro `meta_desembolsos` de `hecho_plan`; prorrateo, convención propia |
| K2 | Operaciones y ticket | Operaciones desembolsadas y monto promedio por operación | Propia, sobre `hecho_desembolso` |
| K3 | Solicitudes ingresadas | Solicitudes con fecha de ingreso en el período (cohorte) | Propia; «application» de HMDA |
| K4 | Tasa de aprobación | Aprobadas / decididas. Decididas = aprobadas + rechazadas; las desistidas y las que siguen en evaluación no entran | Categorías 1, 2 y 3 de HMDA; dejar fuera el retiro es convención propia |
| K5 | Conversión a desembolso | Desembolsadas / (desembolsadas + aprobadas sin desembolso). Las aprobadas por desembolsar al corte no entran | Categorías 1 y 2 de HMDA; propia |
| K6 | Tiempo de respuesta | Días hábiles del ingreso a la decisión: promedio y % de decididas dentro del estándar del producto (sección 8) | Propia; HMDA pública no trae fechas |
| K7 | Colocaciones contra meta | Saldo a fin de mes de la agencia / meta de saldo (`meta_saldo_colocaciones` de `hecho_plan`). Es la K3 de Finanzas por agencia | Series PN00552MM y PN00573MM del BCRP |

**Pares de un ejecutivo (D6).** La mediana de los ejecutivos de la misma cartera y zona. La cartera sale de los productos
que coloca: empresa (Empresas), pyme (MYPE) y personas (Consumo e Hipotecario). No hay meta por ejecutivo: el visual dice
«contra la mediana de sus pares», nunca «contra su meta».

**Notación.** Real sólido, meta en contorno y año anterior en gris, como en Finanzas. Verde y rojo solo en las varianzas,
que además llevan el signo. La semana en curso lleva la marca «en curso» y su meta a la fecha.

## 6. Escenarios y tiempo

| Escenario | Qué es | Origen |
|---|---|---|
| Real | Desembolsos, solicitudes y saldos hasta el corte | `hecho_desembolso`, `hecho_solicitud_dia`, `hecho_cartera` |
| Meta | Plan de 2026, al mes | `hecho_plan`, escenario PL |
| Año anterior | El real de la misma semana ISO, o del mismo mes, de 2025 | El real de 2025; no es un dato aparte |

- **Semana ISO 8601 (D4).** De lunes a domingo; la semana 1 es la que contiene el primer jueves del año. La S40 de 2026 va
  del lunes 28/09 al domingo 04/10.
- **Meta semanal.** Es una medida: la meta de cada mes repartida por día hábil y sumada en los días de la semana. Nunca se
  guarda. S40 = 1,748.57 × 3/22 + 1,794.93 × 2/21 = 238.44 + 170.95 = **409.4**. La S01 de 2026 toma 3 días hábiles de
  diciembre de 2025 y 1 de enero.
- **Meta a la fecha.** En la semana en curso, solo los días hábiles hasta el corte: 238.4 en la S40.
- **Semana inicial (D5).** El reporte abre en la S39, la última cerrada. La S40 aparece como «en curso».
- **Metas solo de 2026 (D9).** Una semana o un mes de 2025 muestra real y año anterior, sin meta.
- **Primera semana (D19).** Los desembolsos empiezan el 02/01/2025, y el 30 y el 31/12/2024 son días hábiles sin
  operaciones. La S01 de 2025 es parcial: 4,118 operaciones y 128.9, contra 12,772 y 377.1 en la S01 de 2026, con 4 días
  hábiles cada una. Por eso K1 a K6 de la S01 de 2026 van sin variación contra el año anterior, y «¿Cómo leer?» lo explica.

## 7. Hechos y grano

| Hecho | Grano | Fecha | Agencia | Producto | Segmento | Ejecutivo | Lo usa |
|---|---|---|---|---|---|---|---|
| `hecho_desembolso` | Una fila por operación (1,191,776) | desembolso | ✓ | ✓ | ✓ | ✓ | Finanzas y Comercial |
| `hecho_cartera` | Foto de fin de mes (312,480) | mes | ✓ | ✓ | ✓ | ✓ | Finanzas y Comercial |
| `hecho_plan` | Mes, agencia, producto, rubro o meta y escenario | mes | ✓ | ✓ | | | Finanzas y Comercial |
| `hecho_solicitud` | Una fila por solicitud, con su estado al corte (unos 2.3 millones) | ingreso | ✓ | ✓ | ✓ | ✓ | Gold y cifras de control |
| `hecho_solicitud_dia` | Día de ingreso, agencia, ejecutivo, producto, segmento y estado | ingreso | ✓ | ✓ | ✓ | ✓ | Comercial |

Las dimensiones son las de Finanzas, sin cambios, y sus 12 tablas en `gold/banca/` conservan su sha256. Se suma una tabla
de apoyo, `dim_cartera_ejecutivo` (D14).

**Estados al corte (D12).**

| Estado | Grupo | HMDA |
|---|---|---|
| Desembolsada | aprobada, decidida | 1, Loan originated |
| Aprobada sin desembolso | aprobada, decidida | 2, Application approved but not accepted |
| Aprobada por desembolsar al corte | aprobada, decidida | sin equivalente: la acción final todavía no ocurre |
| Rechazada | decidida | 3, Application denied |
| Desistida en evaluación | no decidida | 4, Application withdrawn by applicant |
| En evaluación al corte | no decidida | sin equivalente: la acción final todavía no ocurre |

**Embudo por cohorte de ingreso (D11).** El día de `hecho_solicitud_dia` es el de ingreso. K3 a K6 cuentan la cohorte de la
semana; K1 y K2 cuentan los desembolsos por su fecha. Por eso las «desembolsadas» del embudo de la S39 no son iguales a
las operaciones de la S39, y «¿Cómo leer?» lo dice. Ninguna solicitud ingresa antes del 02/12/2024, el primer día hábil de
`dim_fecha` (D18).

**Cartera del ejecutivo (D14).** Se deriva en dbt de los productos que coloca: 120 de empresa, 240 de pyme y 840 de personas
(1, 2 y 7 por agencia). Cada zona tiene un grupo de pares por cartera, de 12 (empresa, Centro) a 182 (personas, Lima
Centro). Sus pruebas piden una sola cartera por ejecutivo y esos totales.

**Reglas de modelado**

- **El plan vive al mes.** La meta semanal es una medida; el gold guarda el plan por mes.
- **El plan no baja a ejecutivo ni a segmento.** Filtrar por segmento muestra el real sin meta y lo dice.
- **Un saldo no se suma en el tiempo:** K7 toma el último mes del período.
- **Una solicitud desembolsada enlaza a una sola operación**, con la misma agencia, ejecutivo, producto, segmento y monto.
  Cada operación de `hecho_desembolso` tiene su solicitud.

## 8. Parámetros del embudo e historia

No hay serie pública del embudo de la banca peruana: los parámetros son supuestos propios y están en el bloque
`[solicitud]` de [calibracion.toml](../../generadores/banca/calibracion.toml). Ninguno viene de un banco real.

| Producto | Aprobación 2025 | Aprobación 2026 | Desistidas en evaluación (de las ingresadas) | Conversión | Respuesta, días hábiles | Estándar | Dentro del estándar 2025 / 2026 | Aprobación a desembolso, días hábiles |
|---|---|---|---|---|---|---|---|---|
| Empresas | 82 % | 82 % | 4 % | 93 % | 3 a 12 | 8 | 88 % / 88 % | 1 a 10 |
| MYPE | 70 % | 64 % | 7 % | 90 % | 0 a 4 | 2 | 88 % / 82 % | 0 a 3 |
| Consumo | 66 % | 59 % | 9 % | 88 % | 0 a 2 | 1 | 88 % / 82 % | 0 a 2 |
| Hipotecario | 74 % | 74 % | 12 % | 80 % | 5 a 20 | 15 | 88 % / 88 % | 10 a 40 |

- La respuesta es uniforme entre el mínimo y el estándar con la probabilidad de «dentro del estándar», y uniforme entre el
  estándar más 1 y el máximo con el resto. El día 0 es el mismo día del ingreso.
- La aprobación a desembolso es uniforme en su rango. Las tres fechas caen en días hábiles.
- El monto solicitado es el de la operación en las desembolsadas; en el resto, el ticket de su producto.
- Las tasas de 2026 rigen para las solicitudes que ingresan desde el 01/01/2026, y las de 2025 para las anteriores (D19).

**Historia (D13).** Enero a setiembre de 2026, el real es 14,755.3 contra una meta de 15,790.8 (93.4 %) y casi igual a
2025 (14,896.9). La brecha tiene dos causas:

1. **Consumo y MYPE: se aprueba menos.** En 2026 la aprobación baja 7 puntos en Consumo y 6 en MYPE. Las solicitudes crecen,
   pero los desembolsos quedan como en 2025 (Consumo 4,225.3, MYPE 3,319.0) y la mora de los dos baja (Consumo de 5.00 % a
   4.01 %, MYPE de 8.09 % a 6.49 %, a setiembre). Con la aprobación de 2025, por construcción, Consumo habría desembolsado
   4,726.6 contra su meta de 4,432.6 y MYPE 3,630.2 contra 3,515.3. La respuesta además se alarga. Esto une los dos
   reportes: Finanzas ve la mora bajar y Comercial ve por qué no llega la meta.
2. **Empresas: el ticket.** El embudo no cambia. Las operaciones son casi las mismas (5,315 contra 5,299, +0.3 %) y el
   ticket baja 3.2 %: 159.8 menos que en 2025 y la brecha más grande, 495.0 contra la meta (91.6 %).

Hipotecario queda estable (92.9 %). Consumo (95.3 %) y MYPE (94.4 %) son los productos más cerca de su meta: con la
aprobación de antes la habrían pasado.

La regla de reparto de las solicitudes no desembolsadas entre ejecutivos y días está en el
[ADR 0018](../../docs/adr/0018-embudo-derivado-de-los-desembolsos.md).

## 9. Cifras de control

Python, dbt y DAX las calculan por separado y coinciden sin tolerancia. Las **exactas** salen del gold de Finanzas; las de
**igualdad** se prueban en cada corrida; las de **rango** salen del generador de solicitudes, deben caer en un rango fijado
antes de construir y su valor queda en el manifiesto.

| # | Cifra | Tipo | Valor | Derivación |
|---|---|---|---|---|
| C1 | Meta de la S40 | exacta | 409.4 (238.44 de setiembre y 170.95 de octubre) | 1,748.57 × 3/22 + 1,794.93 × 2/21 |
| C2 | S39, del 21 al 27/09/2026 | exacta | 347.6 de 397.4: 87.5 %; 12,924 operaciones; −7.6 % contra la S39 de 2025 (376.1) | `hecho_desembolso` y meta prorrateada |
| C3 | S40 al corte, del 28 al 30/09 | exacta | 227.2 de 238.4: 95.3 %; 7,700 operaciones | Meta a la fecha, solo setiembre |
| C4 | Setiembre de 2026 | exacta | 1,660.1 de 1,748.6: 94.9 %; 56,820 operaciones | Mes cerrado |
| C5 | Avance de la S39 por zona | exacta | Centro 61.0 %, Lima Centro 82.1 %, Lima Norte 84.4 %, Sur 86.7 %, Lima Sur y Este 98.4 %, Norte 104.5 % | Toda la red |
| C6 | Avance de la S39 por producto | exacta | Empresas 76.0 %, MYPE 97.8 %, Consumo 94.5 %, Hipotecario 86.7 % | Avance por producto |
| C7 | Trece semanas, S28 a S40 | exacta | De 81.8 % (S33) a 107.1 % (S38); S40 al corte 95.3 % | Tendencia de la página 2 |
| C8 | Colocaciones a setiembre de 2026 | exacta | 39,716.97 de 39,200.00: 101.3 %; por agencia, de 97.0 % a 106.2 % | K7; el total es la C4 de Finanzas |
| C9 | Prorrateo semanal | igualdad | | En cada mes cerrado de 2026, por agencia y producto, las partes de las semanas que lo tocan suman su meta (4,224 celdas, 0 diferencias) |
| C10 | Desembolsadas | igualdad | | Filas y monto de las solicitudes desembolsadas iguales a `hecho_desembolso` por mes, agencia y producto |
| C11 | Identidades del embudo | igualdad | | Por cohorte: ingresadas = decididas + desistidas + en evaluación al corte; decididas = aprobadas + rechazadas; aprobadas = desembolsadas + sin desembolso + por desembolsar al corte |
| C12 | Agregado diario | igualdad | | `hecho_solicitud_dia` suma exacto `hecho_solicitud` en solicitudes, montos, días de respuesta y decididas dentro del estándar |
| C13 | Embudo por producto y año | rango | Aprobación, desistimiento y conversión a ±1.0 punto del parámetro (±1.5 en Empresas e Hipotecario); dentro del estándar a ±2.0 | Cohortes de 2025 y de enero a agosto de 2026, que ya maduraron; la de diciembre de 2024 queda fuera (D19) |
| C14 | Fechas | igualdad | | Ingreso ≤ decisión ≤ desembolso, en días hábiles; ningún ingreso antes del 02/12/2024 ni decisión o desembolso después del corte |
| C15 | Finanzas intacta | igualdad | | Los 12 Parquet de `gold/banca/` con su sha256, y C1 a C12 de Finanzas sin cambios |

Una prueba de rangos comprueba además que los días de respuesta y de aprobación a desembolso caen en los de la sección 8.
El resultado del modelo está en [cuadre-modelo.json](qa/cuadre-modelo.json).

## 10. Páginas

El [wireframe](diseno/wireframe.md) define los bloques y los textos. El lienzo es de 1920 x 1080, con la navegación propia
en un riel ancho que lleva además los filtros. La cabecera tiene la página, el reporte, el titular con el hallazgo y el
contexto; el pie, la página y la fecha de la información.

**Metas de la semana.** Responde si se llegó a la meta, quién quedó atrás y a quién llamar.

- Cuatro tarjetas: desembolsos de la semana y del mes a la fecha contra su meta, solicitudes recibidas y tasa de
  aprobación.
- Fotos de producto con su avance, que filtran la página (D28).
- Brecha contra la meta por zona, o por agencia con una zona elegida, y las 2 llamadas del lunes (D34 a D36).
- Avance de las solicitudes, del ingreso al desembolso.

**Tendencia y equipo.** Responde cómo viene la meta y quién necesita apoyo.

- Doce semanas cerradas contra su meta y, en setiembre de 2026, la semana en curso (D31).
- Ejecutivos de la agencia elegida contra la mediana de sus pares; sin agencia, las colocaciones por zona (K7).
- Tiempo de respuesta por producto (K6).

«¿Cómo leer?» numera cada bloque y explica la semana ISO, la meta prorrateada, la cohorte de ingreso contra la fecha de
desembolso y por qué no hay meta por ejecutivo.

## 11. Supuestos del generador

- [solicitudes.py](../../generadores/banca/solicitudes.py) lee los desembolsos ya generados y nunca reescribe los 12
  Parquet de Finanzas. Su flujo aleatorio se deriva de la semilla del sector con una etiqueta propia (D3).
- **Hacia atrás desde cada desembolso.** Cada operación crea su solicitud desembolsada: la decisión es la fecha de
  desembolso menos los días de aprobación a desembolso, y el ingreso, la decisión menos los días de respuesta.
- **El resto del embudo, por cohorte.** Por producto y año, las tasas de la sección 8 fijan cuántas solicitudes aprobadas sin
  desembolso, rechazadas y desistidas acompañan a las desembolsadas.
- **Cohortes del final.** Las solicitudes que se desembolsarían después del corte se crean con el ritmo de setiembre de 2026
  de cada ejecutivo y producto, hasta el plazo máximo del producto, y quedan pendientes. Sin ellas, las ingresadas de las
  últimas semanas caerían, sobre todo en Hipotecario.
- **Arranque (D18).** Si el ingreso calculado cae antes del 02/12/2024, los plazos se sortean condicionados a caber. Alcanza
  a unas 448 solicitudes de Hipotecario, contra 8,386 operaciones de 2025; C13 cubre el efecto.
- **Cohorte de diciembre de 2024 (D19).** Usa las tasas de 2025 y no se completa su cola: esas solicitudes serían
  desembolsadas sin operación en `hecho_desembolso`.
- **Fechas que no se guardan (D20).** La aprobada que no convierte sortea una fecha de desembolso hipotética, y la desistida
  una de retiro. Si caen después del corte, la solicitud queda pendiente.
- El generador escribe el raw en Parquet con manifiesto sha256 ([ADR 0002](../../docs/adr/0002-datos-deterministas.md)), y
  dos corridas dan los mismos bytes.

## 12. Decisiones

Las de arquitectura están en los [ADR](../../docs/adr/README.md). Aquí van las propias del reporte.

| # | Decisión | Alternativa descartada | Motivo |
|---|---|---|---|
| D1 | Un modelo por reporte, con copia del TMDL común y prueba de conformidad ([ADR 0017](../../docs/adr/0017-un-modelo-por-reporte.md)) | Un modelo compartido | Finanzas no se puede pasar a un modelo delgado sin cambiar su enlace público |
| D2 | `hecho_solicitud` en el gold y `hecho_solicitud_dia` en el modelo | Importar cada solicitud | Ninguna pregunta táctica abre una solicitud, y el modelo quedaría demasiado pesado |
| D3 | `solicitudes.py` parte de los desembolsos, con flujo aleatorio propio | Regenerar el sector | Un sorteo nuevo movería los 12 Parquet y obligaría a recuadrar Finanzas |
| D4 | Semana ISO y meta semanal en una medida | Semanas 1 a 5 de cada mes | La semana del mes rompe la serie de 13 semanas y esconde la meta partida |
| D5 | Abre en la S39; la S40, como en curso | Abrir en la semana en curso | La reunión del lunes revisa la semana cerrada; 3 días de 5 no bastan para juzgar una agencia |
| D6 | Ejecutivos contra la mediana de sus pares de cartera y zona | Repartir la meta de la agencia | El plan no baja a ejecutivo: repartirlo inventa un dato |
| D7 | Brecha de 6 zonas, o de las agencias de la zona elegida | Las 120 agencias | 120 barras no caben en 1080 px ni se leen |
| D8 | Embudo con parámetros declarados y una historia | Ruido sin historia | No hay serie pública del embudo, y la historia une los dos reportes |
| D9 | Metas solo de 2026; 2025 como año anterior | Rehacer el plan de 2025 | La meta de 2025 sería su propio real más 6 %, y rehacerla cambia el gold de Finanzas |
| D10 | Drill-through de la agencia a la página 2 (reemplazada por D25) | Un selector de agencia | Funciona en el enlace público |
| D11 | Embudo por cohorte de ingreso | Cada estado en la fecha de su evento | Las identidades de C11 son de cohorte, y basta un día en el agregado |
| D12 | Seis estados al corte | Cinco, con lo pendiente dentro de «Aprobada sin desembolso» | Lo pendiente no es un desistimiento: mezclarlo baja K5 en las últimas semanas sin motivo de negocio |
| D13 | Historia con dos causas: aprobación en Consumo y MYPE, ticket en Empresas | Solo la aprobación | La brecha mayor está en Empresas, con las mismas operaciones y menor ticket |
| D14 | Cartera del ejecutivo derivada en dbt | Una columna en `dim_ejecutivo` | La dimensión tiene huella fija, y la cartera sale sin ambigüedad de sus productos |
| D15 | Ejecutivos sobre 4 semanas cerradas (la ventana la fija D23) | Solo la semana elegida | Un ejecutivo de empresa coloca 1 o 2 operaciones por semana: una sola lo ordena al azar |
| D16 | La S01 toma su parte de diciembre de 2025 | Cortarla en el 01/01 | La medida es la misma para toda semana |
| D17 | Aprobación sobre decididas | Aprobadas / ingresadas | Las desistidas y las pendientes no son una decisión del banco |
| D18 | Ningún ingreso antes del 02/12/2024 | Fechas anteriores a `dim_fecha` | Una fecha sin fila rompe la integridad con la dimensión y acota C10 y C12 |
| D19 | Cohorte de diciembre de 2024 sin completar su cola; la S01 de 2025 no sirve de año anterior | Solo desembolsadas, fuera del agregado | Las identidades y el agregado valen sin excepción, y esa S01 ya es parcial en los desembolsos |
| D20 | Fechas hipotéticas, no guardadas, para decidir el estado | Decidir sin fecha | En las semanas recientes, las que convierten quedarían pendientes y las otras contarían: K5 se hunde |
| D21 | Agencias ordenadas por el mes a la fecha, con la semana a la vista (D35 fija el orden final) | Por el avance de la semana | La semana va de 14.9 % a 544.1 % por agencia: una operación de Empresas ordena la lista |
| D22 | La página 1 baja hasta zona y producto; el detalle de una agencia está en la página 2 | Cada cifra por agencia y producto | En una agencia, la semana de un producto son pocas operaciones |
| D23 | Ejecutivos en la ventana fija de la S36 a la S39 | Una ventana móvil | La reunión mira a los ejecutivos con lo último cerrado; el panel dice que la ventana es fija |
| D24 | Con menos de 80 % de la cohorte decidida, la tasa va atenuada y sin variación | Comparar a la misma edad de la cohorte | En la S39 está decidido el 40 % de Empresas y el 8 % de Hipotecario; comparar a la misma edad pide fechas por solicitud, contra D2 |
| D25 | La agencia se elige en un filtro sincronizado en las 2 páginas | Drill-through nativo (D10) | En Deneb el drill-through pide clic derecho y se intersecta con el segmentador ([ADR 0021](../../docs/adr/0021-chips-en-panel-con-la-agencia-sincronizada.md)) |
| D26 | La zona se elige solo en su filtro; con ella, la brecha baja a sus agencias | Clic en la zona de la brecha | Un visual no se filtra a sí mismo, y habría dos estados de zona |
| D27 | Año y Mes, en el riel, eligen la última semana cerrada del mes | Un filtro con las 92 semanas | Todos los reportes con fecha usan Año y Mes, y la reunión sigue mirando la semana cerrada |
| D28 | El producto se elige con las 4 fotos de la página 1 | Un filtro de producto | La foto muestra además el avance de cada producto |
| D29 | Las barras de la brecha y los pasos de solicitudes no filtran | Clic en la barra o en el paso | Con zona elegida la barra desaparece al filtrar, y un paso es un estado de las mismas solicitudes |
| D30 | En la página 2, un selector compacto de producto filtra solo la tendencia | Repetir las fotos | Las fotos son el esqueleto de la página 1 |
| D31 | La semana en curso aparece solo en la tendencia, rayada y contra su meta al corte | Abrir la página 1 en ella | 3 días de 5 no ordenan nada |
| D32 | El detalle de agencias muestra las más atrasadas y resume el resto (D35 fija la cantidad) | Todas las agencias de la zona | Lima Centro tiene 26: en 330 px quedan filas de 12 px que no se leen |
| D33 | Lenguaje llano: semana por fechas, «puntos», «monto promedio» y «solicitudes recibidas» | Número ISO, pp, cohorte y ticket | El lector es de negocio y de otra área |
| D34 | Las zonas se ordenan por los millones que les faltan, con barras desde cero | Ordenar por avance | El titular mandaba a Centro (61.0 % de su meta) cuando a Lima Centro le falta más: 20.5 M contra 15.1 M |
| D35 | Las agencias se ordenan por los millones que faltan en el mes a la fecha, con 8 a la vista | Por porcentaje, con 12 | El porcentaje pone arriba a las agencias chicas, y 12 filas no se leen junto a las llamadas |
| D36 | «Llamadas del lunes»: los 2 cruces de zona y producto a los que más les faltó, con lo que cambió y sus 12 semanas | Que el lector cruce fotos y zonas | Es la acción que sale de la reunión: a quién llamar y qué preguntar |
| D37 | El titular nombra a quien explica la falta: una zona si tiene la mitad o más, dos si la suman juntas, ninguna si está repartida | Nombrar siempre a la más atrasada | Una falta repartida no tiene un responsable, y nombrar uno manda la llamada equivocada |
| D38 | Cabecera con página, reporte, titular y contexto; un decimal bajo 100 y ninguno desde 100; «vs» en los rótulos | Mostrar el origen y las cifras de control en el reporte | Es información técnica; está en esta spec y en el README |

## 13. Fuentes

Consultadas el 2026-12-11.

- CFPB y FFIEC, [«Public HMDA, LAR Data
  Fields»](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/), campo `action_taken`.
- CFPB, [Regulation C, 12 CFR 1003.4](https://www.consumerfinance.gov/rules-policy/regulations/1003/4/), y su
  interpretación oficial.
- ISO 8601: semana de lunes a domingo y semana 1 con el primer jueves del año. La norma es de pago; la regla se aplica con
  las funciones ISO de DuckDB.
- BCRPData: las series de colocaciones citadas en la
  [spec de Finanzas](../finanzas-banca/spec.md#8-calibración).
