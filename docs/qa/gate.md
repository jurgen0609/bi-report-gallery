# Gate QA: GO

Modo local, commit 181c03e, con cambios sin commit, 2026-12-07 23:23 UTC.

| Capa | Estado | Detalle | Segundos |
|---|---|---|---:|
| estilo | OK | ruff check, ruff format y sqlfluff sin hallazgos | 2 |
| unitarias | OK | 99 passed in 1.55s | 2 |
| datos | OK | 1 sectores reproducidos y dbt build en verde; 3 passed in 26.44s | 34 |
| diseno | OK | Contraste AA en 3 niveles y 3 reportes, con temas al día | 0 |
| cuadre_modelo | OK | cero-estrategico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:22; cero-operativo: 2 cifras cuadran con el modelo medido el 2026-12-07 18:18; cero-tactico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:17 | 0 |
| reporte | OK | 31 archivos válidos y 6 temas tipados por visual; AVISO: https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json no está publicado, se validó contra https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-estrategico/pbip/cero-estrategico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-operativo/pbip/cero-operativo.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-tactico/pbip/cero-tactico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json | 2 |
| seguridad | OK | gitleaks sin hallazgos en la historia; lista negra sin coincidencias | 1 |
| documentacion | OK | 6 ADR con sus 4 secciones y en el índice, documentos obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en 170 archivos | 0 |
| propios | OK | verificar.py: 34 OK y 0 AVISO en 34 archivos; pbir-lint sin errores en 3 PBIP | 15 |
| bpa | OK | BPA sin hallazgos; 0 medidas sin referencias DAX que usa el reporte | 4 |
