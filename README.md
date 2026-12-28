# bi-report-gallery

**Cinco reportes de Power BI, cada uno hecho para una audiencia y una decisión concretas.** Van del dato de origen al reporte
publicado y se abren sin cuenta. Las empresas son ficticias y los datos, sintéticos o públicos, se reproducen desde este repo.
El modelo y el reporte se muestran con capturas; el archivo de Power BI no se publica.

> **English summary:** five Power BI reports, each built for one audience and one decision, from source data to a published report you
> can open without an account. Fictional companies, reproducible data. Pipelines in dbt with DuckDB, Databricks and Microsoft Fabric.
> Documentation is in Spanish.

| Reporte | Pregunta que responde | Audiencia | Datos cargados en |
|---|---|---|---|
| [Planeamiento financiero](#planeamiento-financiero) | ¿Cumplimos la utilidad del plan? | Directorio de un banco | dbt y DuckDB |
| [Seguimiento comercial](#seguimiento-comercial) | ¿Llegamos a la meta de la semana y quién nos dejó atrás? | Gerencia comercial de un banco | dbt y DuckDB |
| [Producción de mina](#producción-de-mina) | ¿Vamos al ritmo del plan del turno? | Supervisor de turno | Databricks |
| [Deserción estudiantil](#deserción-estudiantil) | ¿A qué alumnos llamo primero y por qué? | Tutor de un instituto | dbt, DuckDB y scikit-learn |
| [Retención de enfermería](#retención-de-enfermería) | ¿Se va más gente que el año pasado, y dónde? | RRHH de un hospital | Microsoft Fabric |

## Planeamiento financiero

El banco gana 47.6 M más de lo planeado, pero sin una mejor tasa iría 79.2 M por debajo. El reporte separa las causas y pone un
responsable y una acción a cada caída.

[![Planeamiento financiero: variación de la utilidad vs el plan por palanca, indicadores clave y proyección de cierre](docs/img/finanzas-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
[Cifras, decisiones y archivos](reportes/finanzas-banca/README.md)

## Seguimiento comercial

A la red le faltaron 49.9 M para la meta de la semana, y solo a Lima Centro, 20.5 M. El reporte prepara la reunión del lunes: a quién
llamar y por qué.

[![Seguimiento comercial: brecha vs meta por zona, llamadas del lunes y avance de las solicitudes](docs/img/comercial-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
[Cifras, decisiones y archivos](reportes/comercial-banca/README.md)

## Producción de mina

A las 14:00 el turno va 2,350 t por debajo del plan, y una sola pala pierde 1,435 t. El reporte dice qué ritmo hace falta para cerrar
el turno y qué equipo atender primero.

[![Producción de mina: toneladas vs plan, variación por pala y avisos por prioridad](docs/img/operaciones-mineria-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
[Cifras, decisiones y archivos](reportes/operaciones-mineria/README.md)

## Deserción estudiantil

Con 133 llamadas, la lista encuentra 126 de los 284 abandonos; una regla simple encuentra 115. El reporte ordena a los alumnos por
riesgo, da tres razones por cada uno y muestra también dónde falla el modelo.

[![Deserción estudiantil: lista de alumnos por riesgo de abandono, con las razones de cada uno](docs/img/desercion-educacion-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
[Cifras, decisiones y archivos](reportes/desercion-educacion/README.md)

## Retención de enfermería

Salieron 154 personas, 25 más que un año antes, y Medicina es el servicio donde más subieron. El reporte muestra el motivo de salida más frecuente de
cada servicio y quién debe actuar.

[![Retención de enfermería: salidas por servicio con su acción y su responsable, y motivos de salida](docs/img/retencion-salud-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZTY5ODdjYmEtNjFlNy00M2VmLThkMzAtMjM4ODMxOGIyOGUzIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

[Abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTY5ODdjYmEtNjFlNy00M2VmLThkMzAtMjM4ODMxOGIyOGUzIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |
[Cifras, decisiones y archivos](reportes/retencion-salud/README.md)

## Arquitectura

```mermaid
flowchart LR
    banca["Banca<br/>sintético, calibrado con el BCRP"] --> dbt["dbt sobre DuckDB"]
    alumnos["Educación<br/>dato público UCI 697"] --> dbt
    alumnos --> ml["Modelo de riesgo<br/>scikit-learn"] --> dbt
    mina["Mina<br/>lecturas cada 5 segundos"] --> databricks["Databricks<br/>PySpark y SQL"]
    salud["Hospital<br/>base SQL"] --> fabric["Microsoft Fabric<br/>PySpark y T-SQL"]
    dbt --> gold[("Gold en Parquet")]
    databricks --> gold
    fabric --> gold
    gold --> modelo["Modelo semántico<br/>TMDL y DAX"] --> reporte["Reporte publicado"]
```

Las cifras de control se definen antes de construir y se calculan por separado en Python, en SQL y en DAX. Si no coinciden, no se
publica. El CI revisa datos, cifras y documentación en cada pull request.

## Decisiones que más pesaron

- **El foco va al monto, no al peor porcentaje.** Ordenar por porcentaje mandaba a la gerencia al producto equivocado
  ([ADR 0028](docs/adr/0028-la-accion-lleva-tamano-y-responsable.md)).
- **Un modelo por reporte, con definiciones comunes probadas.** Finanzas y Comercial no pueden dar dos respuestas a la misma pregunta
  ([ADR 0020](docs/adr/0020-conformidad-de-los-modelos-de-banca.md)).
- **Dos copias del modelo de Retención.** El enlace público no admite seguridad por filas; la copia interna sí la aplica
  ([ADR 0032](docs/adr/0032-dos-copias-y-seguridad-por-servicio.md)).

Las demás están en el [registro de decisiones](docs/adr/README.md).

## Puesta en marcha

Con Python 3.13, en Linux o macOS:

```bash
python3.13 -m venv .venv && source .venv/bin/activate
python -m pip install --group desarrollo -c restricciones.txt
python -m herramientas.construir_datos
```

En Windows, la primera línea es `py -3.13 -m venv .venv; .venv\Scripts\activate`.

## Estructura

| Carpeta | Contenido |
|---|---|
| `reportes/` | Un reporte por carpeta: README, spec, diseño y evidencia de calidad |
| `generadores/`, `transformacion/`, `ml/` | Datos, proyecto de dbt y modelo de riesgo |
| `diseno/` | Colores y tipografía por nivel y por empresa |
| `herramientas/`, `pruebas/`, `docs/` | Revisión de calidad, pruebas, decisiones y diccionarios de datos |

Código con licencia [MIT](LICENSE). Las fuentes de los datos y los créditos de las fotos están en el README de cada reporte.
