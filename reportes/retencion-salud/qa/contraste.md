# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| claro | `tinta` | `panel` | #291A21 sobre #FFFFFF | 16.61 | 4.5 | AA | Texto sobre panel |
| claro | `tinta` | `lienzo` | #291A21 sobre #FAF4F6 | 15.30 | 4.5 | AA | Titular sobre el lienzo |
| claro | `tintaSuave` | `panel` | #66555D sobre #FFFFFF | 6.95 | 4.5 | AA | Etiquetas sobre panel |
| claro | `tintaSuave` | `lienzo` | #66555D sobre #FAF4F6 | 6.40 | 4.5 | AA | Pie sobre el lienzo |
| claro | `accion` | `panel` | #853F63 sobre #FFFFFF | 7.27 | 4.5 | AA | Enlace y cifra en foco |
| claro | `sobreAccion` | `accion` | #FFFFFF sobre #853F63 | 7.27 | 4.5 | AA | Letra del monograma y botón lleno |
| claro | `marcaTinta` | `accionSuave` | #4E2138 sobre #FCE3EE | 10.86 | 4.5 | AA | Marca sobre su fondo suave |
| claro | `sobreAccion` | `marcaTinta` | #FFFFFF sobre #4E2138 | 13.14 | 4.5 | AA | Cifra sobre la columna de resumen |
| claro | `accionSuave` | `marcaTinta` | #FCE3EE sobre #4E2138 | 10.86 | 4.5 | AA | Etiqueta sobre la columna de resumen |
| claro | `contexto` | `marcaTinta` | #A58794 sobre #4E2138 | 4.06 | 3.0 | AA | Línea del tope sobre la columna de resumen |
| claro | `bien` | `bienSuave` | #1C7355 sobre #E0F7E9 | 5.13 | 4.5 | AA | Chip de variación favorable |
| claro | `falla` | `fallaSuave` | #B83A28 sobre #FEEBE8 | 4.97 | 4.5 | AA | Chip de variación desfavorable |
| claro | `aviso` | `panel` | #946000 sobre #FFFFFF | 5.34 | 4.5 | AA | Valor cerca de la meta |
| claro | `accion` | `panel` | #853F63 sobre #FFFFFF | 7.27 | 3.0 | AA | Barra en foco |
| claro | `contexto` | `panel` | #A58794 sobre #FFFFFF | 3.23 | 3.0 | AA | Barra de contexto |
| claro | `foco` | `panel` | #853F63 sobre #FFFFFF | 7.27 | 3.0 | AA | Anillo de lo elegido sobre panel |
| claro | `foco` | `lienzo` | #853F63 sobre #FAF4F6 | 6.69 | 3.0 | AA | Anillo de lo elegido sobre el lienzo |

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
