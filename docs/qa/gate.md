# Gate QA: GO

Modo local, commit 827ad41, árbol limpio, 2026-12-13 03:19 UTC.

| Capa | Estado | Detalle | Segundos |
|---|---|---|---:|
| estilo | OK | ruff check, ruff format y sqlfluff sin hallazgos | 12 |
| unitarias | OK | 241 passed in 18.74s | 19 |
| datos | OK | 6 manifiestos y huellas reproducidos y dbt build en verde; 16 passed in 39.12s | 67 |
| diseno | OK | Contraste AA en 3 niveles y 6 reportes, con temas al día | 0 |
| cuadre_modelo | OK | cero-estrategico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:22; cero-operativo: 2 cifras cuadran con el modelo medido el 2026-12-07 18:18; cero-tactico: 2 cifras cuadran con el modelo medido el 2026-12-07 18:17; comercial-banca: 23217 cifras cuadran con el modelo medido el 2026-12-12 16:37; finanzas-banca: 278 cifras cuadran con el modelo medido el 2026-12-10 20:14; operaciones-mineria: 12804 cifras cuadran con el modelo medido el 2026-12-09 11:27 | 0 |
| reporte | OK | 307 archivos válidos y 12 temas tipados por visual; conformidad: comercial-banca 7 tablas y 16 medidas; AVISO: https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json no está publicado, se validó contra https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-estrategico/pbip/cero-estrategico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-operativo/pbip/cero-operativo.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: cero-tactico/pbip/cero-tactico.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: finanzas-banca/pbip/finanzas-banca.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json; AVISO: operaciones-mineria/pbip/operaciones-mineria.Report/definition/report.json: /: linguisticSchemaSyncVersion no existe en https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json | 8 |
| seguridad | OK | gitleaks sin hallazgos en la historia; lista negra sin coincidencias | 2 |
| documentacion | OK | 21 ADR con sus 4 secciones y en el índice, documentos obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en 796 archivos | 0 |
| propios | OK | verificar.py: 182 OK y 0 AVISO en 182 archivos; pbir-lint sin errores en 6 PBIP | 145 |
| bpa | OK | BPA sin hallazgos; 112 medidas sin referencias DAX que usa el reporte | 10 |
