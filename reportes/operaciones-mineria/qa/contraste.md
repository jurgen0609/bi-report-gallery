# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| oscuro | `tinta` | `lienzo` | #F3EDEA sobre #17110E | 16.13 | 4.5 | AA | Titular sobre el lienzo |
| oscuro | `tinta` | `panel` | #F3EDEA sobre #221A16 | 14.76 | 4.5 | AA | Cifras sobre panel |
| oscuro | `tintaSuave` | `panel` | #B9AFA9 sobre #221A16 | 7.96 | 4.5 | AA | Etiquetas sobre panel |
| oscuro | `tintaSuave` | `lienzo` | #B9AFA9 sobre #17110E | 8.70 | 4.5 | AA | Pie sobre el lienzo |
| oscuro | `accion` | `panel` | #F5AA80 sobre #221A16 | 8.92 | 4.5 | AA | Puesto y cifra en foco |
| oscuro | `sobreAccion` | `accion` | #17110E sobre #F5AA80 | 9.75 | 4.5 | AA | Letra del monograma |
| oscuro | `marcaTinta` | `accionSuave` | #FFD4BC sobre #4A2D1D | 9.14 | 4.5 | AA | Marca sobre su fondo suave |
| oscuro | `aviso` | `panel` | #E2B04B sobre #221A16 | 8.59 | 4.5 | AA | Prioridad 2 |
| oscuro | `falla` | `panel` | #FF7B66 sobre #221A16 | 6.74 | 4.5 | AA | Prioridad 1 |
| oscuro | `accion` | `panel` | #F5AA80 sobre #221A16 | 8.92 | 3.0 | AA | Barra en foco |
| oscuro | `contexto` | `panel` | #7B736E sobre #221A16 | 3.68 | 3.0 | AA | Barra de contexto |
| oscuro | `foco` | `panel` | #F5AA80 sobre #221A16 | 8.92 | 3.0 | AA | Anillo de lo elegido sobre panel |
| oscuro | `foco` | `lienzo` | #F5AA80 sobre #17110E | 9.75 | 3.0 | AA | Anillo de lo elegido sobre el lienzo |
| oscuro | `bien` | `panel` | #4FBF8A sobre #221A16 | 7.46 | 4.5 | AA | Valor favorable sobre panel |
| oscuro | `bien` | `bienSuave` | #4FBF8A sobre #143A2B | 5.48 | 4.5 | AA | Chip de variación favorable |
| oscuro | `falla` | `fallaSuave` | #FF7B66 sobre #3E1E1A | 5.89 | 4.5 | AA | Chip de variación desfavorable |

## Cobertura

El PBIP (`.tmdl`, `.json` y `.svg`, sin `.pbi/`) usa 14 colores
distintos. Todo color que no es token tiene que estar en la lista de colores sin rol:

| Color | Por qué no es token |
|---|---|

Ningún otro color: los pares medidos son los colores que se pintan.

## Límites de la medición

- Se miden los pares declarados en los tokens. Un token pintado sobre un fondo que no
  está en la lista no se mide.
- No se mide lo que Power BI pinta solo, sin un color del reporte: resaltados, menús
  contextuales, encabezado de visuales, tooltips por defecto y barras de desplazamiento.
