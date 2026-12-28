# ADR 0012: la mina se simula ciclo por ciclo y el corte se calcula en dbt

- Estado: aceptada; el cálculo en dbt lo reemplaza el [ADR 0036](0036-mina-por-lecturas-en-databricks.md)
- Fecha: 2026-12-08

## Contexto

La [spec de Operaciones](../../reportes/operaciones-mineria/spec.md) pide un turno que se pueda repasar hora por hora,
con colas que salgan de la física y una lista de acción exacta en el turno de referencia. No hay una fuente pública
que calibre una mina: los parámetros son supuestos escritos.

## Decisión

Una simulación de eventos discretos recorre cada ciclo de camión. Sus tiempos son décimas de minuto enteras y su azar,
un flujo por turno y camión, así que la misma semilla da los mismos bytes. El generador escribe ciclos, intervalos de
estado y plan; dbt deriva el tiempo por hora, el estado en cada hora de corte y la lista de acción, y DAX solo filtra.

La calibración fija las fallas de camión cada 30 h en promedio y el viaje de inicio de 17 a 22 min. Con esos valores
y 30 semillas, las cifras de la simulación caen en su rango.

Convenciones que la spec no fija o que conviene tener juntas:

- Cambio y limpieza de frente ceden ante cualquier parada. Entre voladura y detención sin causa manda la voladura.
- La limpieza empieza en cualquier minuto del turno; el cambio de frente, entre la hora 2 y la hora 10, así que puede
  terminar pasada la hora 10.
- Un camión que cede el puesto queda en el estado de su parada y, al volver, primero en la cola hasta que lo atienden;
  conserva lo que le faltaba de la carga o de la descarga.
- Para asignar pala se cuentan los camiones en retorno o en cola, salvo los detenidos por falla, mantenimiento, falta
  de operador o sin causa.
- `hecho_ciclo` tiene una fila por ciclo que terminó su carga: sin descarga, 0 toneladas; sin vuelta a una pala,
  `MinutosRetorno` vacío. Lo que termina justo al cierre del turno no cuenta.
- La capacidad nominal queda vacía en las palas.
- El estado de un equipo en un corte es el del intervalo que llega hasta ese instante.
- La regla A3 toma los acarreos que terminan en los 60 minutos anteriores al corte, sin incluir el del corte.
- La regla A4 exige un fin todavía futuro: un evento que termina justo en el corte ya no está por confirmar.

Las cifras de control se calculan dos veces por separado: en Python sobre las tablas finales y en SQL en
`mineria_cifras`. La prueba `cifras_igual_al_manifiesto` exige igualdad sin tolerancia, y las pruebas singulares
comparan las cifras exactas con las fijadas en la spec y las de la simulación con su rango.

## Alternativas

- Escribir las colas y las detenciones a mano: el reporte contaría una historia sin una mina detrás.
- Buscar una semilla que cumpla las cifras: se rompe con cualquier ajuste del generador.
- Un camión detenido que sigue ocupando la pala: en el turno de referencia la bloquea de 13:12 a 15:42, con 10
  camiones en cola y la pala «sin camión».
- Calcular el estado al corte y las reglas en DAX: no se pueden probar ni cuadrar con el generador.

## Consecuencias

Cambiar un parámetro o el orden de los sorteos mueve C5, C11 y C12 y las huellas del gold: aparece en el diff y se
revisa. C1 a C4 salen de parámetros, y C7 a C10, del guion. Con otra semilla, la cola de la regla A2 puede no formarse:
se midió en 99 de 100 semillas.
