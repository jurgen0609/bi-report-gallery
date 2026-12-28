-- Propósito : entrega los ciclos de camión con la rampa de su ruta.
-- Entradas  : ciclo y dim_destino.
-- Salidas   : la tabla hecho_ciclo; una fila por ciclo que terminó su carga.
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
FROM ciclo AS cic
INNER JOIN dim_destino AS des
    ON cic.IdDestino = des.IdDestino
