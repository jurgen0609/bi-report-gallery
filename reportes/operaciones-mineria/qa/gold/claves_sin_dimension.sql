-- Propósito : toda clave de un hecho existe en su dimensión y ninguna va vacía.
-- Entradas  : los hechos y las dimensiones de gold de minería.
-- Salidas   : una fila por relación con filas sin dimensión; sin filas, la prueba pasa.
WITH Clave AS (
    SELECT
        'hecho_ciclo.IdTurno' AS Relacion
        , IdTurno IN (SELECT trn.IdTurno FROM dim_turno AS trn) AS Existe
    FROM hecho_ciclo
    UNION ALL
    SELECT
        'hecho_ciclo.IdEquipo' AS Relacion
        , IdEquipo IN (SELECT eqp.IdEquipo FROM dim_equipo AS eqp) AS Existe
    FROM hecho_ciclo
    UNION ALL
    SELECT
        'hecho_ciclo.IdPala' AS Relacion
        , IdPala IN (SELECT eqp.IdEquipo FROM dim_equipo AS eqp) AS Existe
    FROM hecho_ciclo
    UNION ALL
    SELECT
        'hecho_ciclo.IdDestino' AS Relacion
        , IdDestino IN (SELECT dst.IdDestino FROM dim_destino AS dst) AS Existe
    FROM hecho_ciclo
    UNION ALL
    SELECT
        'hecho_estado.IdEquipo' AS Relacion
        , IdEquipo IN (SELECT eqp.IdEquipo FROM dim_equipo AS eqp) AS Existe
    FROM hecho_estado
    UNION ALL
    SELECT
        'hecho_estado.IdCategoria' AS Relacion
        , IdCategoria IN (SELECT cat.IdCategoria FROM dim_categoria AS cat) AS Existe
    FROM hecho_estado
    UNION ALL
    SELECT
        'hecho_estado.IdCausa' AS Relacion
        , IdCausa IN (SELECT cau.IdCausa FROM dim_causa AS cau) AS Existe
    FROM hecho_estado
    UNION ALL
    SELECT
        'hecho_estado_corte.IdCausa' AS Relacion
        , IdCausa IN (SELECT cau.IdCausa FROM dim_causa AS cau) AS Existe
    FROM hecho_estado_corte
    UNION ALL
    SELECT
        'hecho_plan_hora.IdPala' AS Relacion
        , IdPala IN (SELECT eqp.IdEquipo FROM dim_equipo AS eqp) AS Existe
    FROM hecho_plan_hora
    UNION ALL
    SELECT
        'hecho_accion.IdRegla' AS Relacion
        , IdRegla IN (SELECT reg.IdRegla FROM dim_regla AS reg) AS Existe
    FROM hecho_accion
    UNION ALL
    SELECT
        'dim_causa.IdCategoria' AS Relacion
        , IdCategoria IN (SELECT cat.IdCategoria FROM dim_categoria AS cat) AS Existe
    FROM dim_causa
)

SELECT
    Relacion
    , COUNT(*) AS Filas
FROM Clave
-- Una clave vacía da NULL y también cuenta como falla.
WHERE Existe IS NOT TRUE
GROUP BY Relacion
