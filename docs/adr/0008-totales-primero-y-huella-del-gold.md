# ADR 0008: el generador fija los totales y después reparte, y el gold lleva huella

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V1 Finanzas, R2

## Contexto

La spec firma doce cifras de control antes de construir. Simular créditos uno a uno y ajustar parámetros hasta que
las sumas se acerquen no da cifras exactas ni explica por qué cambian.

## Decisión

El generador fija primero los totales de cada mes y producto, derivados de la calibración, y después los reparte
por agencia, ejecutivo, segmento y día con la semilla. El residuo del redondeo va a la celda más grande
(`repartir_a_la_mayor`), así que ningún reparto mueve un total.

Convenciones propias del banco sintético:

- El gasto en provisiones es el cambio del saldo de provisiones más los castigos del mes.
- «Otros ingresos y gastos» es la línea de cierre: lleva cada bloque (enero a setiembre de 2025, el cuarto
  trimestre de 2025, enero a setiembre de 2026 y los del plan) a su utilidad exacta. Una prueba exige que no pase
  del 10 % del margen bruto; hoy el máximo es 6,3 %, en el cuarto trimestre del plan de 2026, que tiene que llegar
  a la utilidad anual planeada.
- El rendimiento planeado de cada producto deja la línea de cierre del plan de enero a setiembre de 2026 junto a la
  real: el puente se explica con tasa, riesgo de crédito, gastos, volumen y mix, no con esa línea. Una prueba exige
  que explique como máximo el 10 % de la brecha.
- El forecast de octubre a diciembre escala el plan con la razón entre real y plan de enero a setiembre en los
  flujos, y con la razón del corte en las metas de saldo.
- El saldo promedio del puente es el promedio simple de los saldos de fin de mes.

Las cifras se calculan dos veces por separado: en Python sobre las tablas finales, y en SQL en `banca_cifras`. La
prueba `cifras_igual_al_manifiesto` exige igualdad sin tolerancia, y una prueba singular por cifra la compara con
el valor firmado.

`construir_datos` escribe además `transformacion/huellas/<carpeta>.json`, con las filas y el sha256 de cada Parquet
del gold. La capa `datos` del gate exige que una reconstrucción deje iguales los manifiestos y las huellas. Los
bytes del gold de banca se comprobaron iguales con 2, 12 y 16 hilos de DuckDB.

## Alternativas

- Simular crédito por crédito y calibrar por aproximación: las cifras salen cercanas, no exactas.
- Repartir el residuo por restos mayores: reparte céntimos entre muchas celdas sin cambiar lo que el reporte
  muestra, con más código.
- Comparar el gold por sus sumas: un cambio que mueve montos entre agencias pasaría sin verse.

## Consecuencias

Cambiar la semilla cambia el reparto y no las cifras C1 a C9. Un cambio del generador, de dbt o de la versión de
DuckDB que mueva el gold aparece en el diff de las huellas y se revisa antes de aceptarlo.
