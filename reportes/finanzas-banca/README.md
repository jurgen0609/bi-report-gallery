# Planeamiento financiero

**¿Cumplimos la utilidad del plan?**

*Is net income on plan? A plan-to-actual bridge with an owner and an action for each shortfall, year-end projection, income
statement and loan book for a fictional bank.*

Para la Gerencia de Finanzas y el directorio de Plenabank, un banco. La primera página explica por qué la utilidad se apartó del
plan, nombra al responsable de cada caída con su monto y su acción, y proyecta el cierre del año. La segunda abre el estado de
resultados y la cartera.

[![Página 1, Resultados vs plan: titular con el hallazgo, variación de la utilidad neta por palanca con tres lecturas y su acción, cinco indicadores clave y proyección de cierre](../../docs/img/finanzas-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9), sin cuenta.

## Qué muestra el dato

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

## Decisiones

- **El foco va al monto, no al peor porcentaje.** MYPE era el producto más lejos del plan en morosidad, pero Consumo explicaba
  51.1 de los 60.1 M que restaba el riesgo de crédito. Ordenar por porcentaje mandaba a la persona equivocada
  ([ADR 0028](../../docs/adr/0028-la-accion-lleva-tamano-y-responsable.md)).
- **La cartera es una foto mensual agregada.** El detalle por crédito serían unos 30 millones de filas y ninguna pregunta del
  directorio lo necesita ([ADR 0007](../../docs/adr/0007-cartera-agregada-y-patrimonio.md)).

## El modelo en imágenes

El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

![Modelo estrella de Planeamiento financiero: tablas y relaciones en la vista de modelo](../../docs/img/modelo/finanzas-banca-modelo.png)

**Medidas.** Son 192, ordenadas en carpetas y cada una con su descripción. Dos de ejemplo: `ROE Real`, con el patrimonio promedio desde diciembre, y `Utilidad Plan Prorrateada`, el plan del mes repartido por días hábiles.

![Árbol del modelo con las carpetas de medidas](../../docs/img/modelo/finanzas-banca-medidas-carpetas.png)

![Las dos medidas en DAX, con sus comentarios y su descripción](../../docs/img/modelo/finanzas-banca-medidas-dax.png)

**Buenas prácticas.** El Best Practice Analyzer de Tabular Editor deja un solo aviso: medidas a las que ninguna otra medida
llama, que incluye las que leen los visuales. Las excepciones aceptadas están anotadas en el modelo.

![Best Practice Analyzer: una sola regla con avisos, 42 objetos](../../docs/img/modelo/finanzas-banca-bpa.png)

## Verificación

El modelo cuadra en [3,336 de 3,336 cifras](qa/cuadre-modelo.json). Más en la
[spec](spec.md), el [diccionario](../../docs/diccionario/banca.md) y la
[prueba en el servicio](qa/servicio.md).

## Archivos

| Ruta | Contenido |
|---|---|
| [`spec.md`](spec.md) | Preguntas de negocio, KPI, definiciones y fuentes |
| `diseno/` | [Wireframe](diseno/wireframe.md), colores y fotos |
| `qa/` | Cuadre del modelo, contraste y [prueba en el enlace público](qa/servicio.md) |

## Fuentes

Los datos se calibran con series del agregado «Empresas Bancarias» de BCRPData (fuente: BCRP). Cada serie está en
[calibracion.toml](../../generadores/banca/calibracion.toml). Las 4 fotos de producto tienen licencia CC BY 2.0 o CC0, con sus
autores en [CREDITOS.md](diseno/fotos/CREDITOS.md).
