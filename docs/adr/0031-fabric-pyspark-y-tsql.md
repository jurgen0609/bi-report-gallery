# ADR 0031: Retención transforma en Fabric, con PySpark hasta silver y T-SQL en gold

- Estado: aceptada
- Fecha: 2026-12-26
- Tramo: V5 Retención, bloque 4

## Contexto

El resto de la vitrina transforma con dbt sobre DuckDB ([ADR 0003](0003-dbt-sobre-duckdb.md)). Retención existe además
para mostrar ingeniería de datos en Microsoft Fabric, de punta a punta y sin pagar: se construye con la capacidad de
prueba, que dura 60 días. Límites leídos al empezar el bloque: el Warehouse no admite `nvarchar`, `tinyint` ni
`SET XACT_ABORT`, sus restricciones son `NOT ENFORCED`, y la prueba permite 3 bases SQL.

## Decisión

- El origen es una base SQL de Fabric que guarda solo el estado actual, como un sistema de recursos humanos.
- Bronze y silver van en el Lakehouse con PySpark. Las reglas de calidad son funciones de un cuaderno
  (`nb_reglas_calidad`) que se prueban fuera de Fabric con las mismas versiones de Spark y Delta de su Runtime 2.0.
- Gold va en el Warehouse con un procedimiento de T-SQL, `gold.CargarGold`, en una sola transacción: si R9 o R10 no
  concilian, sigue publicado lo anterior.
- Un pipeline de Data Factory corre el mes pedido y registra cada corrida en `control.corrida`.
- Gold se exporta a Parquet y se versiona. El reporte público lee esos archivos y no depende de la capacidad.

## Alternativas

- **dbt sobre DuckDB, como los otros reportes.** Descartada: serían 2 versiones de la misma lógica, o ninguna corriendo
  en Fabric.
- **Gold también en PySpark sobre el Lakehouse.** Descartada: las 11 tablas de gold se publican juntas, y en el
  Warehouse una transacción las cubre a todas.
- **Todo en T-SQL.** Descartada: R5 compara cada contrato con los ya aceptados en orden, y eso se lee y se prueba mejor
  en Python.

## Consecuencias

- La lógica de silver tiene una referencia en Python (`generadores/salud/calidad.py`), y las dos tienen que dar las
  mismas filas.
- Las pruebas de `pruebas/spark` y `pruebas/sql` usan Docker: cubren los cuadernos y el T-SQL sin capacidad de Fabric.
- Lo propio de Fabric (la conexión al origen, el pipeline y los nombres entre lakehouse y warehouse) solo se comprueba
  en el área de trabajo.
- Al vencer la prueba no se puede volver a cargar en Fabric. El código, sus pruebas y el gold exportado quedan.
