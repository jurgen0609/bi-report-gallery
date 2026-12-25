# bi-report-gallery

Reportes de Power BI por área de negocio, cada uno diseñado para su audiencia y construido sobre datos
reproducibles: generador con semilla fija o fuente pública, estrella en DuckDB con dbt y modelo semántico en PBIP.

*Power BI reports by business area, each designed for its audience and built on reproducible data. Written in Spanish.*

Estado: 4 reportes publicados.

## Reportes

| Reporte | Área y sector | Nivel | Audiencia | Enlace |
|---|---|---|---|---|
| [Planeamiento financiero](#planeamiento-financiero) | Finanzas, banca | Estratégico | Gerencia de Finanzas y directorio | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
| [Seguimiento comercial](#seguimiento-comercial) | Comercial, banca | Táctico | Gerencia comercial, jefes zonales y de agencia | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
| [Producción de mina](#producción-de-mina) | Operaciones, minería | Operativo | Supervisor de turno de mina | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
| [Deserción estudiantil](#deserción-estudiantil) | Retención, educación superior | Operativo | Tutor o coordinador de bienestar estudiantil | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Planeamiento financiero

**La pregunta de los 5 segundos:** ¿cumplimos la utilidad del plan? Se responde sin hacer un clic.

Dos páginas de nivel estratégico para la Gerencia de Finanzas y el directorio de Plenabank, un banco ficticio. La
primera explica palanca por palanca por qué la utilidad se apartó del plan, nombra al responsable de cada caída con su
monto y su acción, y proyecta el cierre del año. La segunda abre el estado de resultados y la cartera. Año y Mes eligen
el período, y un clic en la foto de un producto filtra la página.

[![Página 1, Resultados vs plan: titular con el hallazgo, variación de la utilidad neta por palanca con tres lecturas y su acción, cinco indicadores clave y proyección de cierre](docs/img/finanzas-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

Cifras con corte al 30/09/2026, datos sintéticos:

| Cifra | Valor |
|---|---|
| Utilidad neta, enero a setiembre: real | 1,238 M |
| Utilidad neta, enero a setiembre: plan | 1,190 M |
| Brecha contra el plan | +47.6 M (+4.0 %) |
| Proyección de cierre del año, contra un plan anual de 1,620 M | 1,677 M |

**La historia del dato:** el banco gana 47.6 M más de lo planeado, pero sin una mejor tasa iría 79.2 M por debajo.
Detrás hay tres caídas con responsable: a Empresas le faltan 495 M de desembolsos, Consumo provisiona 51.1 M de más y
el personal cuesta 23.4 M de más.

**Decisiones:**

- La cartera es una foto mensual agregada y el patrimonio, un hecho aparte ([ADR 0007](docs/adr/0007-cartera-agregada-y-patrimonio.md)).
- El generador fija los totales y después reparte, y el gold lleva huella ([ADR 0008](docs/adr/0008-totales-primero-y-huella-del-gold.md)).
- El mes de cierre es una tabla desconectada y el modelo se cuadra contra el prototipo ([ADR 0009](docs/adr/0009-mes-de-cierre-y-cuadre-con-el-prototipo.md)).
- Las páginas se dibujan con HTML Content y Deneb en Vega ([ADR 0010](docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)).
- El foco se elige por tamaño, y la frase nombra al responsable y su acción ([ADR 0028](docs/adr/0028-la-accion-lleva-tamano-y-responsable.md)).
- Lo esencial va a la vista; el desglose al reverso de cada lectura es un detalle para el mouse ([ADR 0029](docs/adr/0029-la-explicacion-sigue-al-medio.md)).
- Lo que se publica sale de `main` ([ADR 0011](docs/adr/0011-lo-publicado-sale-de-main.md)).

**Cómo se verificó:** el generador, dbt y DAX calculan las cifras de control por separado y el modelo cuadra en
[3,336 de 3,336 cifras](reportes/finanzas-banca/qa/cuadre-modelo.json); un [gate de calidad](docs/adr/0004-herramientas-y-gate.md) recorre el
repo; y el reporte publicado se probó [en el servicio](reportes/finanzas-banca/qa/servicio.md), con sus tiempos de
carga. Más detalle en la [spec](reportes/finanzas-banca/spec.md) y en el [diccionario de datos](docs/diccionario/banca.md).

*Financial planning for a fictional bank: is net income on plan? A strategic, two-page Power BI report (a plan-to-actual
bridge with an owner and an action for each shortfall, year-end projection, income statement and loan book) on synthetic
data calibrated with public series. The model ties out on 3,336 of 3,336 control figures.*

## Seguimiento comercial

**La pregunta de los 5 segundos:** ¿llegamos a la meta de desembolsos de la semana y quién nos dejó atrás? Se
responde sin hacer un clic.

Dos páginas de nivel táctico para la reunión del lunes de la gerencia comercial de Plenabank, con sus jefes zonales y
de agencia: la semana ISO cerrada vs su meta, la brecha en millones por zona y agencia, las dos llamadas del lunes,
el avance de las solicitudes, los ejecutivos vs la mediana de sus pares y el tiempo de respuesta. Año y Mes eligen
la semana, Zona y Agencia acotan la red, y un clic en la foto de un producto filtra la página.

El reto de modelado: la meta vive al mes, la reunión es por semana y las semanas no respetan el borde del mes. La meta
semanal no se guarda: es una medida que reparte el plan de cada mes por sus días hábiles.

[![Página 1, Metas de la semana: titular con lo que faltó y en qué zonas, cuatro cifras, fotos de producto, brecha vs meta por zona con las llamadas del lunes y avance de las solicitudes](docs/img/comercial-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

Cifras de la semana 39 (21 al 27/09/2026), con corte al 30/09/2026, datos sintéticos:

| Cifra | Valor |
|---|---|
| Desembolsos de la semana, vs una meta de 397 M | 348 M (87.5 %) |
| Lo que faltó para la meta de la semana | 49.9 M |
| Zonas a las que más les faltó: Lima Centro y Centro | 20.5 M y 15.1 M |
| Variación vs la misma semana de 2025 | −7.6 % |
| Setiembre de 2026, vs una meta de 1,749 M | 1,660 M (94.9 %) |
| Tasa de aprobación de las solicitudes de la semana, vs 66.8 % un año antes | 60.1 % |

**La historia del dato:** de enero a setiembre de 2026 la red llega a 93.4 % de su meta por dos causas. En Consumo y
MYPE se aprueba menos (la aprobación baja 7 y 6 puntos) y en Empresas las operaciones son casi las mismas, con un
ticket 3.2 % menor. Se lee junto a [Planeamiento financiero](#planeamiento-financiero): la morosidad baja y los
desembolsos no llegan.

**Decisiones:**

- El embudo de solicitudes se deriva de los desembolsos, que no cambian ([ADR 0018](docs/adr/0018-embudo-derivado-de-los-desembolsos.md)).
- La semana ISO, la meta prorrateada y las selecciones son medidas ([ADR 0019](docs/adr/0019-semana-y-meta-prorrateada.md)).
- Cada reporte usa su modelo y una prueba mantiene conformes las tablas comunes ([ADR 0017](docs/adr/0017-un-modelo-por-reporte.md) y [ADR 0020](docs/adr/0020-conformidad-de-los-modelos-de-banca.md)).
- Los filtros son segmentadores propios con la navegación nativa apagada; la foto del producto filtra desde Deneb ([ADR 0024](docs/adr/0024-tokens-en-capas-y-paleta-por-empresa.md) y [ADR 0025](docs/adr/0025-lo-que-filtra-va-en-deneb.md)).
- Lo que se publica de cada reporte sale de `main` ([ADR 0011](docs/adr/0011-lo-publicado-sale-de-main.md)).

**Cómo se verificó:** el generador, dbt y DAX calculan las cifras de control por separado y el modelo cuadra en
[37,820 de 37,820 cifras](reportes/comercial-banca/qa/cuadre-modelo.json); un [gate de calidad](docs/qa/gate.md)
recorre el repo; y el reporte publicado se probó [en el servicio](reportes/comercial-banca/qa/servicio.md). Más
detalle en la [spec](reportes/comercial-banca/spec.md) y en el [diccionario de datos](docs/diccionario/banca.md).

*Weekly sales tracking for a fictional bank: did we hit the disbursement target, and who fell behind? A tactical,
two-page Power BI report (ISO week vs. prorated monthly target, zone and branch gap to target, Monday call list,
application progress and peer comparison) on synthetic data. The model ties out on 37,820 of 37,820 control figures.*

## Producción de mina

**La pregunta de los 5 segundos:** ¿vamos al ritmo del plan del turno? Se responde sin hacer un clic.

Dos páginas de nivel operativo para el supervisor de turno, en la sala de control de Minera Cuprandes, una minera
ficticia que opera un tajo abierto de cobre con 4 palas y 24 camiones. Se lee cada hora: cuánto falta para ir en plan y
de qué pala es, qué ritmo hace falta para cerrar el turno y qué equipo atender primero. La segunda página ordena los 28
equipos por desvío y muestra las toneladas de cada hora junto a los eventos del turno. El turno y la hora de corte se
eligen en un solo selector.

[![Página 1, Turno en curso: titular con lo que falta y la pala que más pierde, toneladas vs plan, variación por pala, avisos por prioridad y camiones produciendo](docs/img/operaciones-mineria-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

Cifras del turno 30/09 A con corte a las 14:00, datos sintéticos:

| Cifra | Valor |
|---|---|
| Toneladas reales al corte | 42,450 t |
| Plan al corte, vs un plan del turno de 76,800 t | 44,800 t |
| Desvío vs el plan, y lo que pierde la pala P-03 | −2,350 t (−5.2 %) y −1,435 t |
| Ritmo requerido para cerrar en plan, con 5 horas restantes | 6,870 t/h |
| Disponibilidad física y uso de la disponibilidad | 95.8 % y 92.9 % |
| Avisos por prioridad | 4 |

**Decisiones:**

- La mina se simula ciclo por ciclo y el corte se calcula en dbt ([ADR 0012](docs/adr/0012-mina-por-ciclos-y-corte-en-dbt.md)).
- El turno y la hora de corte son una tabla desconectada ([ADR 0013](docs/adr/0013-turno-y-corte-desconectados.md)).
- Lo que da el modelo se redondea por el mismo camino que la celda del prototipo ([ADR 0014](docs/adr/0014-redondeo-del-cuadre.md)).
- El turno y la hora se eligen en un panel propio y la navegación es propia ([ADR 0015](docs/adr/0015-selector-en-panel-y-navegacion-propia.md)).
- Las toneladas por hora y los eventos comparten un solo eje ([ADR 0030](docs/adr/0030-horas-y-eventos-en-un-eje.md)).
- Lo que se publica de cada reporte sale de `main` ([ADR 0011](docs/adr/0011-lo-publicado-sale-de-main.md)).

**Cómo se verificó:** el generador, dbt y DAX calculan las cifras de control por separado y el modelo cuadra en
[12,804 de 12,804 cifras](reportes/operaciones-mineria/qa/cuadre-modelo.json); un [gate de calidad](docs/qa/gate.md)
recorre el repo; y el reporte publicado se probó [en el servicio](reportes/operaciones-mineria/qa/servicio.md). Más
detalle en la [spec](reportes/operaciones-mineria/spec.md) y en el [diccionario de datos](docs/diccionario/mineria.md).

*Shift-level mine production for a fictional open-pit copper mine: are we on pace with the shift plan? An operational,
two-page Power BI report (actual vs. plan at the cut-off hour, variance by shovel, required rate and alerts by priority)
on synthetic fleet data. The model ties out on 12,804 of 12,804 control figures.*

## Deserción estudiantil

**La pregunta de los 5 segundos:** ¿a qué alumnos llamo primero y por qué? Se responde sin hacer un clic.

Dos páginas de nivel operativo para el tutor o coordinador de bienestar estudiantil del Instituto Politécnico Brezania,
una institución ficticia: una lista de 885 alumnos ordenada por riesgo de abandono al cierre del primer semestre, con las
tres razones de cada uno y los 133 que caben en la semana encendidos. La segunda, «Desempeño del modelo», mide cuántos
abandonos encuentra la lista vs una regla simple y vs el azar, y en qué grupos falla. La primera se filtra por carrera,
turno, la foto de cada carrera y el tema de la llamada.

[![Página 1, Lista de acción: titular con a cuántos llamar, un punto por alumno, carreras con foto, temas de la llamada y lista de alumnos con sus razones](docs/img/desercion-educacion-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

Cifras del cierre del primer semestre, sobre 885 alumnos de prueba, datos públicos anonimizados (UCI 697, de una
institución de Portugal):

| Cifra | Valor |
|---|---|
| Alumnos a llamar esta semana, con una capacidad del 15 % | 133 de 885 |
| Alumnos de la lista con pocas unidades aprobadas | 124 |
| Abandonos que encuentra la lista con 133 llamadas, vs una regla simple de dos condiciones | 126 de 284, vs 115 |
| Abandonos que el modelo espera entre los 133 | 129 |
| Precisión de la lista (PR-AUC) y error de la probabilidad (Brier) en la prueba | 0.8498 y 0.1078 |

**La historia del dato:** la ventaja del modelo sobre la regla es de 6.2 puntos en validación y de 3.9 en la prueba,
bajo el umbral de 5 que se fijó antes de abrirla. El reporte lo dice: la lista sale del modelo porque así se decidió con
la validación, y la página 2 muestra que la ventaja es real pero de tamaño incierto. Lo que el tutor puede conversar
(estudios, pagos) va aparte de lo que solo es contexto, y el desempeño por grupo se publica para todos.

**Decisiones:**

- La prueba se abre una vez y el corte es el cierre del primer semestre ([ADR 0022](docs/adr/0022-corte-y-particion.md)).
- El modelo carga solo la cohorte de prueba y cuadra sus 138 cifras con Python ([ADR 0023](docs/adr/0023-modelo-de-desercion.md)).
- Cada reporte usa su modelo ([ADR 0017](docs/adr/0017-un-modelo-por-reporte.md)) y su paleta ([ADR 0024](docs/adr/0024-tokens-en-capas-y-paleta-por-empresa.md)).
- Lo que filtra va en Deneb, y el restablecer es un marcador que declara ocultos los paneles ([ADR 0025](docs/adr/0025-lo-que-filtra-va-en-deneb.md)).
- Un solo plano y un riel compacto, con ícono y nombre de cada página ([ADR 0027](docs/adr/0027-superficie-plana-y-riel-compacto.md)).
- Lo que se publica de cada reporte sale de `main` ([ADR 0011](docs/adr/0011-lo-publicado-sale-de-main.md)).

**Cómo se verificó:** Python, dbt y DAX calculan las cifras de control por separado y el modelo cuadra en
[9,746 de 9,746 cifras](reportes/desercion-educacion/qa/cuadre-modelo.json); la [ficha del modelo](ml/desercion/model_card.md)
documenta su uso y sus límites; un [gate de calidad](docs/qa/gate.md) recorre el repo; y el reporte publicado se probó
[en el servicio](reportes/desercion-educacion/qa/servicio.md), con sus tiempos de carga. Más detalle en la
[spec](reportes/desercion-educacion/spec.md) y en el [diccionario de datos](docs/diccionario/educacion.md).

*Dropout-risk call list for a fictional polytechnic institute: who should a tutor call first, and why? An operational,
two-page Power BI report (a ranked list of 885 students with three reasons each, plus how well the model performs) on
public anonymised data (UCI 697). The list finds 126 of 284 dropouts within 133 calls, against 115 for a simple rule.
The model ties out on 9,746 of 9,746 control figures.*

## Estructura

| Carpeta | Contenido |
|---|---|
| `generadores/` | Datos sintéticos deterministas, con su manifiesto de huellas y cifras de control |
| `transformacion/` | Proyecto de dbt sobre DuckDB, que escribe el gold en Parquet |
| `diseno/` | Capas de tokens ([ADR 0024](docs/adr/0024-tokens-en-capas-y-paleta-por-empresa.md)): base, nivel (estratégico, táctico y operativo) con su chrome de muestra, y marca de cada empresa |
| `reportes/<reporte>/` | PBIP, diseño y evidencia de calidad de cada reporte |
| `reportes/cero-<nivel>/` | Plantilla de arranque de cada nivel y prueba de humo del gate, no un reporte de la vitrina ([ADR 0006](docs/adr/0006-pbip-cero-por-nivel.md)) |
| `herramientas/` | Gate de calidad, composición de tokens, contraste, tema, cuadre del modelo, huella de cifras y esquemas del PBIP |
| `docs/adr/` | [Decisiones de arquitectura](docs/adr/README.md) |
| `docs/diccionario/` | Diccionarios del gold de [banca](docs/diccionario/banca.md), de [minería](docs/diccionario/mineria.md) y de [educación](docs/diccionario/educacion.md) |

## Desarrollo

```bash
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install --group desarrollo -c restricciones.txt
.venv/Scripts/python -m herramientas.construir_datos
.venv/Scripts/python -m herramientas.gate_qa
```

El CI corre las capas rápidas del gate en cada pull request y todas con la etiqueta `pase-a-prod`
([ADR 0005](docs/adr/0005-ci-por-niveles.md)).

## Abrir un reporte en Power BI Desktop

Cada modelo lee los Parquet del gold que genera `construir_datos`. La carpeta va en el parámetro `CarpetaGold`,
que trae la ruta de la máquina del autor: antes de actualizar, cambiarla en Power BI Desktop, en Transformar datos,
Editar parámetros, por la carpeta del clon (en los reportes cero, `<clon>\gold\muestra`).

## Fuentes

El banco sintético Plenabank (`generadores/banca/`) se calibra con series del agregado «Empresas Bancarias» de
BCRPData. Fuente: BCRP. Cada serie, con su código, período, valor y URL, está en
[calibracion.toml](generadores/banca/calibracion.toml). No se versiona ningún archivo de la fuente.

Las 4 fotos de producto de Planeamiento financiero tienen licencia CC BY 2.0 o CC0; sus autores y orígenes están en
[CREDITOS.md](reportes/finanzas-banca/diseno/fotos/CREDITOS.md).

La mina sintética Minera Cuprandes (`generadores/mineria/`) no tiene fuente externa: es una simulación de flota con
semilla fija. Las definiciones de tiempo (disponibilidad, uso y eficiencia) siguen la guía del Global Mining Guidelines
Group (GMG), «Marco normalizado de clasificación del tiempo para equipos móviles en la minería a cielo abierto» (2020),
citada con su enlace en la [sección 14 de la spec](reportes/operaciones-mineria/spec.md#14-fuentes-consultadas-el-2026-12-08).

Los alumnos del Instituto Politécnico Brezania (`generadores/educacion/`) vienen de «Predict Students' Dropout and
Academic Success» (UCI 697, de una institución de educación superior de Portugal), con licencia CC BY 4.0. El archivo se
descarga con su sha256 y no se versiona; el nombre de la institución, su marca y las fotos son propios de la vitrina.
Las citas y los créditos están en la [sección 13 de la spec](reportes/desercion-educacion/spec.md#13-fuentes-consultadas-el-2026-12-13).

## Licencia

Código con licencia [MIT](LICENSE). Los datos sintéticos no describen a ninguna empresa ni persona real.
