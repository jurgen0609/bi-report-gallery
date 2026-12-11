# ADR 0020: Los modelos de Comercial y Finanzas se mantienen conformes con una prueba

- Estado: aceptada
- Fecha: 2026-12-11
- Tramo: V3 Comercial, R4

## Contexto

El ADR 0017 deja a Finanzas y Comercial con un modelo cada uno y las tablas comunes copiadas. Una copia se desvía sin
que nadie lo note: una columna con otro tipo, una medida con otra expresión. Los dos reportes se publican por
separado, así que una desviación aparece como dos cifras distintas para la misma pregunta.

## Decisión

`reportes/comercial-banca/modelo/conformidad.json` declara la base (`finanzas-banca`), las tablas compartidas y lo que
Comercial agrega. `herramientas/conformidad_modelos.py` compara los dos modelos y corre en la capa `reporte` del gate
para todo reporte que tenga ese archivo:

- Cada tabla compartida usa el mismo Parquet en su partición.
- Cada columna de Finanzas está en Comercial con el mismo `dataType`, `formatString`, `sortByColumn`, `summarizeBy` e
  `isHidden`. Comercial no tiene columnas fuera de las de Finanzas y de las que declara en `agrega` (`IdAgencia` en
  `Plan` y `Cartera`; `IdAgencia` e `IdEjecutivo` en `Desembolso`; `AnioIso`, `SemanaIso` y `ClaveSemana` en `Fecha`).
- Las relaciones de Finanzas entre tablas compartidas existen en Comercial.
- Las medidas con el mismo nombre en los dos modelos (`Desembolsos Monto`, `Desembolsos Cantidad`, `Meta Desembolsos`,
  `Meta Saldo Colocaciones` y `Saldo Cartera`) tienen la misma expresión, con los espacios normalizados, y el mismo
  `formatString`. La carpeta y la visibilidad pueden cambiar.

Una medida propia de Comercial no puede llevar el nombre de una de Finanzas con otra expresión: `Desembolsos Año
Anterior` y `Desembolsos Operaciones Año Anterior` de Comercial se llaman `Desembolsos Semana Año Anterior` y
`Desembolsos Operaciones Semana Año Anterior` porque Finanzas ya usa los primeros nombres para el cierre de mes.

## Excepciones del BPA

La copia exacta de Finanzas arrastra cuatro columnas que Comercial no usa. Se anotan con `UNNECESSARY_COLUMNS` y no se
quitan, porque quitarlas rompe la conformidad: `Rubro[Tipo]`, `Rubro[EsTotal]`, `Cartera[Estado]` y
`Cartera[SaldoProvisiones]`.

## Alternativas

- Un modelo compartido: descartado en el ADR 0017 por la prueba 3 de Publish to Web.
- Copiar las tablas sin prueba: la desviación se descubre cuando una cifra de los dos reportes no coincide.
- Quitar las cuatro columnas de la copia de Comercial: rompe la regla de que cada columna de Finanzas existe en
  Comercial y obliga a excepciones en la prueba.

## Consecuencias

- Cambiar una tabla o una medida común en un reporte obliga a cambiarla en el otro, o la capa `reporte` falla.
- La prueba no compara anotaciones: las excepciones del BPA de la copia no la afectan.
