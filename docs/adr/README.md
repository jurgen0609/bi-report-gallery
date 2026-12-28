# Registro de decisiones de arquitectura (ADR)

Cada decisión que cambia cómo se construye el repo queda en un ADR con contexto, decisión, alternativas
descartadas y consecuencias, según la [plantilla](plantilla.md). La decisión no se reescribe: si cambia, se
agrega un ADR que la reemplaza.

## Arquitectura

De dónde salen los datos, dónde se transforman, cómo se modelan y cómo se publica.

| ADR | Decisión | Fecha | Estado |
|---|---|---|---|
| [0001](0001-monorepo.md) | Un solo repo para todos los reportes | 2026-12-07 | aceptada |
| [0002](0002-datos-deterministas.md) | La misma semilla da los mismos bytes | 2026-12-07 | aceptada |
| [0003](0003-dbt-sobre-duckdb.md) | dbt sobre DuckDB escribe el gold en Parquet | 2026-12-07 | aceptada |
| [0004](0004-herramientas-y-gate.md) | Un gate con veredicto recorre cada reporte | 2026-12-07 | aceptada |
| [0005](0005-ci-por-niveles.md) | Lo crucial en cada PR y la suite completa en el pase a producción | 2026-12-07 | aceptada, ampliada en ADR 0024 |
| [0007](0007-cartera-agregada-y-patrimonio.md) | La cartera es una foto mensual agregada y el patrimonio, un hecho aparte | 2026-12-07 | aceptada |
| [0011](0011-lo-publicado-sale-de-main.md) | Lo que se publica de cada reporte con código de Publish to Web sale de `main` | 2026-12-08 | aceptada, modificada el 2026-12-09 |
| [0012](0012-mina-por-ciclos-y-corte-en-dbt.md) | La mina se simula ciclo por ciclo y el corte se calcula en dbt | 2026-12-08 | aceptada, con el cálculo reemplazado en ADR 0036 |
| [0017](0017-un-modelo-por-reporte.md) | Finanzas y Comercial usan cada uno su modelo, con las tablas comunes copiadas | 2026-12-11 | aceptada |
| [0020](0020-conformidad-de-los-modelos-de-banca.md) | Los modelos de Comercial y Finanzas se mantienen conformes con una prueba | 2026-12-11 | aceptada |
| [0022](0022-corte-y-particion.md) | El corte es el cierre del primer semestre y la prueba se abre una vez | 2026-12-13 | aceptada |
| [0023](0023-modelo-de-desercion.md) | El modelo de Deserción carga la cohorte de prueba y cuadra 138 de sus 183 cifras | 2026-12-14 | aceptada |
| [0031](0031-fabric-pyspark-y-tsql.md) | Retención transforma en Fabric, con PySpark hasta silver y T-SQL en gold | 2026-12-26 | aceptada |
| [0032](0032-dos-copias-y-seguridad-por-servicio.md) | Retención tiene dos copias del modelo y la seguridad vive en la interna | 2026-12-26 | aceptada |
| [0035](0035-prod-desde-git.md) | PROD de Retención sale de Git, con lo que cambia por área puesto en el área | 2026-12-26 | aceptada |
| [0036](0036-mina-por-lecturas-en-databricks.md) | La mina llega como lecturas cada 5 segundos y se transforma en Databricks | 2026-12-27 | aceptada |

## Diseño del reporte e implementación

Cómo se dibuja, se filtra y se comprueba cada página en Power BI.

| ADR | Decisión | Fecha | Estado |
|---|---|---|---|
| [0006](0006-pbip-cero-por-nivel.md) | Un PBIP cero por nivel prueba la cadena completa antes del primer reporte | 2026-12-07 | aceptada, ampliada en ADR 0024 |
| [0008](0008-totales-primero-y-huella-del-gold.md) | El generador fija los totales y después reparte, y el gold lleva huella | 2026-12-07 | aceptada |
| [0009](0009-mes-de-cierre-y-cuadre-con-el-prototipo.md) | El mes de cierre es una tabla desconectada y el modelo se cuadra contra el prototipo | 2026-12-07 | aceptada |
| [0010](0010-paginas-con-html-content-y-deneb-en-vega.md) | Las páginas se dibujan con HTML Content y Deneb en Vega, sobre el chrome del nivel | 2026-12-08 | aceptada |
| [0013](0013-turno-y-corte-desconectados.md) | El turno y la hora de corte son una tabla desconectada | 2026-12-08 | aceptada |
| [0014](0014-redondeo-del-cuadre.md) | Lo que da el modelo se redondea por el mismo camino que la celda del prototipo | 2026-12-08 | aceptada |
| [0015](0015-selector-en-panel-y-navegacion-propia.md) | El turno y la hora se eligen en un panel propio y la navegación es propia | 2026-12-09 | aceptada |
| [0016](0016-marca-y-navegacion-propia.md) | Todo reporte lleva marca y navegación propia | 2026-12-10 | aceptada |
| [0018](0018-embudo-derivado-de-los-desembolsos.md) | El embudo de solicitudes se deriva de los desembolsos de V1, que no cambian | 2026-12-11 | aceptada |
| [0019](0019-semana-y-meta-prorrateada.md) | La semana ISO, la meta prorrateada y las selecciones son medidas del modelo de Comercial | 2026-12-11 | aceptada |
| [0021](0021-chips-en-panel-con-la-agencia-sincronizada.md) | La agencia y la zona de Comercial se eligen en sus chips, sin drill-through | 2026-12-11 | aceptada |
| [0024](0024-tokens-en-capas-y-paleta-por-empresa.md) | Los tokens se componen en capas, la paleta es de la empresa y las cifras llevan huella | 2026-12-14 | aceptada |
| [0025](0025-lo-que-filtra-va-en-deneb.md) | Lo que filtra va en Deneb, HTML Content solo recibe y el restablecer es un marcador | 2026-12-14 | aceptada, modificada el 2026-12-15 y por 0033 |
| [0026](0026-contenedor-explicito-por-visual.md) | El contenedor de cada visual va explícito y se genera desde los tokens | 2026-12-14 | aceptada |
| [0027](0027-superficie-plana-y-riel-compacto.md) | Un reporte puede ir sobre un solo plano y con el riel compacto | 2026-12-14 | aceptada |
| [0028](0028-la-accion-lleva-tamano-y-responsable.md) | La acción lleva tamaño y responsable, y el foco se elige por tamaño | 2026-12-21 | aceptada |
| [0029](0029-la-explicacion-sigue-al-medio.md) | La explicación sigue al medio, y el reverso es un detalle para el mouse | 2026-12-21 | aceptada |
| [0030](0030-horas-y-eventos-en-un-eje.md) | Las toneladas por hora y los eventos comparten un eje | 2026-12-24 | aceptada |
| [0033](0033-tablas-por-servicio-con-boton-por-fila.md) | Las tablas por servicio van en HTML Content, con un botón por fila | 2026-12-26 | aceptada |
| [0034](0034-paginado-y-aviso-fuera-de-git-de-fabric.md) | El paginado y el aviso se versionan fuera de la carpeta de Fabric | 2026-12-26 | aceptada |
