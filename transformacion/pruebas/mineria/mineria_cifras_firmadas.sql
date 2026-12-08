-- Propósito : las cifras exactas coinciden con las firmadas en la spec de minería, sección 9.
-- Entradas  : mineria_cifras.
-- Salidas   : una fila por cifra firmada que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c01_plan_turno_t', 76800)
    , ('c01_plan_turno_p01_t', 19200)
    , ('c01_plan_turno_p02_t', 19200)
    , ('c01_plan_turno_p03_t', 19200)
    , ('c01_plan_turno_p04_t', 19200)
    , ('c02_plan_corte_t', 44800)
    , ('c02_plan_corte_p01_t', 11200)
    , ('c02_plan_corte_p02_t', 11200)
    , ('c02_plan_corte_p03_t', 11200)
    , ('c02_plan_corte_p04_t', 11200)
    , ('c03_calendario_menor_min', 720)
    , ('c03_calendario_mayor_min', 720)
    , ('c03_calendario_periodo_min', 544320)
    , ('c04_plan_periodo_t', 2073600)
    , ('c06_equipos_turno_incompletos', 0)
    , ('c07_voladura_min', 1080)
    , ('c07_detencion_corte_min', 48)
    , ('c07_cambio_frente_corte_min', 30)
    , ('c07_limpieza_min', 20)
    , ('c07_mantenimiento_min', 720)
    , ('c07_refrigerio_min', 690)
    , ('c08_disponibilidad_corte_pct', 95.83)
    , ('c09_uso_corte_pct', 92.86)
    , ('c10_filas', 4)
)

SELECT
    frm.Codigo
    , frm.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS frm
LEFT JOIN {{ ref('mineria_cifras') }} AS cif
    ON frm.Codigo = cif.Codigo
WHERE frm.Valor IS DISTINCT FROM cif.Valor
