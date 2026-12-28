-- Propósito : entrega los temas de la llamada (D53): estudios y pagos, solo estudios, solo pagos y otro.
-- Entradas  : ninguna; son 4 filas fijas, con el orden en que la página 1 las dibuja.
-- Salidas   : gold/educacion/dim_tema.parquet; una fila por tema.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/dim_tema.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Temas.Tema
    , Temas.Nombre
    , Temas.Detalle
    , Temas.Orden
FROM (
    VALUES
    ('ambos', 'Estudios y pagos', 'Unidades o evaluaciones, y pensión o deuda', 1)
    , ('estudios', 'Solo estudios', 'Unidades o evaluaciones del semestre', 2)
    , ('pagos', 'Solo pagos', 'Pensión, deuda o beca', 3)
    , ('otro', 'Otro', 'Ninguna de sus razones es de estudios ni de pagos', 4)
) AS Temas (Tema, Nombre, Detalle, Orden)
ORDER BY Temas.Orden
