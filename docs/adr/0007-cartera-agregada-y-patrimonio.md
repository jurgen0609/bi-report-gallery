# ADR 0007: la cartera es una foto mensual agregada y el patrimonio, un hecho aparte

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V1 Finanzas, R2

## Contexto

Plenabank tiene cerca del 10 % del crédito de las empresas bancarias. Una fila por crédito al cierre de cada mes
serían cerca de 30 millones de filas, que no caben en el CI ni en un modelo importado. El directorio lee además el
ROE, que necesita el patrimonio de cada cierre desde diciembre del año anterior.

## Decisión

- `hecho_cartera` tiene una fila por mes, agencia, ejecutivo, producto, segmento y estado, con saldo, número de
  créditos y saldo de provisiones. Son 312.480 filas de enero de 2025 a setiembre de 2026.
- `hecho_patrimonio` tiene una fila por mes y escenario, con el patrimonio de cierre y el dividendo del mes. Son 58
  filas. Empieza en diciembre de 2024, así que `dim_fecha` empieza el 2024-12-01.
- Los hechos mensuales usan en `IdFecha` el primer día del mes.
- Los montos van en millones de soles como `DECIMAL(18,4)`: la unidad mínima son 100 soles y las sumas son exactas.

Filas medidas de los demás hechos: 1.191.776 desembolsos, 78.225 filas de resultado y 185.580 de plan. La prueba
`banca_conteos_esperados` avisa si el volumen se aleja de estas cifras.

## Alternativas

- Una fila por crédito y mes: permite análisis de cosechas, que ninguna pregunta de la spec pide, a cambio de un
  volumen que no se puede construir en cada pull request.
- Calcular el patrimonio en DAX a partir de la utilidad: el saldo de apertura y los dividendos no salen del estado
  de resultados.
- Montos en soles como decimal con céntimos: más precisión de la que el reporte muestra y columnas más anchas.

## Consecuencias

La morosidad y la cobertura salen igual que con el detalle por crédito. No hay análisis de cosechas ni de
transiciones por crédito: las transiciones entre vencido y judicial existen solo en el generador. Los saldos de fin
de mes no se suman en el tiempo; las medidas del modelo toman el último mes del período.
