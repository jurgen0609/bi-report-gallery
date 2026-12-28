# ADR 0006: un PBIP cero por nivel prueba la cadena completa antes del primer reporte

- Estado: aceptada
- Fecha: 2026-12-07

## Contexto

Con el repo sin ningún PBIP, las capas `cuadre_modelo`, `reporte` y `bpa` del gate respondían «no aplica» y el
cuadre contra Power BI Desktop no se había corrido nunca. El gate mide el diseño por carpeta de reporte, con un
solo `diseno/tokens.json`, y los tres niveles (estratégico, táctico y operativo) tienen paletas y modos distintos.

## Decisión

- `reportes/plantilla-estrategico/`, `reportes/plantilla-tactico/` y `reportes/plantilla-operativo/` guardan el PBIP
  cero de cada nivel, tres reportes mínimos y completos: una página con el chrome de su nivel, dos tarjetas con las
  cifras de control, un modelo sobre el gold del sector `muestra`, `qa/cuadre.json` y la evidencia medida en Desktop.
- Quedan en el repo como plantilla de arranque de cada nivel y como prueba de humo del gate. No son reportes de
  la vitrina.
- El modelo lee Parquet de la carpeta del parámetro `CarpetaGold`, que trae la ruta del gold en la máquina del
  autor. Quien clona la cambia por `gold/muestra` en Power BI Desktop, en Transformar datos, Editar parámetros.

## Alternativas

- Un solo PBIP con los tres niveles: mezcla tres paletas y dos modos claros, y la capa de diseño fallaría o habría
  que relajarla.
- Dejarlo fuera de `reportes/`: el gate no lo ve y su GO no mediría nada.
- Un modelo compartido por tres reportes: adelanta el modelo compartido, que tiene su propio paso, y el linter del
  PBIP no se ha probado con rutas entre carpetas.
- Una ruta fija neutra como `C:\vitrina`: obliga a crear esa carpeta o un enlace en cada máquina.

## Consecuencias

- Un reporte nuevo parte de la copia del cero de su nivel y cambia su modelo, su diseño y sus cifras.
- Cada cambio del TMDL de un cero obliga a medirlo de nuevo con `herramientas/cuadrar_modelo.ps1`.
- El tamaño máximo de la cifra en un tema de Power BI es de 60 pt: la cifra grande del nivel operativo se fija en
  cada visual.
