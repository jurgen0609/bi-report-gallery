# Contraste del design system

Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.
Mínimos de WCAG 2.2: 4.5 para texto (1.4.3) y 3.0 para
gráficos y bordes (1.4.11).

Resultado: **cumple**.

| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |
|---|---|---|---|---|---|---|---|
| claro | `tinta` | `panel` | #1C2128 sobre #FFFFFF | 16.18 | 4.5 | AA | Texto sobre panel |
| claro | `tinta` | `lienzo` | #1C2128 sobre #F3F4F6 | 14.71 | 4.5 | AA | Titular y texto sobre el lienzo |
| claro | `tintaSuave` | `panel` | #59616E sobre #FFFFFF | 6.25 | 4.5 | AA | Etiquetas sobre panel |
| claro | `tintaSuave` | `lienzo` | #59616E sobre #F3F4F6 | 5.68 | 4.5 | AA | Pie sobre el lienzo |
| claro | `bien` | `panel` | #1C7355 sobre #FFFFFF | 5.78 | 4.5 | AA | Varianza favorable, con signo y lado de barra |
| claro | `falla` | `panel` | #B83A28 sobre #FFFFFF | 5.72 | 4.5 | AA | Varianza desfavorable, con signo y lado de barra |
| claro | `aviso` | `panel` | #946000 sobre #FFFFFF | 5.34 | 4.5 | AA | Valor cerca de la meta |
| claro | `cabeceraTexto` | `cabecera` | #FFFFFF sobre #1C2128 | 16.18 | 4.5 | AA | Título de la cabecera y pestaña activa |
| claro | `cabeceraSuave` | `cabecera` | #A9BCEB sobre #1C2128 | 8.54 | 4.5 | AA | Subtítulo de la cabecera y pestañas inactivas |
| claro | `cabeceraSuave` | `cabecera` | #A9BCEB sobre #1C2128 | 8.54 | 3.0 | AA | Marca de la pestaña activa |
| claro | `cabecera` | `cabeceraTexto` | #1C2128 sobre #FFFFFF | 16.18 | 3.0 | AA | Letra del monograma sobre su círculo |
| claro | `sobreAccion` | `accion` | #FFFFFF sobre #2952B8 | 7.02 | 4.5 | AA | Texto de los botones |
| claro | `principal` | `panel` | #33373E sobre #FFFFFF | 11.95 | 3.0 | AA | Serie principal |
| claro | `serieSecundaria` | `panel` | #8A929E sobre #FFFFFF | 3.14 | 3.0 | AA | Serie de referencia |
| claro | `conector` | `panel` | #848D9A sobre #FFFFFF | 3.36 | 3.0 | AA | Conectores del puente |

## Cobertura

El PBIP (`.tmdl`, `.json` y `.svg`, sin `.pbi/`) usa 12 colores
distintos. Todo color que no es token tiene que estar en la lista de colores sin rol:

| Color | Por qué no es token |
|---|---|

Ningún otro color: los pares medidos son los colores que se pintan.

## Límites de la medición

- Se miden los pares declarados en los tokens. Un token pintado sobre un fondo que no
  está en la lista no se mide.
- No se mide lo que Power BI pinta solo, sin un color del reporte: resaltados, menús
  contextuales, encabezado de visuales, tooltips por defecto y barras de desplazamiento.
