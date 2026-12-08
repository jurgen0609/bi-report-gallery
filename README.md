# bi-report-gallery

Reportes de Power BI por área de negocio, cada uno diseñado para su audiencia y construido sobre datos
reproducibles: generador con semilla fija o fuente pública, estrella en DuckDB con dbt y modelo semántico en PBIP.

*Power BI reports by business area, each designed for its audience and built on reproducible data. Written in Spanish.*

Estado: 1 reporte publicado.

## Reportes

| Reporte | Área y sector | Nivel | Audiencia | Enlace |
|---|---|---|---|---|
| [Planeamiento financiero](#planeamiento-financiero) | Finanzas, banca | Estratégico | Gerencia de Finanzas y directorio | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Planeamiento financiero

**La pregunta de los 5 segundos:** ¿cumplimos la utilidad del plan? Se responde sin hacer un clic.

Dos páginas de nivel estratégico para la Gerencia de Finanzas y el directorio de Plenabank, un banco ficticio: real
contra plan, año anterior y forecast de cierre, con notación inspirada en IBCS y un solo control, el mes de cierre.

[![Página 1, Resultados frente al plan: cinco cifras grandes, puente del plan al real y acumulado del año](docs/img/finanzas-banca-p1.png)](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9)

Cifras con corte al 30/09/2026, datos sintéticos:

| Cifra | Valor |
|---|---|
| Utilidad neta, enero a setiembre: real | 1,237.6 M |
| Utilidad neta, enero a setiembre: plan | 1,190.0 M |
| Brecha contra el plan | +47.6 M (+4.0 %) |
| Forecast de cierre del año, contra un plan anual de 1,620.0 M | 1,676.7 M |

**Decisiones:**

- La cartera es una foto mensual agregada y el patrimonio, un hecho aparte ([ADR 0007](docs/adr/0007-cartera-agregada-y-patrimonio.md)).
- El generador fija los totales y después reparte, y el gold lleva huella ([ADR 0008](docs/adr/0008-totales-primero-y-huella-del-gold.md)).
- El mes de cierre es una tabla desconectada y el modelo se cuadra contra el prototipo ([ADR 0009](docs/adr/0009-mes-de-cierre-y-cuadre-con-el-prototipo.md)).
- Las páginas se dibujan con HTML Content y Deneb en Vega ([ADR 0010](docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)).
- Lo que se publica sale de `main` ([ADR 0011](docs/adr/0011-lo-publicado-sale-de-main.md)).

**Cómo se verificó:** el generador, dbt y DAX calculan las cifras de control por separado y el modelo cuadra en
[278 de 278 cifras](reportes/finanzas-banca/qa/cuadre-modelo.json); un [gate de calidad](docs/adr/0004-herramientas-y-gate.md) recorre el
repo; y el reporte publicado se probó [en el servicio](reportes/finanzas-banca/qa/servicio.md). Más detalle en la
[spec](reportes/finanzas-banca/spec.md) y en el [diccionario de datos](docs/diccionario/banca.md).

*Financial planning for a fictional bank: is net income on plan? A strategic, two-page Power BI report (actual vs.
plan, prior year and year-end forecast) on synthetic data calibrated with public series. The model ties out on 278 of
278 control figures.*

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
| `docs/diccionario/` | Diccionarios del gold de [banca](docs/diccionario/banca.md) y de [minería](docs/diccionario/mineria.md) |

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
