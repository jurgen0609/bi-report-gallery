# ADR 0036: la mina llega como lecturas cada 5 segundos y se transforma en Databricks

- Estado: aceptada
- Fecha: 2026-12-27

## Contexto

Producción de mina parte hoy de ciclos y estados que el generador entrega ya resumidos ([ADR 0012](0012-mina-por-ciclos-y-corte-en-dbt.md)):
no hay errores que tratar ni datos que lleguen tarde. Una mina recibe otra cosa: la señal de cada equipo y las paradas que
registra despacho. El reporte está publicado, y sus 12,804 cifras de control no pueden moverse.

Se trabaja en Databricks Free Edition: gratis, solo serverless, con una cuota de uso, un pipeline activo por tipo y el
riesgo de perder la cuenta tras 60 días sin uso.

## Decisión

- El origen son 6,531,840 lecturas, los mensajes de parada y sus ocho errores sembrados, según la
  [sección 11 de la spec](../../reportes/operaciones-mineria/spec.md#11-origen-por-lecturas). La simulación no cambia.
- Un solo pipeline declarativo lleva de bronze a gold. Bronze guarda cada línea como texto, tal como llegó; la
  validación, los estados y los ciclos son funciones de PySpark que se prueban sin Databricks, y gold va en SQL.
- Un job encadena pipeline, conciliación y exportación. Si un control no cuadra o hay un turno incompleto, sigue vigente
  el gold anterior.
- Gold sale como los 13 Parquet de hoy y se versiona. El reporte lee esos archivos y no depende de la cuenta.
- El despliegue es un bundle, a mano y desde `main`. El repo no guarda tokens ni la dirección del workspace.

**El volumen no es la razón.** En la prueba previa, DuckDB reconstruyó los 27 turnos en segundos en una PC: 6.5 millones
de filas no obligan a usar Spark. La razón es lo que rodea a la cifra: carga por hora que solo lee lo nuevo, datos tardíos que
recalculan su turno, calidad declarada junto a cada tabla y linaje por columna.

## Alternativas

- **Seguir con dbt sobre DuckDB.** Alcanza para el volumen. Descartada: la carga por archivo, los tardíos y el linaje
  habría que programarlos aparte, y es lo que este reporte pasa a mostrar.
- **dbt en Databricks.** Descartada: otros tres reportes ya muestran dbt, y Auto Loader y las reglas de calidad quedarían
  fuera.
- **Cuadernos con `MERGE`.** Descartada: es el patrón de Retención en Fabric ([ADR 0031](0031-fabric-pyspark-y-tsql.md)).
- **Que el equipo envíe su estado ya resuelto.** Descartada: no quedaría nada que transformar.
- **Power BI conectado al SQL warehouse.** Descartada: el enlace público necesita import, y la cuenta puede desaparecer.
- **Desplegar desde GitHub Actions.** Descartada: pide guardar una credencial en un repo público.

## Consecuencias

- Este ADR reemplaza la parte de transformación del 0012, cuya simulación sigue vigente. La transformación de dbt de este
  sector se retiró con las 12,804 cifras dando lo mismo, y las pruebas que la cuidaban corren ahora sobre el gold versionado.
- Estados, ciclos y gold se comparan con los actuales fila por fila y con sus tipos, sin tolerancia.
- Las fechas van sin zona horaria de punta a punta: con zona, Power Query las lee como otro tipo.
- Lo propio de Databricks (Auto Loader, AUTO CDC, reglas de calidad, job) solo se comprueba en la cuenta.
- No se publican tiempos de ejecución de Databricks: su política de uso no lo permite.
