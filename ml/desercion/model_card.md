# Model card: riesgo de abandono al cierre del primer semestre

**Summary (EN).** Logistic regression that ranks students by dropout risk at the end of their first semester, so a
tutor can call the 15 % at highest risk. Trained on public data (UCI 697). On the held-out test set it found 126 of
284 dropouts within 133 calls; a two-condition rule found 115. The 3.88 point advantage is smaller than the 5 point
entry threshold, which was applied to cross-validation (6.16 points) before the test set was opened.

Modelo del reporte de la institución ficticia **Instituto Politécnico Brezania**. La estructura sigue a Mitchell et
al. (2019). Las reglas que lo gobiernan están en la [spec](../../reportes/desercion-educacion/spec.md) y se fijaron
antes de entrenar.

## El modelo

| Aspecto | Valor |
|---|---|
| Tipo | Regresión logística con regularización L2 (`C=1.0`, `max_iter=1000`), scikit-learn 1.9.1 |
| Preparación | One-hot en las 7 nominales, con las categorías de menos de 20 alumnos juntas; el resto estandarizado |
| Entrenamiento | 3,539 alumnos (1,137 abandonos) |
| Prueba | 885 alumnos (284 abandonos), abierta una vez |
| Semilla | `20261213` ([ADR 0022](../../docs/adr/0022-corte-y-particion.md)) |
| Corrida registrada | 2026-12-13, commit `6ac2d24`, huella en [`registro_prueba.json`](registro_prueba.json) |

## Uso previsto

- **Para qué:** ordenar a quién llama primero un tutor, dentro de una capacidad de 133 llamadas sobre 885 alumnos.
- **Para qué no:** admisión, becas, sanciones ni ninguna decisión que quite algo a un alumno. Una probabilidad alta
  dice a quién ofrecer ayuda.
- **No es causal:** las razones describen qué pesa en el puntaje, no qué intervención evita el abandono.

## Datos

Realinho, V., Vieira Martins, M., Machado, J., y Baptista, L. (2021). *Predict Students' Dropout and Academic
Success* [dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89. Licencia CC BY 4.0.

Son alumnos reales y anónimos de un politécnico de Portugal que ingresaron entre 2008/09 y 2018/19. La institución
está renombrada y cada alumno lleva un id sintético. **Abandona** es la clase `Dropout`; `Enrolled` (sigue
matriculado al final de la duración normal) cuenta como no abandono.

### Variables

Entran 26, conocidas al cierre del primer semestre. Quedan fuera:

- Las 6 del segundo semestre: serían mirar el futuro.
- Género, nacionalidad, internacional y estado civil: el tutor no actúa sobre ellas. Se usan solo para medir el
  desempeño por grupo.

**Supuesto.** UCI no dice cuándo se miden `deudor`, `pension_al_dia` y `becario`. Entran como conocidas al corte, y
el modelo sin ellas se publica como prueba de sensibilidad. La regla simple también usa la pensión.

Los indicadores del año (desempleo, inflación y PIB) se leen como los del año de ingreso. UCI no define las unidades
«credited» ni «without evaluations» del primer semestre: se usan como vienen.

## Cómo se evaluó

1. Partición 80/20 estratificada, con las filas ordenadas por id.
2. Validación cruzada de 5 pliegues sobre el 80 %. La logística se compara con un gradient boosting de fábrica y
   gana si queda a 0.02 o menos de PR-AUC.
3. El modelo entra al reporte si supera a la regla por 5 puntos o más de recall en validación.
4. Una sola corrida sobre la prueba.

**Líneas base.** La **regla** marca a quien aprobó menos de la mitad de las unidades inscritas o no tiene la pensión
al día. El **azar** es el valor esperado de un sorteo.

**Métricas.** PR-AUC (average precision), recall y precisión entre los alumnos que caben en la capacidad (15 %) y
Brier. Con un 32 % de abandono, el recall máximo posible al 15 % es cerca de 0.47.

## Resultados

### Validación cruzada (media de 5 pliegues)

| Método | PR-AUC | Recall | Precisión | Brier |
|---|---|---|---|---|
| Azar | 0.3213 | 0.1511 | 0.3213 | 0.2180 |
| Regla | 0.7410 | 0.3861 | 0.8205 | no aplica |
| **Logística** | **0.8602** | **0.4477** | **0.9514** | **0.1050** |
| Boosting | 0.8504 | 0.4468 | 0.9496 | 0.1094 |
| Logística sin las 3 ambiguas | 0.8227 | 0.4345 | 0.9234 | 0.1213 |

El boosting no supera a la logística en PR-AUC, así que la lista sale de la logística.

### Prueba (885 alumnos)

| Método | PR-AUC | Recall | Precisión | Brier |
|---|---|---|---|---|
| Azar | 0.3209 | 0.1503 | 0.3209 | 0.2179 |
| Regla | 0.7603 | 0.4049 | 0.8647 | no aplica |
| **Logística** | **0.8498** | **0.4437** | **0.9474** | **0.1078** |
| Logística sin las 3 ambiguas | 0.7952 | 0.4225 | 0.9023 | 0.1243 |

El boosting no se mide en la prueba.

### Ventaja sobre la regla

| Muestra | Ventaja en recall | Abandonos entre 133 llamadas |
|---|---|---|
| Validación | 6.16 puntos | no aplica |
| Prueba | 3.88 puntos | 126 con el modelo, 115 con la regla |

**En la prueba la ventaja queda por debajo del umbral de 5 puntos.** El método de la lista se fijó con la validación,
antes de abrir la prueba, y por eso no cambia. La lectura honesta es que el modelo ordena mejor que la regla, con una
ventaja de tamaño incierto: 11 abandonos más en esta cohorte. Al contactar el 30 %, modelo y regla casi empatan (206
y 204 abandonos hallados).

La página 1 del reporte da esta cifra de la prueba, 126 contra 115, y la de validación en texto menor (D34).

El modelo espera 128.8 abandonos entre los 133 de la lista, y hubo 126.

### Calibración por decil

| Decil | Alumnos | Probabilidad media | Tasa real |
|---|---|---|---|
| 1 | 89 | 0.0136 | 0.0112 |
| 2 | 89 | 0.0299 | 0.0562 |
| 3 | 89 | 0.0461 | 0.0562 |
| 4 | 89 | 0.0677 | 0.0562 |
| 5 | 89 | 0.1129 | 0.0899 |
| 6 | 88 | 0.1917 | 0.1932 |
| 7 | 88 | 0.3447 | 0.4432 |
| 8 | 88 | 0.5982 | 0.5000 |
| 9 | 88 | 0.8845 | 0.8409 |
| 10 | 88 | 0.9874 | 0.9773 |

Las probabilidades se cumplen bien en los extremos. En los deciles 7 y 8 se apartan cerca de 10 puntos, en sentidos
opuestos: el 7 tuvo más abandonos que los dichos y el 8, menos. Con 88 alumnos por decil, el error estándar de una
tasa cercana a 0.35 o a 0.60 es de unos 5 puntos, así que cada desvío es de 1.9 errores estándar; el resto de los
deciles queda por debajo de 1.5. Es lo esperable por azar con este tamaño, no un sesgo que corregir. No se recalibra
(D37): cambiaría las probabilidades después de abrir la prueba.

### Desempeño por grupo

| Rasgo | Grupo | Alumnos | Abandonos | Alumnos en la capacidad | Recall | Brier |
|---|---|---|---|---|---|---|
| Género | mujer | 549 | 142 | 70 | 0.4648 | 0.0987 |
| Género | hombre | 336 | 142 | 63 | 0.4225 | 0.1228 |
| Nacionalidad | portuguesa | 863 | 278 | 131 | 0.4460 | 0.1077 |
| Nacionalidad | otra (grupo chico) | 22 | 6 | 2 | 0.3333 | 0.1137 |
| Internacional | no | 863 | 278 | 131 | 0.4460 | 0.1077 |
| Internacional | sí (grupo chico) | 22 | 6 | 2 | 0.3333 | 0.1137 |
| Estado civil | soltero | 783 | 234 | 102 | 0.4145 | 0.1024 |
| Estado civil | otro | 102 | 50 | 31 | 0.5800 | 0.1498 |
| Edad al ingresar | 19 o menos | 368 | 70 | 20 | 0.2571 | 0.1058 |
| Edad al ingresar | 20 a 24 | 283 | 81 | 28 | 0.3457 | 0.0957 |
| Edad al ingresar | 25 o más | 234 | 133 | 85 | 0.6015 | 0.1256 |
| Beca | no | 665 | 268 | 129 | 0.4590 | 0.1244 |
| Beca | sí | 220 | 16 | 4 | 0.1875 | 0.0578 |

Un grupo con menos de 30 alumnos en la prueba no permite concluir.

**La lista encuentra peor los abandonos de quienes tienen beca (3 de 16) y de quienes ingresaron con 19 años o menos
(18 de 70).** La capacidad es una sola para todos y va a las probabilidades más altas, que se concentran en los
grupos con más abandono:

| Grupo | Tasa de abandono en la prueba | Comparado con |
|---|---|---|
| Con beca | 7.3 % (16 de 220) | 40.3 % sin beca (268 de 665) |
| 19 años o menos | 19.0 % (70 de 368) | 56.8 % con 25 o más (133 de 234) |

Un abandono de un grupo con poco abandono queda, por lo general, con una probabilidad menor que la de un alumno de
un grupo con mucho, y entra menos a los 133. Los becarios son pocos abandonos, así que su cifra es inestable. El
modelo y la capacidad no se cambian (D37). Si la institución quiere cubrir a estos grupos, es una decisión suya, por
ejemplo con una capacidad reservada.

## Razones por alumno y pesos

Cada razón es el coeficiente por el desvío del alumno respecto de la media del entrenamiento, sumado por variable.
Quedan hasta 3 razones positivas. En los 133 de la lista, las más frecuentes son las unidades aprobadas (124
alumnos), la pensión (80), la carrera (44), el desempleo del año de ingreso (31) y el modo de postulación (26).

**Atendibles y de contexto (D36).** Cada razón dice si el tutor puede atenderla en una llamada. Son atendibles 11
variables: las 6 académicas del 1er semestre, la pensión, la deuda, la beca, el registro como desplazado y las
necesidades especiales. Las otras 15 son contexto: describen al alumno (carrera, edad, padres, cómo ingresó, el año
de ingreso), pero no se cambian. Se muestran igual, en el orden del modelo, porque esconderlas ocultaría qué mueve
el puntaje. En los 133 de la lista, 240 de 399 razones son atendibles y 118 alumnos tienen al menos una de contexto.

**Pesos (D35).** El peso de una variable (`hecho_peso`) es la desviación estándar de su aporte en el entrenamiento:
cuánto mueve el puntaje de un alumno a otro. En una variable estandarizada coincide con el valor absoluto de su
coeficiente; en una nominal no crece con el número de categorías, como pasaría al sumar sus coeficientes (con esa
suma, la carrera salía primera con 9.09). Los 10 mayores del modelo completo:

| Variable | Peso |
|---|---|
| Unidades aprobadas del 1er semestre | 2.6346 |
| Unidades inscritas del 1er semestre | 1.0418 |
| Pensión al día | 0.8586 |
| Unidades acreditadas del 1er semestre | 0.7758 |
| Carrera | 0.5573 |
| Desempleo del año de ingreso | 0.4657 |
| Ocupación del padre | 0.3885 |
| Modo de postulación | 0.3266 |
| Escolaridad de la madre | 0.3254 |
| Ocupación de la madre | 0.2965 |

Las inscritas pesan en sentido contrario a las aprobadas: a igual número de aprobadas, inscribir más sube el
riesgo. El peso describe al modelo, no una causa.

## Limitaciones

- La partición es al azar, no en el tiempo: UCI no trae el año de ingreso. No se sabe cómo se comporta el modelo en
  una cohorte futura.
- Es una sola institución, con datos de hasta 2018/19.
- El dataset no trae qué hizo el tutor ni si la llamada funcionó.
- La prueba ya se usó. Un reentrenamiento deja de tener una prueba intacta y esta ficha tiene que decirlo.

## Reproducir

```bash
python -m herramientas.construir_datos
```

Genera los datos, corre el modelo y compara la huella de las predicciones con la registrada. Una huella distinta
detiene la construcción. Las cifras de control quedan en [`manifiesto.json`](manifiesto.json).
