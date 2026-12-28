# Wireframe del reporte: retención de enfermería del Hospital Arvenia

Cada página responde preguntas de la [spec](../spec.md) y cada KPI de su sección 5 tiene una casa. Las
cifras de referencia son las del prototipo, que las lee de los Parquet del generador con
`herramientas/extraer_referencia.py` y las cuadra sin tolerancia con su manifiesto (39 de 39). Las decisiones de diseño son D16 a
D23 de la spec.

El diseño vive en `estilo.json`, `tokens.json`, `vega-config.json` y `chrome/` de esta carpeta, y el reporte lo recoge con sus
derivados.

## Dirección de arte

| Capa | Valor | Archivo |
|---|---|---|
| Marca | Arvenia: ciruela `accion` #853F63, tinta #291A21, lienzo #FAF4F6 | `estilo.json` |
| Modo | claro | ídem |
| Superficie | plana: cada bloque abre con un filete de `marcaTinta` de 2 px, sin caja ni sombra | ídem |
| Bloque de marca | la columna de indicadores, sobre `marcaTinta` #4E2138: el único fondo oscuro | ídem |
| Riel | íconos, 88 px, con las 2 páginas | `chrome/spec.json` |

**Silueta propia.** Planeamiento financiero abre con un puente y Seguimiento comercial, con 4 tarjetas y fotos; Producción de
mina y Deserción estudiantil son oscuros. Este reporte abre con una columna ciruela de alto
completo y una tabla donde cada servicio en foco lleva su cambio, su acción y su porqué en la misma fila.

## Lienzo y chrome comunes

1920x1080. El chrome es igual en las 2 páginas salvo la página activa. La navegación nativa va apagada
([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)).

| Zona | Posición | Contenido | Lo pinta Power BI |
|---|---|---|---|
| Riel | x 0 a 88 | monograma, «Arvenia» y las páginas «Salidas» (y 128) y «Reemplazo» (y 206), 72 x 62 desde x 8 | un botón transparente sobre cada página |
| Nombres | x 112, hasta el filete en x 432.5 | nombre de la página y, debajo, «Retención de enfermería de Arvenia» | nada |
| Titular | x 456.5, y 21, 1144.7 x 40 | una línea de 22 px | el texto, desde una medida |
| Filtros | y 80, alto 32; Año x 150.6, Mes x 309.9, Servicio x 531.8, Grupo x 792.5 | listas desplegables | el valor y la lista |
| Contexto | x 952, y 80, 944 x 32 | período, comparación y fecha de corte | el texto, desde una medida |
| Botones | y 24, alto 44; «Restablecer filtros» x 1625.2, 148; «¿Cómo leer?» x 1785.2, 110.8 | el dibujo | el marcador de cada uno (ADR 0025) |
| Contenido | x 112, y 128, 1784 x 916 | los bloques de cada página | todo |
| Pie | y 1064 | «Página N de 2» e «Información al 30/09/2026» | nada |

## Qué filtra a qué

| Al elegir | Cambia | No cambia |
|---|---|---|
| Año, Mes | todo: el mes cierra una ventana de 12 meses. Van de enero de 2025 a setiembre de 2026 | |
| Grupo | todo | |
| Servicio, en su filtro o con un clic en su fila | titular, indicadores, motivos, permanencia y reemplazo; otro clic en la fila lo quita | las 2 tablas por servicio siguen completas: su fila se marca y las demás se atenúan |
| «Restablecer filtros» | setiembre de 2026, todos los servicios y grupos | la página |

En la copia interna, la RLS deja a cada jefatura solo la fila de su servicio (D15).

## Reglas comunes

- **Notación:** actual en `accion`, año pasado en `contexto`. Verde y rojo solo en los chips, según si mejora o empeora, y siempre con un
  visto o un signo de admiración. Sin diferencia, «Igual que el año pasado», sin color.
- **Grupo chico:** con menos de 30 personas no hay rotación; con menos de 10 salidas, no hay motivos; con menos de 20 ingresos, no hay
  curva; con menos de 10 plazas cubiertas, no hay promedio de días. En su lugar va el conteo y «Grupo chico: no se concluye» (D4).
- **Superlativos (D19):** «donde más sube», «el más declarado» o «el mayor aumento» se comprueban vs todos. Con un empate, la frase lo dice.
- **Textos:** titular de 90 caracteres o menos, títulos de 40 o menos sin verbo ni mes, 60 palabras de prosa o menos por estado. Con
  un filtro se suma su nombre al título: «Motivos de salida: Medicina».
- **Cifras:** un decimal por debajo de 100 y ninguno desde 100, con K y M.

## Página 1. Salidas de personal

| Titular | Cuándo |
|---|---|
| «Salieron 25 personas más que el año pasado, y donde más sube es Medicina, con 15» | sube, y el primer servicio en foco es el que más sube |
| «Salieron 16 personas más que el año pasado, y en UCI salieron 4 más» | sube, pero otro servicio sube igual o más |
| «Salieron 2 personas menos que el año pasado, aunque en Pediatría salieron 2 más» | baja o queda igual, con un servicio en foco |
| «Salió 1 técnico menos que el año pasado» | sin servicios en foco |
| «En Medicina salieron 15 personas más que el año pasado, con 22.6 % de rotación» | un servicio elegido; sin la rotación si es un grupo chico |

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026) |
|---|---|---|---|---|---|
| Indicadores clave | x 112, y 128, 360 x 916 | 4 cifras con su chip; la rotación suma su línea de 12 meses con el tope punteado | HTML Content | K1, K2, K6, K10 | 154 salidas (+25); 17.2 % (+2.6 puntos, tope de 15 %); 46 en el primer año (+5); 1.1 M de soles (+172 K) |
| Salidas por servicio | x 496, y 128, 1400 x 916 | 10 filas de 74 px y el total: puntos unidos del año pasado al actual, cambio y rotación. Hasta 3 filas en foco siguen hasta x 1896 con su acción, su responsable y la parte de las salidas que la explica | HTML Content, con un botón por fila ([ADR 0033](../../../docs/adr/0033-tablas-por-servicio-con-boton-por-fila.md)) | K3 | Medicina 18 a 33, 22.6 %; Emergencia 19 a 29, 22.6 %; UCI 16 a 23, 25.7 % |
| Motivos de salida | x 1196, y 454, 700 x 590 | barra por motivo con la raya del año pasado, cantidad, cambio y responsable; en color fuerte, el más declarado | HTML Content | K4 | Otra oferta laboral 41 (+9); Horario y turnos 39 (+12); Sueldo 23 (+3) |

**Acciones del corte:** Medicina, «Revisar el rol de turnos», Enfermería (16 de 33); Emergencia, «Comparar el sueldo con el mercado», RRHH
(15 de 29); UCI, «Alargar la tutoría de cada ingreso», Enfermería (10 de 23). Sin foco, ese espacio dice «Ningún servicio con 10 salidas o
más sube vs el año pasado».

## Página 2. Permanencia y reemplazo

| Titular | Cuándo |
|---|---|
| «De cada 100 que ingresan, 72 siguen a los 12 meses, vs 78 del grupo anterior» | sin servicio elegido |
| «Siguen a los 12 meses 15 de los 22 que ingresaron en Medicina, vs 17 de 23 antes» | un servicio con 20 ingresos o más en los 2 grupos |
| «Siguen a los 12 meses 5 de los 7 que ingresaron en Oncología» | un servicio con menos |

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026) |
|---|---|---|---|---|---|
| Permanencia del personal nuevo | x 112, y 128, 1180 x 440 | 2 curvas de 0 a 12 meses con la franja entre ellas, rótulos a los 3 y 12 meses que no se pisan (el de la serie más alta va arriba; a los 12, con 18 px de separación como mínimo) y una guía a los 6, «Vence el primer contrato»; eje desde 50 | Deneb | K5 | 141 ingresos: 87.9 vs 91.6 a los 3 meses y 71.6 vs 77.9 a los 12 |
| La misma, grupo chico | ídem | una marca por persona a los 3, 6 y 12 meses (D21) | HTML Content | K5 | Oncología: 6, 5 y 5 de 7 |
| Reemplazo de personal | x 1316, y 128, 580 x 440 | 3 cifras y 3 barras por banda de días (D20) | HTML Content | K7, K8, K9 | 20 plazas; 52.1 días (+6.7), 7.1 sobre el estándar de 45; 60 contratos: 17, 23 y 20 |
| Salidas, plazas y contratos por servicio | x 112, y 592, 1784 x 452 | 10 filas y el total: 4 tramos de antigüedad con más color donde hay más salidas (40 % como máximo, para que el número pase AA), plazas, días en barra vs la raya de 45 y contratos por banda | HTML Content, con un botón por fila (ADR 0033) | K6 a K9 | más de 3 años, 79 salidas (+16) |

## Paginado. Contratos por vencer

`paginado.html`, A4 horizontal, de uso interno: muestra códigos de persona. Titular, línea de contexto y una tabla por
vencimiento dentro de cada servicio, con su subtotal en el encabezado del grupo. Un servicio no se parte entre hojas; el encabezado de
columnas y el número de página se repiten. La barra marca los contratos que vencen en 30 días o menos.

| Etapa | Decisión si la persona continúa | Contratos |
|---|---|---|
| Primer contrato | Renovar por 12 meses | 38 |
| Renovación | Pasar a indeterminado | 22 |

## Ayuda

«¿Cómo leer?» abre un panel de 440 px a la derecha con 4 entradas numeradas; sus marcadores van sobre la esquina de cada bloque, sin tapar
su título. Explica la rotación, el orden de los servicios, qué es un motivo declarado, el costo estimado, los 2 grupos de ingreso y
cada marca de grupo chico.
