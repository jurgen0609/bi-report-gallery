# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| claro | `tinta` | `panel` | #112228 sobre #FFFFFF | 16.36 | 4.5 | AA | Texto sobre panel |
| claro | `tinta` | `lienzo` | #112228 sobre #F1F7F9 | 15.13 | 4.5 | AA | Titular sobre el lienzo |
| claro | `tintaSuave` | `panel` | #4C5E65 sobre #FFFFFF | 6.78 | 4.5 | AA | Etiquetas sobre panel |
| claro | `tintaSuave` | `lienzo` | #4C5E65 sobre #F1F7F9 | 6.27 | 4.5 | AA | Pie sobre el lienzo |
| claro | `accion` | `panel` | #07657D sobre #FFFFFF | 6.63 | 4.5 | AA | Enlace y cifra en foco |
| claro | `sobreAccion` | `accion` | #FFFFFF sobre #07657D | 6.63 | 4.5 | AA | Letra del monograma y botón lleno |
| claro | `marcaTinta` | `accionSuave` | #003948 sobre #D6F0FA | 10.55 | 4.5 | AA | Marca sobre su fondo suave |
| claro | `bien` | `bienSuave` | #1C7355 sobre #E0F7E9 | 5.13 | 4.5 | AA | Chip de variación favorable |
| claro | `falla` | `fallaSuave` | #B83A28 sobre #FEEBE8 | 4.97 | 4.5 | AA | Chip de variación desfavorable |
| claro | `aviso` | `panel` | #946000 sobre #FFFFFF | 5.34 | 4.5 | AA | Valor cerca de la meta |
| claro | `accion` | `panel` | #07657D sobre #FFFFFF | 6.63 | 3.0 | AA | Barra en foco |
| claro | `contexto` | `panel` | #7697A2 sobre #FFFFFF | 3.13 | 3.0 | AA | Barra de contexto |
| claro | `foco` | `panel` | #07657D sobre #FFFFFF | 6.63 | 3.0 | AA | Anillo de lo elegido sobre panel |
| claro | `foco` | `lienzo` | #07657D sobre #F1F7F9 | 6.13 | 3.0 | AA | Anillo de lo elegido sobre el lienzo |

## Cobertura

El PBIP (`.tmdl`, `.json` y `.svg`, sin `.pbi/`) usa 15 colores
distintos. Todo color que no es token tiene que estar en la lista de colores sin rol:

| Color | Por qué no es token |
|---|---|

Ningún otro color: los pares medidos son los colores que se pintan.

## Límites de la medición

- Se miden los pares declarados en los tokens. Un token pintado sobre un fondo que no
  está en la lista no se mide.
- No se mide lo que Power BI pinta solo, sin un color del reporte: resaltados, menús
  contextuales, encabezado de visuales, tooltips por defecto y barras de desplazamiento.
