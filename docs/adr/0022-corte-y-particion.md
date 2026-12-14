# ADR 0022: El corte es el cierre del primer semestre y la prueba se abre una vez

- Estado: aceptada
- Fecha: 2026-12-13
- Tramo: V4 Deserción, M1

## Contexto

El reporte de educación predice quién abandona para que un tutor llame a tiempo. UCI 697 trae 37 columnas de 4,424
alumnos, con las notas de dos semestres y el resultado al final de la duración normal. No trae el año de ingreso. El
modelo necesita un corte que diga qué se sabe al predecir, y una evaluación que no se pueda ajustar mirando el
resultado.

## Decisión

- **Corte al cierre del primer semestre.** Las features son una lista blanca de 26 variables en
  `ml/desercion/variables.py`. Una columna fuera de la lista detiene el entrenamiento.
- **Partición 80/20 estratificada** con la semilla `20261213`. Las filas se ordenan por `id_alumno` antes de partir y
  después de partir, porque `stg_alumno` es una vista sin orden garantizado.
- **Validación cruzada de 5 pliegues** solo sobre el 80 %. La selección, el umbral de entrada y el método de la lista
  quedan fijados ahí.
- **Una corrida sobre la prueba.** La etapa completa exige el código con commit y escribe
  `ml/desercion/registro_prueba.json` con fecha, commit y huella. Una corrida posterior que dé otra huella falla sin
  escribir las salidas.
- **Determinismo.** Las probabilidades se redondean a 4 decimales antes de ordenar y de la huella.
- La lista del reporte es la cohorte de prueba, predicha fuera de muestra.

## Alternativas

- **Partición en el tiempo:** el dataset no trae el año de ingreso. Los indicadores del año distinguen cohortes,
  pero no su orden.
- **Predicciones fuera de pliegue para los 4,424:** mezclan el modelo que se eligió con el que se evaluó.
- **Corte en la matrícula:** sin notas, el tutor tiene mucha menos señal.
- **Lista negra de columnas:** una columna nueva entraría sin que nadie la apruebe.

## Consecuencias

La prueba de fuga (`pruebas/unitarias/test_desercion.py`) exige las 26 variables, escritas aparte del código. El CI
reconstruye el modelo en Linux y compara el manifiesto con el generado en Windows. Cambiar el modelo, sus variables o
sus datos cambia la huella y obliga a decidir qué pasa con una prueba que ya se usó.
