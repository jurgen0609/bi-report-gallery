# Seguimiento comercial

**¿Llegamos a la meta de desembolsos de la semana y quién nos dejó atrás?**

*Did we hit the weekly disbursement target, and who fell behind? ISO week vs. prorated monthly target, gap by zone and branch,
Monday call list and peer comparison for a fictional bank.*

Para la reunión del lunes de la gerencia comercial de Plenabank con sus jefes zonales y de agencia. Muestra la semana cerrada vs su
meta, la brecha por zona y agencia, las dos llamadas del lunes, el avance de las solicitudes y a cada ejecutivo vs la mediana de
sus pares.

[![Página 1, Metas de la semana: titular con lo que faltó y en qué zonas, cuatro cifras, fotos de producto, brecha vs meta por zona con las llamadas del lunes y avance de las solicitudes](../../docs/img/comercial-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9), sin cuenta.

## Qué muestra el dato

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
ticket 3.2 % menor. Se lee junto a [Planeamiento financiero](../finanzas-banca/README.md): la morosidad baja y los
desembolsos no llegan.

## Decisiones

- **La meta semanal es una medida.** El plan se fija por mes y la reunión es por semana, así que la medida reparte la meta de cada mes
  entre sus días hábiles ([ADR 0019](../../docs/adr/0019-semana-y-meta-prorrateada.md)).
- **Comercial y Finanzas comparten definiciones.** Cada reporte tiene su modelo, y una prueba compara las tablas comunes para que la
  misma pregunta no tenga dos respuestas ([ADR 0020](../../docs/adr/0020-conformidad-de-los-modelos-de-banca.md)).

## El modelo en imágenes

El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

![Modelo estrella de Seguimiento comercial: tablas y relaciones en la vista de modelo](../../docs/img/modelo/comercial-banca-modelo.png)

**Medidas.** Son 200, ordenadas en carpetas y cada una con su descripción. Dos de ejemplo: `Desembolsos Avance Semana`, vacía si la semana no tiene meta, y `Pares Mediana Monto`, la mediana de los ejecutivos de la misma cartera y zona.

![Árbol del modelo con las carpetas de medidas](../../docs/img/modelo/comercial-banca-medidas-carpetas.png)

![Las dos medidas en DAX, con sus comentarios y su descripción](../../docs/img/modelo/comercial-banca-medidas-dax.png)

**Buenas prácticas.** El Best Practice Analyzer de Tabular Editor deja un solo aviso: medidas a las que ninguna otra medida
llama, que incluye las que leen los visuales. Las excepciones aceptadas están anotadas en el modelo.

![Best Practice Analyzer: una sola regla con avisos, 59 objetos](../../docs/img/modelo/comercial-banca-bpa.png)

## Verificación

El modelo cuadra en [37,820 de 37,820 cifras](qa/cuadre-modelo.json). Más en la
[spec](spec.md), el [diccionario](../../docs/diccionario/banca.md) y la
[prueba en el servicio](qa/servicio.md).

## Archivos

| Ruta | Contenido |
|---|---|
| [`spec.md`](spec.md) | Preguntas de negocio, KPI, definiciones y fuentes |
| `diseno/` | [Wireframe](diseno/wireframe.md), colores y fotos |
| `qa/` | Cuadre del modelo, contraste y [prueba en el enlace público](qa/servicio.md) |

## Fuentes

Usa los mismos datos de banca que [Planeamiento financiero](../finanzas-banca/README.md#fuentes). Los créditos de las fotos están en
[CREDITOS.md](diseno/fotos/CREDITOS.md).
