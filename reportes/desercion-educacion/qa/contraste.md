# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| oscuro | `tinta` | `lienzo` | #E9F0F2 sobre #0D1416 | 16.13 | 4.5 | AA | Titular sobre el lienzo |
| oscuro | `tinta` | `panel` | #E9F0F2 sobre #141E20 | 14.73 | 4.5 | AA | Cifras sobre panel |
| oscuro | `tintaSuave` | `panel` | #A7B4B7 sobre #141E20 | 7.97 | 4.5 | AA | Etiquetas sobre panel |
| oscuro | `tintaSuave` | `lienzo` | #A7B4B7 sobre #0D1416 | 8.73 | 4.5 | AA | Pie sobre el lienzo |
| oscuro | `accion` | `panel` | #61D0E5 sobre #141E20 | 9.43 | 4.5 | AA | Puesto y cifra en foco |
| oscuro | `sobreAccion` | `accion` | #0D1416 sobre #61D0E5 | 10.33 | 4.5 | AA | Letra del monograma |
| oscuro | `marcaTinta` | `accionSuave` | #B0E9F5 sobre #0E3C44 | 9.05 | 4.5 | AA | Marca sobre su fondo suave |
| oscuro | `aviso` | `panel` | #E2B04B sobre #141E20 | 8.53 | 4.5 | AA | Prioridad 2 |
| oscuro | `falla` | `panel` | #FF7B66 sobre #141E20 | 6.69 | 4.5 | AA | Prioridad 1 |
| oscuro | `accion` | `panel` | #61D0E5 sobre #141E20 | 9.43 | 3.0 | AA | Barra en foco |
| oscuro | `contexto` | `panel` | #6D7679 sobre #141E20 | 3.65 | 3.0 | AA | Barra de contexto |
| oscuro | `foco` | `panel` | #61D0E5 sobre #141E20 | 9.43 | 3.0 | AA | Anillo de lo elegido sobre panel |
| oscuro | `foco` | `lienzo` | #61D0E5 sobre #0D1416 | 10.33 | 3.0 | AA | Anillo de lo elegido sobre el lienzo |
| oscuro | `bien` | `panel` | #4FBF8A sobre #141E20 | 7.40 | 4.5 | AA | Valor favorable sobre panel |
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
