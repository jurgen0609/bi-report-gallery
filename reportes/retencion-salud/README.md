# Retención de enfermería, Hospital Arvenia

Rotación del personal de enfermería de un hospital ficticio, con datos sintéticos: carga mensual en Microsoft Fabric,
modelo de Power BI con seguridad por servicio y un reporte de 2 páginas, salidas de personal y permanencia y reemplazo.

*Nursing staff retention at a fictional hospital, on synthetic data: a monthly Microsoft Fabric load, a Power BI model
with row-level security by ward and a two-page report on staff exits, retention and replacement.*

[![Página 1, Salidas de personal: titular con el cambio y el servicio en foco, cuatro cifras clave, salidas por servicio con su acción y responsable, y motivos de salida](../../docs/img/retencion-salud-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZTY5ODdjYmEtNjFlNy00M2VmLThkMzAtMjM4ODMxOGIyOGUzIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

## Reporte

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTY5ODdjYmEtNjFlNy00M2VmLThkMzAtMjM4ODMxOGIyOGUzIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9), sin cuenta. Cómo se probó, en [`qa/servicio.md`](qa/servicio.md).

| Página | Responde |
|---|---|
| Salidas de personal | Cuántas personas salieron vs el año anterior, en qué servicios, por qué motivo y quién actúa |
| Permanencia y reemplazo | Cuántos ingresos siguen a los 12 meses, cuánto tarda cubrir una plaza y qué contratos vencen |

Los filtros Año, Mes, Servicio y Grupo valen en las 2 páginas. Un clic en la fila de un servicio las filtra y otro quita
el filtro ([ADR 0033](../../docs/adr/0033-tablas-por-servicio-con-boton-por-fila.md)). «¿Cómo leer?» explica cada bloque.

## Qué muestra el dato

Cifras de los 12 meses a setiembre de 2026, datos sintéticos:

| Cifra | Valor |
|---|---|
| Salidas, vs 129 un año antes | 154 (+25) |
| Rotación, vs un tope de 15 % | 17.2 % |
| Servicio donde más subieron las salidas | Medicina, con 15 más |
| Ingresos que siguen a los 12 meses, vs el grupo anterior | 72 de cada 100, vs 78 |
| Días para cubrir una plaza, vs un estándar de 45 | 52.1 |
| Contratos que vencen en 90 días | 60 |

**La historia del dato:** la rotación pasó el tope y el aumento se concentra en pocos servicios. Cada uno lleva la acción que
corresponde a su motivo de salida más frecuente y quién responde. El motivo es lo que la persona declara al irse, no una causa
probada, y con menos de 10 salidas no se muestra.

## Decisiones

- **PySpark hasta silver y T-SQL en gold.** Las reglas de calidad se escriben en PySpark, porque comparar contratos en orden se lee y se
  prueba mejor en Python. Gold va en T-SQL, para publicar sus 11 tablas en una sola transacción
  ([ADR 0031](../../docs/adr/0031-fabric-pyspark-y-tsql.md)).
- **Hay dos copias del modelo.** Publicar en la web no admite seguridad por filas: la copia pública va sin ella y la interna limita a
  cada jefatura a su servicio ([ADR 0032](../../docs/adr/0032-dos-copias-y-seguridad-por-servicio.md)).

## El modelo en imágenes

El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

![Modelo estrella de Retención de enfermería: tablas y relaciones en la vista de modelo](../../docs/img/modelo/retencion-salud-modelo.png)

**Medidas.** Son 114, ordenadas en carpetas y cada una con su descripción. Dos de ejemplo: `PA Causa`, la causa mayor de salida de cada servicio, y `Salidas De La Causa`, las salidas que explica.

![Árbol del modelo con las carpetas de medidas](../../docs/img/modelo/retencion-salud-medidas-carpetas.png)

![Las dos medidas en DAX, con sus comentarios y su descripción](../../docs/img/modelo/retencion-salud-medidas-dax.png)

**Buenas prácticas.** El Best Practice Analyzer de Tabular Editor deja un solo aviso: medidas a las que ninguna otra medida
llama, que incluye las que leen los visuales. Las excepciones aceptadas están anotadas en el modelo.

![Best Practice Analyzer: una sola regla con avisos, 34 objetos](../../docs/img/modelo/retencion-salud-bpa.png)

**Seguridad por servicio.** El rol «Lector por servicio» visto como la jefatura de Medicina: el reporte entero queda en su
servicio.

![Página 1 vista como la jefatura de Medicina: la tabla, las cifras y los motivos muestran solo Medicina](../../docs/img/modelo/retencion-salud-vercomo.png)

## Verificación

El modelo cuadra en [18,605 de 18,605 cifras](qa/cuadre-modelo.json). Más en la [spec](spec.md), el
[diccionario](../../docs/diccionario/salud.md) y la [prueba en el servicio](qa/servicio.md).

La seguridad por servicio se probó con 13 cuentas en Power BI Desktop. En el servicio no se puede repetir, porque son cuentas de
`example.com`.

## Flujo

`sqldb_origen` (base SQL) → bronze y silver (Lakehouse, PySpark) → gold (Warehouse, T-SQL) → Parquet en `gold/`

| Carpeta | Contenido |
|---|---|
| `fabric/` | Los cuadernos que sincroniza el área de producción |
| `pipeline/` | El pipeline `pl_carga_mensual`, que se arma en cada área porque apunta a su Warehouse |
| `sql/` | Gold, su carga con las conciliaciones R9 y R10, y el registro de corridas |
| `gold/` | Las 11 tablas exportadas, que quedan cuando vence la capacidad de prueba |
| `diseno/` | [Wireframe](diseno/wireframe.md) y colores |
| `paginado/` | El paginado de contratos por vencer, en PDF |
| `aviso/` | El aviso mensual: el correo y la definición del flujo |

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

Hay 2 copias del mismo modelo ([ADR 0032](../../docs/adr/0032-dos-copias-y-seguridad-por-servicio.md)). La pública se
edita; la interna se genera desde ella.

La interna lee el Warehouse y tiene el rol «Lector por servicio»: cada cuenta lee los servicios que le da la tabla `Acceso`.
Las cuentas son de ejemplo, del dominio `example.com`. La prueba de las 13 cuentas corre en Desktop, con los Parquet, y deja
su evidencia en [`qa/rls.json`](qa/rls.json).

## Contratos por vencer: paginado y aviso

Son de uso interno y leen las mismas medidas del modelo interno
([ADR 0034](../../docs/adr/0034-paginado-y-aviso-fuera-de-git-de-fabric.md)).

- **Paginado.** Una fila por contrato, agrupada por
  servicio, con la decisión que le toca. Cada cuenta ve solo sus servicios. Así sale en
  [PDF](paginado/contratos-por-vencer.pdf): 60 contratos al 30/09/2026. Se publica por API o desde el portal; el id del
  modelo va en ceros y se completa al publicar.
- **Aviso.** Un flujo de Power Automate, el día 5 de cada mes a las 08:00 de Lima, envía los conteos por servicio, sin
  códigos de persona. No envía si el último cierre cargado no es el del mes anterior. Así llega el
  [correo](aviso/aviso.jpg). La definición del flujo está en [`flujo.json`](aviso/flujo.json) y queda apagado.

## Probado en Fabric el 2026-12-26

| Prueba | Resultado |
|---|---|
| Recargar un mes ya cargado | 1,239 movimientos y 907 personas al corte, igual que antes |
| Falla a mitad de carga: `IdGrupo` vacío en un cierre de bronze | Silver se detiene por R2 (80 de 1,474), gold no cambia y la corrida queda `fallida` |
| Recuperación: recargar ese mes, agosto de 2026 | Corrida `correcta`, mismos totales y gold sigue hasta setiembre |
| Errores sembrados en el origen | 81 hallazgos |
| Paginado y aviso con las 13 cuentas y sin seguridad | Cada jefatura solo con sus contratos; en total, los 60 en total |
| Aviso con el corte esperado, 2026-09-30 | Correo enviado: 60 contratos, 17 en 30 días |
| Aviso con un cierre atrasado | El flujo falla con la fecha cargada y no envía |

## Producción desde Git

El área de producción toma los cuadernos y el modelo interno de Git; lo demás se crea en el área y se carga desde cero
([ADR 0035](../../docs/adr/0035-prod-desde-git.md)). Probado el 2026-12-26:

| Prueba | Resultado |
|---|---|
| Los 5 cuadernos traídos de Git | Iguales a `main`, cada `%run` una sola vez |
| Carga completa: 57 cierres y el mes de setiembre por el pipeline | `control.corrida` en `correcta`: 1,239 movimientos, 907 personas y 81 hallazgos |
| Gold de producción vs `gold/` del repo | Las 11 tablas iguales, fila por fila |
| Modelo interno de producción | 52 de 52 cifras del manifiesto |
| Paginado publicado desde `main` | 60 contratos, 17 en los primeros 30 días |

![Linaje del área de producción: cuadernos, pipeline, Warehouse, modelo y paginado](qa/prod-linaje.png)

![Corrida del pipeline de producción con sus 5 actividades en correcto](qa/prod-pipeline.png)

![Paginado de contratos por vencer en producción: 60 contratos, 17 en los primeros 30 días](qa/prod-paginado.png)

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
