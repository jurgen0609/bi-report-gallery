-- Propósito : entrega los ciclos de camión con la rampa de su ruta.
-- Entradas  : stg_mineria_ciclo y mineria_dim_destino.
-- Salidas   : gold/mineria/hecho_ciclo.parquet; una fila por ciclo que terminó su carga.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_ciclo.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    cic.IdTurno
    , cic.IdEquipo
    , cic.IdPala
    , cic.IdDestino
    , cic.IdHora
    , cic.Material
    , des.Rampa AS Ruta
    , cic.FechaHoraLlegadaPala
    , cic.FechaHoraInicioCarga
    , cic.FechaHoraFinCarga
    , cic.FechaHoraLlegadaDestino
    , cic.FechaHoraFinDescarga
    , cic.MinutosColaPala
    , cic.MinutosCarga
    , cic.MinutosAcarreo
    , cic.MinutosColaDestino
    , cic.MinutosDescarga
    , cic.MinutosRetorno
    , cic.Toneladas
FROM {{ ref('stg_mineria_ciclo') }} AS cic
INNER JOIN {{ ref('mineria_dim_destino') }} AS des
    ON cic.IdDestino = des.IdDestino
ORDER BY cic.IdTurno, cic.IdEquipo, cic.FechaHoraInicioCarga
