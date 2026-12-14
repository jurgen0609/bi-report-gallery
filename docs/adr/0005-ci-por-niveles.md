# ADR 0005: el CI corre lo crucial en cada PR y la suite completa en el pase a producción

- Estado: aceptada, ampliada en ADR 0024 (capa `cifras`)
- Fecha: 2026-12-07
- Tramo: V0 paso 6

## Contexto

El gate ya da GO o NO-GO por capas. En cada cambio interesa saber rápido si el código, los datos y el diseño
siguen bien; la historia completa y los reportes se revisan antes de llevar algo a `main`.

## Decisión

Un solo job, `gate`, en `.github/workflows/ci.yml`, con dos niveles:

| Nivel | Cuándo | Capas |
|---|---|---|
| `rapido` | cada push de un pull request | `estilo`, `unitarias`, `datos`, `diseno`, `cifras`, `documentacion` |
| `completo` | pull request con la etiqueta `pase-a-prod`, push a `main` y ejecución manual | todas |

La corrida `completo` sobre el último commit es la que habilita el merge. Las capas `propios`, `bpa` y la lista
negra dependen de archivos de la máquina del autor y solo corren en local (ADR 0004). Las acciones se fijan por
SHA y gitleaks por versión y sha256.

## Alternativas

- Un job por capa con un veredicto consolidado: repite la instalación de dependencias y pide código para juntar
  resultados, y la suite actual cabe en un job.
- Correr todo en cada push: la historia y los reportes crecen y no cambian el veredicto de un cambio en curso.
- Regla de protección con check requerido: la condición vive en el procedimiento, porque un job saltado también
  la cumple.

## Consecuencias

Una capa nueva del gate entra sola en `completo`; para que corra en `rapido` hay que sumarla al workflow. Nada
impide por configuración un merge sin la corrida completa: lo cuida quien aprueba.
