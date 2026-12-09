# Gate QA: GO

Modo local, commit f3f65ed, con cambios sin commit, 2026-12-09 16:32 UTC.

| Capa | Estado | Detalle | Segundos |
|---|---|---|---:|
| estilo | OK | ruff check, ruff format y sqlfluff sin hallazgos | 11 |
| unitarias | OK | 182 passed in 13.87s | 15 |
| datos | OK | 6 manifiestos y huellas reproducidos y dbt build en verde; 11 passed in 37.35s | 61 |
| diseno | OK | Contraste AA en 3 niveles y 5 reportes, con temas al día | 0 |
| cuadre_modelo | OK | cero-estrategico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:22; cero-operativo: 2 cifras cuadran con el modelo medido el 2026-12-07 18:18; cero-tactico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:17; finanzas-banca: 278 cifras cuadran con el modelo medido el 2026-12-08 03:30; operaciones-mineria: 12804 cifras cuadran con el modelo medido el 2026-12-09 11:27 | 0 |
| reporte | OK | 172 archivos válidos y 10 temas tipados por visual; AVISO: https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json no está publicado, se validó contra https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-estrategico/pbip/cero-estrategico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-operativo/pbip/cero-operativo.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-tactico/pbip/cero-tactico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: finanzas-banca/pbip/finanzas-banca.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: operaciones-mineria/pbip/operaciones-mineria.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json | 6 |
| seguridad | OK | gitleaks sin hallazgos en la historia; lista negra sin coincidencias | 1 |
| documentacion | OK | 15 ADR con sus 4 secciones y en el índice, documentos obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en 540 archivos | 0 |
| propios | OK | verificar.py: 140 OK y 0 AVISO en 140 archivos; pbir-lint sin errores en 5 PBIP | 164 |
| bpa | OK | BPA sin hallazgos; 45 medidas sin referencias DAX que usa el reporte | 10 |
