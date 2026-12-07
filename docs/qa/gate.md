# Gate QA: GO

Modo local, commit efa62c0, con cambios sin commit, 2026-12-07 22:34 UTC.

| Capa | Estado | Detalle | Segundos |
|---|---|---|---:|
| estilo | OK | ruff check, ruff format y sqlfluff sin hallazgos | 2 |
| unitarias | OK | 94 passed in 1.26s | 2 |
| datos | OK | 1 sectores reproducidos y dbt build en verde; 3 passed in 27.56s | 36 |
| diseno | OK | Contraste AA en 3 niveles y 0 reportes, con temas al día | 0 |
| cuadre_modelo | no aplica | No hay modelos semánticos en reportes/ | 0 |
| reporte | no aplica | Sin PBIP en reportes/ | 0 |
| seguridad | OK | gitleaks sin hallazgos en la historia; lista negra sin coincidencias | 1 |
| documentacion | OK | 5 ADR con sus 4 secciones y en el índice, documentos obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en 60 archivos | 0 |
| propios | OK | verificar.py: 31 OK y 0 AVISO en 31 archivos | 15 |
| bpa | no aplica | No hay modelos semánticos en reportes/ | 0 |
