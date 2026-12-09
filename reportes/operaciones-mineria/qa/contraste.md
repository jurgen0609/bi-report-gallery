# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| oscuro | `tinta` | `lienzo` | #E8ECF1 sobre #16191D | 14.86 | 4.5 | AA | Texto sobre el lienzo |
| oscuro | `tinta` | `panel` | #E8ECF1 sobre #22262B | 12.82 | 4.5 | AA | Cifras sobre panel |
| oscuro | `tintaSuave` | `lienzo` | #A3ACB8 sobre #16191D | 7.68 | 4.5 | AA | Subtítulo y pie |
| oscuro | `tintaSuave` | `panel` | #A3ACB8 sobre #22262B | 6.63 | 4.5 | AA | Etiquetas sobre panel |
| oscuro | `aviso` | `panel` | #E2B04B sobre #22262B | 7.64 | 4.5 | AA | Prioridad 2 |
| oscuro | `falla` | `panel` | #FF7B66 sobre #22262B | 6.00 | 4.5 | AA | Prioridad 1 |
| oscuro | `aviso` | `lienzo` | #E2B04B sobre #16191D | 8.85 | 4.5 | AA | Prioridad 2 sobre el lienzo |
| oscuro | `falla` | `lienzo` | #FF7B66 sobre #16191D | 6.95 | 4.5 | AA | Prioridad 1 sobre el lienzo |
| oscuro | `lienzo` | `aviso` | #16191D sobre #E2B04B | 8.85 | 4.5 | AA | Número dentro de la marca de prioridad 2 |
| oscuro | `lienzo` | `falla` | #16191D sobre #FF7B66 | 6.95 | 4.5 | AA | Número dentro de la marca de prioridad 1 |
| oscuro | `lienzo` | `principal` | #16191D sobre #7D8794 | 4.84 | 4.5 | AA | Rótulo dentro de la barra del turno |
| oscuro | `sobreAccion` | `accion` | #16191D sobre #6FA3FF | 7.02 | 4.5 | AA | Texto de los botones |
| oscuro | `principal` | `panel` | #7D8794 sobre #22262B | 4.18 | 3.0 | AA | Equipo en operación normal |
| oscuro | `principal` | `lienzo` | #7D8794 sobre #16191D | 4.84 | 3.0 | AA | Barras sobre el lienzo |
| oscuro | `serieSecundaria` | `panel` | #C9D1DA sobre #22262B | 9.87 | 3.0 | AA | Línea de plan |
| oscuro | `serieSecundaria` | `lienzo` | #C9D1DA sobre #16191D | 11.43 | 3.0 | AA | Marca del plan al corte y líneas por hora sobre el lienzo |
| oscuro | `lienzo` | `tintaSuave` | #16191D sobre #A3ACB8 | 7.68 | 4.5 | AA | Número dentro de la marca de prioridad 3 |
| oscuro | `accion` | `lienzo` | #6FA3FF sobre #16191D | 7.02 | 4.5 | AA | Enlace del pie |
| oscuro | `accion` | `panel` | #6FA3FF sobre #22262B | 6.06 | 4.5 | AA | Enlace de cierre de un overlay |
| oscuro | `cabeceraTexto` | `cabecera` | #E8ECF1 sobre #16191D | 14.86 | 4.5 | AA | Título de la cabecera y pestaña activa |
| oscuro | `cabeceraSuave` | `cabecera` | #A3ACB8 sobre #16191D | 7.68 | 4.5 | AA | Subtítulo de la cabecera y pestañas inactivas |
| oscuro | `accion` | `cabecera` | #6FA3FF sobre #16191D | 7.02 | 3.0 | AA | Marca de la pestaña activa |
| oscuro | `cabecera` | `cabeceraTexto` | #16191D sobre #E8ECF1 | 14.86 | 3.0 | AA | Letra del monograma sobre su círculo |

## Cobertura

El PBIP (`.tmdl`, `.json` y `.svg`, sin `.pbi/`) usa 10 colores
distintos. Todo color que no es token tiene que estar en la lista de colores sin rol:

| Color | Por qué no es token |
|---|---|

Ningún otro color: los pares medidos son los colores que se pintan.

## Límites de la medición

- Se miden los pares declarados en los tokens. Un token pintado sobre un fondo que no
  está en la lista no se mide.
- No se mide lo que Power BI pinta solo, sin un color del reporte: resaltados, menús
  contextuales, encabezado de visuales, tooltips por defecto y barras de desplazamiento.
