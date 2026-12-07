# Gate QA: GO

Modo local, commit desconocido, con cambios sin commit, 2026-12-07 21:15 UTC.

| Capa | Estado | Detalle | Segundos |
|---|---|---|---:|
| estilo | OK | ruff check, ruff format y sqlfluff sin hallazgos | 2 |
| unitarias | OK | 90 passed in 1.24s | 3 |
| datos | OK | 1 sectores reproducidos y dbt build en verde; 3 passed in 36.24s | 46 |
| diseno | no aplica | Ningún reporte tiene design system todavía | 0 |
| cuadre_modelo | no aplica | No hay modelos semánticos en reportes/ | 0 |
| reporte | no aplica | Sin PBIP en reportes/ | 0 |
| seguridad | OK | gitleaks sin hallazgos en la historia; lista negra sin coincidencias | 1 |
| documentacion | OK | 4 ADR con sus 4 secciones y en el índice, documentos obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en 51 archivos | 0 |
| propios | OK | verificar.py: 31 OK y 0 AVISO en 31 archivos | 17 |
| bpa | no aplica | No hay modelos semánticos en reportes/ | 0 |
