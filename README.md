# bi-report-gallery

Reportes de Power BI por área de negocio, cada uno diseñado para su audiencia y construido sobre datos
reproducibles: generador con semilla fija o fuente pública, estrella en DuckDB con dbt y modelo semántico en PBIP.

*Power BI reports by business area, each designed for its audience and built on reproducible data. Written in Spanish.*

Estado: base común en construcción. Todavía no hay reportes publicados.

## Estructura

| Carpeta | Contenido |
|---|---|
| `generadores/` | Datos sintéticos deterministas, con su manifiesto de huellas y cifras de control |
| `transformacion/` | Proyecto de dbt sobre DuckDB, que escribe el gold en Parquet |
| `diseno/<nivel>/` | Tokens base por nivel (estratégico, táctico y operativo) y su chrome de muestra |
| `reportes/<reporte>/` | PBIP, diseño y evidencia de calidad de cada reporte |
| `reportes/cero-<nivel>/` | Plantilla de arranque de cada nivel y prueba de humo del gate, no un reporte de la vitrina ([ADR 0006](docs/adr/0006-pbip-cero-por-nivel.md)) |
| `herramientas/` | Gate de calidad, contraste, tema, cuadre del modelo y esquemas del PBIP |
| `docs/adr/` | [Decisiones de arquitectura](docs/adr/README.md) |

## Desarrollo

```bash
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install --group desarrollo -c restricciones.txt
.venv/Scripts/python -m herramientas.construir_datos
.venv/Scripts/python -m herramientas.gate_qa
```

El CI corre las capas rápidas del gate en cada pull request y todas con la etiqueta `pase-a-prod`
([ADR 0005](docs/adr/0005-ci-por-niveles.md)).

## Abrir un reporte en Power BI Desktop

Cada modelo lee los Parquet del gold que genera `construir_datos`. La carpeta va en el parámetro `CarpetaGold`,
que trae la ruta de la máquina del autor: antes de actualizar, cambiarla en Power BI Desktop, en Transformar datos,
Editar parámetros, por la carpeta del clon (en los reportes cero, `<clon>\gold\muestra`).

## Fuentes

El banco sintético Plenabank (`generadores/banca/`) se calibra con series del agregado «Empresas Bancarias» de
BCRPData. Fuente: BCRP. Cada serie, con su código, período, valor y URL, está en
[calibracion.toml](generadores/banca/calibracion.toml). No se versiona ningún archivo de la fuente.

## Licencia

Código con licencia [MIT](LICENSE). Los datos sintéticos no describen a ninguna empresa ni persona real.
