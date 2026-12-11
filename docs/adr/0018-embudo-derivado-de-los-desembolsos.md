# ADR 0018: el embudo de solicitudes se deriva de los desembolsos de V1, que no cambian

- Estado: aceptada
- Fecha: 2026-12-11
- Tramo: V3 Comercial, R2

## Contexto

Comercial necesita las solicitudes que hay detrás de los desembolsos de Plenabank. Finanzas ya está publicado y sus 12
Parquet de gold tienen huella ([ADR 0008](0008-totales-primero-y-huella-del-gold.md)): sumar el embudo no puede mover
un byte de ellos. La [spec](../../reportes/comercial-banca/spec.md), secciones 8 y 11, fija las tasas y los plazos, y
deja a este ADR la regla de reparto de lo que no se desembolsa y la del arranque.

## Decisión

[solicitudes.py](../../generadores/banca/solicitudes.py) lee el hecho desembolso ya generado y usa un flujo aleatorio
propio por producto (`solicitud.0` a `solicitud.3`). Las fechas se manejan como posiciones en el eje de días hábiles de
`dim_fecha`, que empieza el 02/12/2024.

1. **Hacia atrás desde cada operación.** Se sortean el plazo de aprobación a desembolso y la respuesta, y de ellos
   salen las fechas de decisión e ingreso. La respuesta usa las tasas de 2026 si con ellas el ingreso cae en 2026; si
   no, las de 2025 con los mismos uniformes. En el cambio de año, unas 232 solicitudes esperadas de MYPE y Consumo
   (0.01 % del total) quedan con ingreso en 2026 y la probabilidad de «dentro del estándar» de 2025.
2. **Arranque (D18).** Las operaciones cuyo ingreso caería antes del 02/12/2024 repiten el sorteo de los dos plazos
   hasta caber: es la distribución de la spec condicionada a caber.
3. **Cola del final.** Cada día hábil posterior al corte repite un día de setiembre de 2026, con sus operaciones, en
   orden y en ciclo, hasta el plazo máximo del producto. Quedan las que ingresan hasta el 30/09, como «Aprobada por
   desembolsar al corte» o «En evaluación al corte».
4. **Reparto de lo que no se desembolsa.** Por producto y mes de ingreso, las convertidas (desembolsadas y cola) fijan
   cuántas aprobadas sin desembolso, rechazadas y desistidas hay, redondeadas por mes. Cada una copia ejecutivo,
   agencia, segmento y día de ingreso de una convertida de su mes elegida al azar con reposición. Así el peso de cada
   ejecutivo y día es el de sus desembolsadas.
5. **Cohorte de diciembre de 2024 (D19).** Sigue la regla 4 con las tasas de 2025 y sin cola.
6. **Fechas que no se guardan (D20).** La aprobada que no convierte y la desistida sortean su fecha como las demás; si
   cae después del corte, cambian de estado.

Las cifras C10 a C14 van en `totales_embudo` del manifiesto y en la vista `banca_cifras_embudo`, aparte de las de
Finanzas. La tabla `parametro_solicitud` del raw lleva los supuestos con los que dbt prueba rangos y estándares; no
sale al gold.

Medido con la semilla 20260930:

| Medida | Valor |
|---|---|
| Solicitudes en `hecho_solicitud` | 2,295,967 |
| Filas de `hecho_solicitud_dia` | 1,160,243 |
| Cohorte de diciembre de 2024 | 9,998 solicitudes, 5,543 desembolsadas |
| Operaciones de Hipotecario de 2025 que no caben en el primer sorteo (esperadas) | 445 de 8,386 |
| Hipotecario 2025, desembolsadas dentro del estándar: sin condicionar y condicionado | 88.00 % y 88.74 % |
| Hipotecario 2025, días de respuesta de las desembolsadas: sin condicionar y condicionado | 10.96 y 10.80 |
| Hipotecario, cohorte de 2025 dentro del estándar (C13) | 88.10 % contra 88 % |

## Alternativas

- Regenerar el sector con las solicitudes primero: movería los 12 Parquet de Finanzas y obligaría a recuadrarlo.
- Cifras del embudo en `totales`: el overlay «Origen y cifras de control» de Finanzas tiene una fila por cada total
  del manifiesto, y habría que cambiar un reporte publicado.
- Cola con el ritmo promedio de cada ejecutivo y un sorteo por día: más azar, sin un dato nuevo que lo sostenga.
- Repartir lo que no se desembolsa por restos mayores entre ejecutivos y días: con celdas de 0 a 2 operaciones, casi
  todo sería residuo.

## Consecuencias

Cambiar la semilla o las tasas mueve `solicitud.parquet` y las huellas del embudo, y no las de Finanzas. Una prueba de
dbt por cifra y una prueba negativa cuidan el enlace con los desembolsos. El generador de banca produce 2.3 millones de
filas más y el gold suma 3 archivos.
