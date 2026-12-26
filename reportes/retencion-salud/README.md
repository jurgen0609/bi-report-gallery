# Retención de enfermería, Hospital Arvenia

Carga mensual en Microsoft Fabric de la rotación del personal de enfermería de un hospital ficticio, con datos
sintéticos. El reporte de Power BI todavía no está construido: aquí está la ingeniería de datos que lo alimenta.

*Monthly Microsoft Fabric load for nursing staff retention at a fictional hospital, on synthetic data. The Power BI
report is not built yet.*

## Flujo

`sqldb_origen` (base SQL) → bronze y silver (Lakehouse, PySpark) → gold (Warehouse, T-SQL) → Parquet en `gold/`

| Carpeta | Contenido |
|---|---|
| `fabric/` | Los cuadernos y el pipeline `pl_carga_mensual` |
| `sql/` | Gold, su carga con las conciliaciones R9 y R10, y el registro de corridas |
| `gold/` | Las 11 tablas exportadas, que quedan cuando vence la capacidad de prueba |
| `diseno/` | El diseño firmado y su prototipo |

El porqué de PySpark y T-SQL está en el [ADR 0031](../../docs/adr/0031-fabric-pyspark-y-tsql.md), y las reglas de
calidad y las cifras de control, en la [spec](spec.md).

## Cargar un mes

1. En el Warehouse, una sola vez: `sql/01_esquema_gold.sql`, `02_cargar_gold.sql` y `03_registro_corridas.sql`.
2. Ejecutar `pl_carga_mensual` con `fecha_carga` (fin de mes, `AAAA-MM-DD`; vacío es el mes anterior),
   `servidor_origen` (sin `,1433`) y `base_origen`, de las cadenas de conexión de la base SQL.
3. Revisar `control.corrida`: una fila por corrida, `correcta` o `fallida`, con lo que quedó publicado.

El pipeline no tiene programación: los datos terminan en setiembre de 2026. Los archivos de `fabric/` van sin los ids
del área de trabajo, que se completan al importarlos.

Si una corrida falla, sigue publicado lo anterior. Se corrige el origen y se vuelve a correr el mes dañado: recargarlo
lo reemplaza, y gold se publica siempre hasta el último cierre cargado.

## Probado en Fabric el 2026-12-26

| Prueba | Resultado |
|---|---|
| Recargar un mes ya cargado | 1,239 movimientos y 907 personas al corte, igual que antes |
| Falla a mitad de carga: `IdGrupo` vacío en un cierre de bronze | Silver se detiene por R2 (80 de 1,474), gold no cambia y la corrida queda `fallida` |
| Recuperación: recargar ese mes, agosto de 2026 | Corrida `correcta`, mismos totales y gold sigue hasta setiembre |
| Errores sembrados en el origen | 81 hallazgos |

## Consumo por carga

Una carga de un mes en la capacidad de prueba (F64), medida en el pipeline:

| Actividad | Duración |
|---|---|
| Cargar bronze | 1 min 31 s |
| Calcular silver | 2 min 51 s |
| Cargar gold | 17 s |
| Registrar la corrida | 5 s |

Los dos cuadernos abren cada uno su sesión de Spark. No se midieron las unidades de capacidad (CU): las da la
aplicación Capacity Metrics, que no está instalada.

## Pruebas sin Fabric

Necesitan Docker: los cuadernos corren con las versiones de Spark y Delta del Runtime 2.0, y el T-SQL, en SQL Server
con la intercalación del Warehouse. El CI las corre en cada pull request.

```bash
PRUEBA_SQL=1 python -m pytest pruebas/sql
docker build -f herramientas/spark/Dockerfile -t vitrina-spark .
docker run --rm -v "<raíz del repo>:/repo" vitrina-spark
```
