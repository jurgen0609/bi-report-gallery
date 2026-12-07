# ADR 0004: un gate con veredicto recorre cada reporte

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V0 paso 4

## Contexto

El repo de mesa de servicio ya tiene un gate por capas, contraste, tema de Power BI, cuadre del modelo y
validación del PBIP contra sus esquemas, escritos para un solo reporte. Aquí hay varios, cada uno con su
design system.

## Decisión

Las herramientas recorren `reportes/<reporte>/`: `diseno/tokens.json` declara sus modos y sus pares de
contraste, `qa/cuadre.json` nombra el manifiesto y las cifras, `qa/cuadre.dax` las mide y `pbip/` tiene el
modelo y el reporte. `herramientas/gate_qa.py` da GO o NO-GO por capas. Las cifras esperadas del cuadre salen
del manifiesto del generador. Los linters propios del autor, la lista negra y el Best Practice Analyzer corren
solo en local, porque viven fuera del repo. La lista negra admite excepciones declaradas en un archivo, también
fuera del repo.

## Alternativas

- Copiar las herramientas en cada carpeta de reporte: cada arreglo habría que repetirlo.
- Publicarlas como paquete: nadie más las consume todavía.
- Escribir las excepciones de la lista negra en el código: publicaría parte de la lista.

## Consecuencias

Un reporte nuevo entra al gate al crear sus carpetas, sin tocar código. Mientras no haya reportes, las capas
de diseño, cuadre, esquemas y BPA dicen «no aplica».
