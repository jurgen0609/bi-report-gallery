# ADR 0024: los tokens se componen en capas, la paleta es de la empresa y las cifras llevan huella

- Estado: aceptada
- Fecha: 2026-12-14
- Tramo: rediseño visual, F1

## Contexto

`reportes/<reporte>/diseno/tokens.json` era una copia a mano del archivo de su nivel, y el color iba por nivel:
dos reportes de empresas distintas llevaban el mismo azul. El rediseño visual da a cada empresa ficticia su
paleta y a cada reporte su dirección de arte, y toca colores, titulares y visuales sin que ninguna cifra cambie.

## Decisión

**Capas.** `herramientas/componer_tokens.py` une, en este orden, y la capa posterior manda:

| Capa | Archivo | Aporta |
|---|---|---|
| Base | `diseno/base/tokens.json` | escala, tipografía, radios, colores de estado por modo y los tokens del sistema nuevo |
| Nivel | `diseno/<nivel>/capa.json` | densidad, tamaños y alturas según la audiencia |
| Marca | `diseno/marcas/<marca>/marca.json` | colores, pares de contraste y, en una empresa, nombre, monograma y semilla |
| Estilo | `reportes/<reporte>/diseno/estilo.json` | qué nivel y qué marca usa, y su dirección de arte (modo y superficie) |

`reportes/<reporte>/diseno/tokens.json` y `diseno/<nivel>/tokens.json` son derivados: no se editan. El
compositor no escribe nada si un par no da AA, y la capa `diseno` del gate exige los derivados al día.

**Marcas.** Hay una por empresa (Plenabank, Brezania, Cuprandes y la de P1) y una de transición por nivel, con los
colores de antes del rediseño. Cada reporte apunta a la de transición hasta que se reconstruye, con la superficie
`vigente`, que no suma los tokens del sistema nuevo (negrita, peso de la cifra y elevación). Así los derivados de
esta migración son iguales byte a byte a las copias que reemplazan.

**Huella de cifras.** `herramientas/huella_medidas.py` registra en `qa/huella-medidas.json` un sha256 por cada
medida, columna calculada y tabla calculada de la que dependen las consultas `qa/*.dax`. La capa `cifras` del
gate falla si alguno cambia, aparece o desaparece. Las medidas de presentación (nombre con `Titular`, o que
empieza con `HTML ` o `CO `) se recorren para seguir sus dependencias, pero su texto no entra en la huella: el
rediseño las cambia y sus textos los sigue cuadrando la capa `cuadre_modelo`.

## Alternativas

- **Editar cada `tokens.json` a mano:** 10 copias que divergen y ningún lugar donde cambiar una paleta.
- **Paleta por nivel:** cada reporte es otra empresa.
- **Exigir la huella del TMDL completo:** ya existe en el cuadre y cambia con cualquier color, así que no dice si
  cambió una cifra.
- **Comparar solo las medidas que la consulta nombra:** una dependencia alterada cambia la cifra sin ser nombrada.

## Consecuencias

Cambiar un color, un tamaño o una paleta es editar una capa y correr el compositor. Un cambio de cifra a propósito
se registra con `python -m herramientas.huella_medidas --registrar`, y el diff de la huella dice qué medidas
cambiaron. Las marcas de empresa todavía no tienen los roles que piden el tema y el chrome (cabecera, serie
principal y otros): se definen en el diseño de cada reporte. La capa `cifras` corre en los dos niveles del CI.
