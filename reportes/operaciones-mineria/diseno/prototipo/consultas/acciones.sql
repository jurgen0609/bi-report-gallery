-- Propósito : trae la lista de acción del turno de referencia en cada hora de corte, con lo necesario para escribir
--             qué pasa y qué hacer en cada fila.
-- Entradas  : las vistas mineria_dim_turno, mineria_dim_equipo, mineria_dim_regla, mineria_dim_causa,
--             mineria_dim_destino, mineria_hecho_ciclo, mineria_hecho_estado_corte y mineria_hecho_accion.
-- Salidas   : una fila por hora de corte, equipo y regla que se cumple, ordenadas por prioridad. Las reglas se
--             evalúan en dbt (D6 de la spec): aquí solo se leen.
WITH Referencia AS (
    SELECT IdTurno
    FROM mineria_dim_turno
    WHERE EsReferencia
)

-- La rampa de un camión es la de su destino: cada camión lleva un solo material en el turno.
, RampaCamion AS (
    SELECT
        cic.IdEquipo
        , MIN(dst.Rampa) AS Rampa
        , MIN(dst.AcarreoEstandarMinutos) AS AcarreoEstandarMin
    FROM mineria_hecho_ciclo AS cic
    INNER JOIN Referencia AS tre
        ON cic.IdTurno = tre.IdTurno
    INNER JOIN mineria_dim_destino AS dst
        ON cic.IdDestino = dst.IdDestino
    GROUP BY cic.IdEquipo
)

SELECT
    acc.IdHora
    , acc.IdEquipo
    , equ.CodigoEquipo
    , equ.Tipo
    , rgl.CodigoRegla
    , rgl.Prioridad
    , rgl.Forma
    , rgl.Accion
    , cau.NombreCausa AS Estado
    , est.Lugar
    , acc.Minutos
    , acc.Camiones
    , acc.DesvioAcarreoPct
    , rmp.Rampa
    , rmp.AcarreoEstandarMin
    , STRFTIME(acc.FechaHoraFinPrevisto, '%H:%M') AS HoraFinPrevisto
FROM mineria_hecho_accion AS acc
INNER JOIN Referencia AS tre
    ON acc.IdTurno = tre.IdTurno
INNER JOIN mineria_dim_equipo AS equ
    ON acc.IdEquipo = equ.IdEquipo
INNER JOIN mineria_dim_regla AS rgl
    ON acc.IdRegla = rgl.IdRegla
INNER JOIN mineria_hecho_estado_corte AS est
    ON
        acc.IdTurno = est.IdTurno
        AND acc.IdHora = est.IdHora
        AND acc.IdEquipo = est.IdEquipo
INNER JOIN mineria_dim_causa AS cau
    ON est.IdCausa = cau.IdCausa
LEFT JOIN RampaCamion AS rmp
    ON acc.IdEquipo = rmp.IdEquipo
ORDER BY acc.IdHora, rgl.Prioridad, rgl.CodigoRegla, equ.CodigoEquipo
