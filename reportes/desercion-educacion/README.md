# Deserción estudiantil

**¿A qué alumnos llamo primero y por qué?**

*Which students should a tutor call first, and why? A ranked list of 885 students with three reasons each, plus how well the
model performs, on public anonymised data (UCI 697).*

Para el tutor o coordinador de bienestar del Instituto Politécnico Brezania. Ordena a 885 alumnos por riesgo de abandono al cierre
del primer semestre, con tres razones por alumno, y marca a los 133 que se pueden llamar en la semana. La segunda página mide
cuántos abandonos encuentra la lista vs una regla simple y vs el azar, y en qué grupos falla.

[![Página 1, Lista de acción: titular con a cuántos llamar, un punto por alumno, carreras con foto, temas de la llamada y lista de alumnos con sus razones](../../docs/img/desercion-educacion-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9), sin cuenta.

## Qué muestra el dato

Cifras del cierre del primer semestre, sobre 885 alumnos de prueba, datos públicos anonimizados (UCI 697, de una
institución de Portugal):

| Cifra | Valor |
|---|---|
| Alumnos a llamar esta semana, con una capacidad del 15 % | 133 de 885 |
| Alumnos de la lista con pocas unidades aprobadas | 124 |
| Abandonos que encuentra la lista con 133 llamadas, vs una regla simple de dos condiciones | 126 de 284, vs 115 |
| Abandonos que el modelo espera entre los 133 | 129 |
| Precisión de la lista (PR-AUC) y error de la probabilidad (Brier) en la prueba | 0.8498 y 0.1078 |

**La historia del dato:** la ventaja del modelo sobre la regla es de 6.2 puntos en validación y de 3.9 en la prueba, bajo el
umbral de 5 que se fijó antes de abrirla. El modelo se eligió con la validación, y la página 2 muestra que su ventaja es real pero
de tamaño incierto.

## Decisiones

- **La evaluación se hizo una sola vez.** El modelo se eligió con validación cruzada y la prueba se abrió al final, para no ajustarlo
  mirando el resultado ([ADR 0022](../../docs/adr/0022-corte-y-particion.md)).
- **Lo que el tutor puede conversar va aparte.** Los estudios y los pagos se separan de lo que solo es contexto, y el desempeño del
  modelo se publica para todos los grupos.

## El modelo en imágenes

El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

![Modelo estrella de Deserción estudiantil: tablas y relaciones en la vista de modelo](../../docs/img/modelo/desercion-educacion-modelo.png)

**Medidas.** Son 129, ordenadas en carpetas y cada una con su descripción. Dos de ejemplo: `Razón Alumnos`, cuántos alumnos a llamar tienen cada razón, y `Cifra Abandono Esperado`, la suma de sus probabilidades.

![Árbol del modelo con las carpetas de medidas](../../docs/img/modelo/desercion-educacion-medidas-carpetas.png)

![Las dos medidas en DAX, con sus comentarios y su descripción](../../docs/img/modelo/desercion-educacion-medidas-dax.png)

**Buenas prácticas.** El Best Practice Analyzer de Tabular Editor deja un solo aviso: medidas a las que ninguna otra medida
llama, que incluye las que leen los visuales. Las excepciones aceptadas están anotadas en el modelo.

![Best Practice Analyzer: una sola regla con avisos, 32 objetos](../../docs/img/modelo/desercion-educacion-bpa.png)

## Verificación

El modelo cuadra en [9,746 de 9,746 cifras](qa/cuadre-modelo.json). Más en la
[spec](spec.md), la [ficha del modelo](../../ml/desercion/model_card.md), con su uso y sus límites, el
[diccionario](../../docs/diccionario/educacion.md) y la [prueba en el servicio](qa/servicio.md).

## Archivos

| Ruta | Contenido |
|---|---|
| [`../../ml/desercion/`](../../ml/desercion/model_card.md) | Modelo de riesgo y su ficha, con uso y límites |
| [`spec.md`](spec.md) | Preguntas de negocio, KPI, definiciones y fuentes |
| `diseno/` | [Wireframe](diseno/wireframe.md), colores y fotos |
| `qa/` | Cuadre del modelo, contraste y [prueba en el enlace público](qa/servicio.md) |

## Fuentes

«Predict Students' Dropout and Academic Success» (UCI 697), con licencia CC BY 4.0. El archivo se descarga y no se versiona. Citas y
créditos en la [spec](spec.md#13-fuentes-consultadas-el-2026-12-13).
