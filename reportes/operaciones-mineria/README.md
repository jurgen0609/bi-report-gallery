# Producción de mina

**¿Vamos al ritmo del plan del turno?**

*Are we on pace with the shift plan? Actual vs. plan at the cut-off hour, variance by shovel, required rate and alerts by
priority for a fictional open-pit copper mine.*

Para el supervisor de turno de Minera Cuprandes, un tajo abierto de cobre con 4 palas y 24 camiones. Se lee cada hora: cuánto falta
para ir en plan, qué pala lo explica, qué ritmo hace falta para cerrar el turno y qué equipo atender primero. La segunda página
ordena los 28 equipos por desvío y pone las toneladas de cada hora junto a los eventos del turno.

[![Página 1, Turno en curso: titular con lo que falta y la pala que más pierde, toneladas vs plan, variación por pala, avisos por prioridad y camiones produciendo](../../docs/img/operaciones-mineria-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9), sin cuenta.

## Qué muestra el dato

Cifras del turno 30/09 A con corte a las 14:00, datos sintéticos:

| Cifra | Valor |
|---|---|
| Toneladas reales al corte | 42,450 t |
| Plan al corte, vs un plan del turno de 76,800 t | 44,800 t |
| Desvío vs el plan, y lo que pierde la pala P-03 | −2,350 t (−5.2 %) y −1,435 t |
| Ritmo requerido para cerrar en plan, con 5 horas restantes | 6,870 t/h |
| Disponibilidad física y uso de la disponibilidad | 95.8 % y 92.9 % |
| Avisos por prioridad | 4 |

## Decisiones

- **Las colas salen de la simulación.** Cada camión recorre su ciclo y espera si la pala está ocupada. Escribir las colas a mano
  habría dado una historia sin una mina detrás ([ADR 0012](../../docs/adr/0012-mina-por-ciclos-y-corte-en-dbt.md)).
- **Eventos y toneladas van en un mismo eje.** Se ve si una voladura o una detención coincide con horas bajo el plan.
  El reporte no afirma que las causó, porque el dato no lo prueba ([ADR 0030](../../docs/adr/0030-horas-y-eventos-en-un-eje.md)).
- **Los datos llegan como los enviaría la mina.** Una lectura por equipo cada 5 segundos, con errores sembrados, se transforma en
  un pipeline de Databricks con reglas de calidad, cuarentena y conciliación: si algo no cuadra, sigue vigente el gold anterior
  ([ADR 0036](../../docs/adr/0036-mina-por-lecturas-en-databricks.md), [guía de operación](databricks/README.md)).

## El modelo en imágenes

El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

![Modelo estrella de Producción de mina: tablas y relaciones en la vista de modelo](../../docs/img/modelo/operaciones-mineria-modelo.png)

**Medidas.** Son 127, ordenadas en carpetas y cada una con su descripción. Dos de ejemplo: `Ritmo Requerido`, las toneladas por hora que faltan para cumplir el turno, y `Espera Media Última Hora`, la cola en pala contada en segundos.

![Árbol del modelo con las carpetas de medidas](../../docs/img/modelo/operaciones-mineria-medidas-carpetas.png)

![Las dos medidas en DAX, con sus comentarios y su descripción](../../docs/img/modelo/operaciones-mineria-medidas-dax.png)

**Buenas prácticas.** El Best Practice Analyzer de Tabular Editor deja un solo aviso: medidas a las que ninguna otra medida
llama, que incluye las que leen los visuales. Las excepciones aceptadas están anotadas en el modelo.

![Best Practice Analyzer: una sola regla con avisos, 21 objetos](../../docs/img/modelo/operaciones-mineria-bpa.png)

## Verificación

El modelo cuadra en [12,804 de 12,804 cifras](qa/cuadre-modelo.json). Más en la
[spec](spec.md), el [diccionario](../../docs/diccionario/mineria.md) y la
[prueba en el servicio](qa/servicio.md).

## Archivos

| Ruta | Contenido |
|---|---|
| [`databricks/`](databricks/README.md) | Pipeline que carga los datos, y cómo se opera |
| `gold/` | Las tablas que lee el reporte, exportadas de Databricks |
| [`spec.md`](spec.md) | Preguntas de negocio, KPI, definiciones y fuentes |
| `diseno/` | [Wireframe](diseno/wireframe.md), colores |
| `qa/` | Cuadre del modelo, contraste y [prueba en el enlace público](qa/servicio.md) |

## Fuentes

Simulación propia. Las definiciones de tiempo son las de la guía del Global Mining Guidelines Group (GMG), citada en la
[spec](spec.md#13-fuentes).
