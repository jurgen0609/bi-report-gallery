-- Propósito : cada hecho derivado tiene una fila por su grano, y el estado al corte está completo.
-- Entradas  : los hechos de tiempo, estado al corte, acción y plan, y las dimensiones de turno, hora y equipo.
-- Salidas   : una fila por clave repetida o por conteo distinto; sin filas, la prueba pasa.
SELECT
    'tiempo_hora' AS Hecho
    , COUNT(*) AS Filas
FROM {{ ref('mineria_hecho_tiempo_hora') }}
GROUP BY IdTurno, IdHora, IdEquipo, IdCategoria, IdCausa
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'estado_corte' AS Hecho
    , COUNT(*) AS Filas
FROM {{ ref('mineria_hecho_estado_corte') }}
GROUP BY IdTurno, IdHora, IdEquipo
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'accion' AS Hecho
    , COUNT(*) AS Filas
FROM {{ ref('mineria_hecho_accion') }}
GROUP BY IdTurno, IdHora, IdEquipo, IdRegla
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'plan_hora' AS Hecho
    , COUNT(*) AS Filas
FROM {{ ref('mineria_hecho_plan_hora') }}
GROUP BY IdTurno, IdHora, IdPala
HAVING COUNT(*) > 1
UNION ALL
-- Una fila de estado al corte por turno, hora y equipo.
SELECT
    'estado_corte incompleto' AS Hecho
    , COUNT(*) AS Filas
FROM {{ ref('mineria_hecho_estado_corte') }}
HAVING
    COUNT(*) <> (SELECT COUNT(*) FROM {{ ref('mineria_dim_turno') }})
    * (SELECT COUNT(*) FROM {{ ref('mineria_dim_hora') }})
    * (SELECT COUNT(*) FROM {{ ref('mineria_dim_equipo') }})
