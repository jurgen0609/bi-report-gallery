# Operación de la carga de Producción de mina

La carga lleva los archivos que emite la mina a las 13 tablas de gold, en Databricks Free Edition. El reporte no depende de la
cuenta: lee los Parquet versionados en [`../gold/`](../gold/). Las decisiones están en el
[ADR 0036](../../../docs/adr/0036-mina-por-lecturas-en-databricks.md) y las reglas de los datos, en la
[sección 11 de la spec](../spec.md#11-origen-por-lecturas).

| Pieza | Archivo |
|---|---|
| Bundle, pipeline y job | [databricks.yml](databricks.yml) |
| De bronze a silver y publicación de gold | [fuente/pipeline.py](fuente/pipeline.py) |
| Controles que deciden si se exporta | [fuente/conciliacion.py](fuente/conciliacion.py) |
| Gold, un archivo por tabla | [gold/](gold/) |

## En producción

El pipeline, de los archivos de la mina a las 13 tablas de gold:

![Grafo del pipeline de producción: archivos, bronze, revisión con cuarentena, silver y las 13 tablas de gold, todas en correcto](../qa/prod-pipeline.png)

El linaje de las lecturas en Unity Catalog, desde el archivo hasta la tabla limpia:

![Linaje en Unity Catalog de la tabla lectura: bronze_lectura, lectura_revisada con los catálogos de equipo y turno, y lectura, con sus columnas](../qa/prod-linaje.png)

## Una vez

1. Instalar el [CLI de Databricks](https://docs.databricks.com/aws/en/dev-tools/cli/install) e iniciar sesión:
   `databricks auth login --profile mina`.
2. En un SQL warehouse, crear los catálogos con `CREATE CATALOG mina_dev` y `CREATE CATALOG mina_prod`, y detenerlo al terminar.

## Desplegar y cargar

Desarrollo es el destino por defecto. Producción se despliega con `-t prod`, desde la rama `main`. Desde esta carpeta:

```bash
python -m generadores.mineria    # en la raíz del repo: escribe datos/mineria/origen/
databricks bundle deploy -t prod --profile mina
databricks fs cp -r ../../../datos/mineria/origen dbfs:/Volumes/mina_prod/mineria/origen --profile mina
databricks bundle run carga -t prod --profile mina
```

El job corre tres tareas en orden: el pipeline, la conciliación y la exportación al volumen `salida`.

## Versionar el gold

```bash
databricks fs cp -r dbfs:/Volumes/mina_prod/mineria/salida/gold ../gold --overwrite --profile mina
python -m pytest pruebas/unitarias/test_gold_mineria.py    # en la raíz del repo
```

Si alguna tabla cambió, hay que volver a cuadrar el modelo en Power BI Desktop.

## Un turno que llega tarde o incompleto

Auto Loader lee solo los archivos nuevos. Se suben los que faltan a su carpeta del volumen `origen` y se vuelve a correr
`carga`. De cada mensaje de parada queda la versión con el `Mensaje` más alto, y un archivo repetido no duplica lecturas.

## Cuando la conciliación falla

El job falla en la segunda tarea, no exporta y el gold anterior sigue vigente.

1. Ver qué control no cuadra: `SELECT * FROM mina_prod.mineria.conciliacion`. La columna `Esperado` vacía es un conteo de
   errores, que no frena.
2. `turnos_incompletos`: falta un archivo de lecturas o un mensaje de parada. Se sube y se corre `carga` otra vez.
3. Las cuentas de la cuarentena están en `mina_prod.mineria.cuarentena`, con el motivo de cada fila.
4. Para reprocesar todo desde los archivos: `databricks pipelines start-update <id> --full-refresh --profile mina` y después
   `carga`.

## Cuota

La cuota gratuita no se publica. Antes de subir, la lógica se prueba con las pruebas de Spark del repo. Las cargas van de a
una y, si el pipeline muestra un error, se cancela la corrida con `databricks jobs cancel-run <id>`, porque el pipeline
reintenta solo. Al terminar se detiene el SQL warehouse.
