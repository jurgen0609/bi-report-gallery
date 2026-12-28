-- Propósito : cifra C14, ninguna solicitud tiene fechas fuera de orden, de calendario o del corte,
--             ni una decisión o un desembolso que su estado no admita.
-- Entradas  : banca_cifras_embudo y banca_hecho_solicitud.
-- Salidas   : una fila por incumplimiento; sin filas, la prueba pasa.
SELECT Codigo AS Incumplimiento
FROM {{ ref('banca_cifras_embudo') }}
WHERE
    Codigo = 'c14_fechas_invalidas'
    AND Valor <> 0
UNION ALL
SELECT CodigoSolicitud AS Incumplimiento
FROM {{ ref('banca_hecho_solicitud') }}
WHERE
    (Estado IN ('Desistida en evaluación', 'En evaluación al corte')) <> (IdFechaDecision IS NULL)
    OR (IdFechaDecision IS NULL) <> (DiasRespuesta IS NULL)
    OR (Estado = 'Desembolsada') <> (IdFechaDesembolso IS NOT NULL)
    OR (Estado = 'Desembolsada') <> (IdDesembolso IS NOT NULL)
