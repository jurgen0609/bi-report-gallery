# Retención de enfermería, Hospital Arvenia

Carga mensual en Microsoft Fabric de la rotación del personal de enfermería de un hospital ficticio, con datos
sintéticos, y su modelo de Power BI con seguridad por servicio. Las páginas del reporte todavía no están construidas.

*Monthly Microsoft Fabric load for nursing staff retention at a fictional hospital, on synthetic data, and its Power BI
model with row-level security by ward. The report pages are not built yet.*

## Flujo

`sqldb_origen` (base SQL) → bronze y silver (Lakehouse, PySpark) → gold (Warehouse, T-SQL) → Parquet en `gold/`

| Carpeta | Contenido |
|---|---|
| `fabric/` | Lo que sincroniza el área de producción: los cuadernos y la copia interna del modelo |
| `pipeline/` | El pipeline `pl_carga_mensual`, que se arma en cada área porque apunta a su Warehouse |
| `pbip/` | La copia pública: el modelo sobre los Parquet de `gold/`, sin seguridad |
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

El pipeline no tiene programación: los datos terminan en setiembre de 2026. Los archivos de `fabric/` y `pipeline/`
van sin los ids del área de trabajo, que se completan al importarlos.

Si una corrida falla, sigue publicado lo anterior. Se corrige el origen y se vuelve a correr el mes dañado: recargarlo
lo reemplaza, y gold se publica siempre hasta el último cierre cargado.

## Modelo y seguridad por servicio

Hay 2 copias del mismo modelo ([ADR 0032](../../docs/adr/0032-dos-copias-y-seguridad-por-servicio.md)). La pública,
`pbip/`, se edita. La interna, `fabric/sm_retencion_interna.SemanticModel`, se genera desde ella y no se toca:

```bash
python -m herramientas.armar_copia_interna
```

La interna lee el Warehouse (parámetros `ServidorGold` y `BaseGold`) y tiene el rol «Lector por servicio»: cada cuenta
lee los servicios que le da la tabla `Acceso`. Las cuentas son de ejemplo, del dominio `example.com`. La prueba de las
13 cuentas corre en Desktop, con los Parquet, y deja su evidencia en `qa/rls.json`:

```powershell
.\herramientas\probar_rls.ps1 -RutaPbipEstado <ruta de pbip-estado.ps1 de pbi-toolkit>
```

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
