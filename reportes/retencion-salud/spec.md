# Spec V5: Retención del personal de enfermería del Hospital Arvenia

Estado: **firmada por Jurgen** (2026-12-25). Construido: el origen de datos, con sus valores congelados, la
[marca](../../diseno/marcas/arvenia/marca.json), el [diseño](diseno/wireframe.md) y la carga en Microsoft Fabric hasta gold
([README](README.md)). El modelo, su RLS y el reporte de Power BI no están construidos.

## 1. Problema y alcance

Un hospital pierde personal de enfermería y se entera tarde. RRHH mira un porcentaje anual de rotación; enfermería mira los turnos
que no logra cubrir. Ninguno ve en qué servicio se concentra el aumento, por qué se va la gente ni cuánto dura quien recién llega.
Las dos jefaturas se reúnen una vez al mes y necesitan salir con acciones que tengan dueño.

**Dentro del alcance**

- Datos sintéticos de 57 meses, un origen transaccional, sus capas en Microsoft Fabric, un modelo de Power BI y un reporte táctico
  de 2 páginas.
- Salidas, rotación, motivos, permanencia del personal nuevo, plazas por cubrir, contratos por vencer y costo estimado de reemplazo.
- Uso interno: RLS dinámica por servicio, un reporte paginado de contratos por vencer y un aviso mensual.
- Copia pública del reporte, en import y sin RLS.

**Fuera del alcance (camino de crecimiento, se documenta y no se construye)**

- Traslados internos entre servicios (D8) y turnos programados (D9).
- Riesgo de salida por persona, y cualquier dato de edad, sexo o salud (D7).
- Varias sedes, y planilla y sistema de contratos reales.

## 2. Empresa ficticia

**Hospital Arvenia**, un hospital privado con 10 servicios y cerca de 900 personas entre enfermeras y técnicos de enfermería. Ninguna
cifra, estructura ni nombre viene de un hospital real. El 2026-12-25 la búsqueda web no mostró ningún hospital ni clínica con ese
nombre. Existen una agencia de diseño en Alemania y una solicitud de marca de muebles en Estados Unidos, ajenas a este caso. No se
consultaron el directorio de establecimientos de salud del Perú ni el registro de marcas.

| Servicio | Dotación prevista | Enfermeras | Técnicos |
|---|---|---|---|
| Medicina | 150 | 85 | 65 |
| Emergencia | 130 | 80 | 50 |
| Cirugía | 120 | 70 | 50 |
| UCI | 90 | 56 | 34 |
| Maternidad | 90 | 52 | 38 |
| Centro quirúrgico | 80 | 48 | 32 |
| Pediatría | 70 | 42 | 28 |
| Neonatología | 60 | 38 | 22 |
| Oncología | 60 | 36 | 24 |
| Consulta externa | 50 | 15 | 35 |
| **Total** | **900** | **522** | **378** |

**Marca:** ciruela sobre blanco, semilla 350, monograma «A», estados de la base. Sus 14 pares cumplen AA. En deuteranopia el ciruela
se acerca al verde de «bien»: toda cifra con color lleva además signo o símbolo.

## 3. Audiencia, nivel y ritmo

| Aspecto | Definición |
|---|---|
| Audiencia | Jefatura de RRHH y dirección de enfermería, juntas; cada jefatura de servicio ve lo suyo |
| Nivel | Táctico, en modo claro |
| Ritmo | Mensual, con el mes cerrado |
| Interacción | Cuatro filtros que valen en las 2 páginas: Año, Mes, Servicio y Grupo |
| Prueba de los 5 segundos | «¿Se va más gente que el año pasado y dónde?» se responde sin un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | Decide | KPI | Página |
|---|---|---|---|---|---|
| P1 | ¿Se va más gente que el año pasado y que el tope? | Activar un plan de retención o mantener el ritmo | RRHH | K1, K2 | Salidas de personal |
| P2 | ¿Qué servicios explican las salidas de más? | Por dónde empezar | Las dos | K3 | Salidas de personal |
| P3 | ¿Por qué se van? | Cambiar horarios y acompañamiento, o revisar sueldo y contrato | Las dos | K4 | Salidas de personal |
| P4 | ¿En qué momento se van? | Reforzar los primeros meses o la línea de carrera | Enfermería | K5, K6 | Permanencia y reemplazo |
| P5 | ¿Cuánto tarda y cuesta reemplazarlos? | Anticipar la convocatoria | RRHH | K7, K8, K10 | Las dos páginas |
| P6 | ¿Qué contratos vencen en 90 días? | Renovar a tiempo | Las dos | K9 | Permanencia y reemplazo |

## 5. KPIs

En todos, **F** es el último día del mes elegido y la **ventana** son los 12 meses que terminan en F. El **año anterior** es la misma
ventana corrida 12 meses.

| # | KPI | Definición | Base |
|---|---|---|---|
| K1 | Salidas | Personas con fecha de salida en la ventana. Cuentan todas, también el contrato no renovado (D3) | NSI cuenta salidas voluntarias e involuntarias, sin traslados internos ni personal temporal |
| K2 | Rotación | Salidas de la ventana / promedio de sus 12 dotaciones de fin de mes. Tope: 15 % | Fórmula de NSI, salidas entre promedio de empleados. El promedio de 12 cierres y el tope son convención propia |
| K3 | Salidas de más | Salidas de la ventana − salidas del año anterior, en personas | ADR 0028: el foco va por tamaño |
| K4 | Salidas por motivo | K1 por el motivo que la persona declara al irse. No es una causa probada | Convención propia; lista en la sección 9 |
| K5 | Permanencia al mes k | De quienes ingresaron en la ventana que terminó 12 meses antes de F, cuántos de cada 100 seguían k meses después de su ingreso, con k de 0 a 12 | Convención propia: solo grupos con 12 meses cumplidos (D5) |
| K6 | Salidas por antigüedad | K1 en 4 tramos según el tiempo entre ingreso y salida | Convención propia; NSI también publica salidas por antigüedad |
| K7 | Plazas por cubrir | Plazas abiertas hasta F y sin cubrir en F | Convención propia |
| K8 | Días para cubrir una plaza | Promedio de días calendario entre apertura y cobertura, de las plazas cubiertas en la ventana. Estándar: 45 días | Supuesto del hospital |
| K9 | Contratos por vencer | Contratos vigentes en F, de personas vigentes, que vencen entre F + 1 y F + 90 días | Convención propia |
| K10 | Costo estimado de reemplazo | Suma, por cada salida de la ventana, de selección, sobretiempo e inducción según su grupo (sección 9) | Supuesto escrito. Siempre se rotula «estimado» |

**Reglas de fecha, iguales en Python, T-SQL y DAX**

- **Vigente en F:** ingresó hasta F, y no tiene fecha de salida o es posterior a F. Quien sale el día F ya no cuenta en F.
- **Sumar meses** a una fecha conserva el día; si el mes de destino no lo tiene, toma su último día.
- **Sigue al mes k:** no tiene salida, o su salida es posterior al ingreso más k meses.
- **Tramos de antigüedad:** «Hasta 3 meses» si la salida es hasta el ingreso más 3 meses; «3 a 12 meses», hasta 12; «1 a 3 años», hasta
  36; «Más de 3 años», el resto. Son los mismos bordes de K5: quien sale en los 2 primeros tramos no sigue al mes 12.
- **Contrato vigente en F:** inicio ≤ F ≤ fin efectivo, o sin fin. El fin efectivo es el menor entre vencimiento y salida.
- **Plaza abierta en F:** apertura ≤ F, sin cobertura o con cobertura posterior a F. La plaza se abre el día de la salida.

**Ejemplo, setiembre de 2026.** Salidas del 01/10/2025 al 30/09/2026, vs 01/10/2024 al 30/09/2025. Permanencia de quienes ingresaron
del 01/10/2024 al 30/09/2025, vs 01/10/2023 al 30/09/2024. Contratos que vencen del 01/10/2026 al 29/12/2026.

**Mínimo de casos (D4), fijado antes de ver los datos**

| Lectura | Desde | Por debajo |
|---|---|---|
| Rotación (K2) | 30 personas de dotación promedio | Se muestran las salidas en personas, sin porcentaje, con «grupo chico: no se concluye» |
| Permanencia (K5) | 20 ingresos en el grupo | Se muestra «9 de 12 siguen», sin porcentaje ni curva, con la misma marca |
| Motivos (K4) y acción | 10 salidas en la ventana | Se muestra solo el total. El motivo de 1 o 2 personas las señalaría |
| Días para cubrir una plaza (K8) | 10 plazas cubiertas en la ventana | Se muestra cuántas se cubrieron, sin promedio |

Los conteos (salidas, antigüedad, plazas y contratos) se muestran siempre. La comparación de un porcentaje o un promedio con el año
anterior pide el mínimo en las 2 ventanas. Con 20 ingresos, una persona mueve 5 puntos: la marca evita leer
eso como un cambio.

**Foco y acción (ADR 0028)**

1. Entran los servicios con salidas de más y con 10 salidas o más, ordenados por K3. Se listan hasta 3. En un empate manda el orden de
   la tabla de la sección 2.
2. La acción sale del grupo con más salidas entre los 5 motivos que dependen del hospital y las salidas del primer año. En un
   empate manda el orden de esta tabla.
3. Sin servicios con salidas de más, la frase dice que no los hay y no lleva acción.
4. La frase nombra al servicio con sus personas de más. No las divide entre el aumento del hospital, porque unos servicios suben y
   otros bajan.

| Grupo mayor | Acción | Responsable |
|---|---|---|
| Horario y turnos | Revisar el rol de turnos | Enfermería |
| Otra oferta laboral | Comparar el sueldo con el mercado | RRHH |
| Sueldo | Revisar la escala salarial | RRHH |
| Contrato no renovado | Decidir antes las renovaciones | Las dos |
| Jefatura y equipo | Conversar con el equipo y su jefatura | Enfermería |
| Salidas del primer año | Alargar la tutoría de cada ingreso | Enfermería |

«Las dos» se lee en pantalla «RRHH y enfermería». La redacción es la de D16.

## 6. Tiempo

- **Historia:** movimientos del 01/01/2022 al 30/09/2026, 57 meses, más la foto de apertura del 31/12/2021.
- **Se elige** de enero de 2025 a setiembre de 2026. Enero de 2025 ya tiene su año anterior completo: sus salidas van desde febrero de
  2023, y la permanencia del año anterior usa ingresos desde febrero de 2022.
- **Corte:** 30/09/2026. El reporte abre en setiembre de 2026.
- **Todo es de meses cerrados.** Ninguna cifra usa un mes en curso.

## 7. Hechos y grano

| Hecho | Una fila es | Fecha | Servicio | Grupo | Persona | Antigüedad | Motivo |
|---|---|---|---|---|---|---|---|
| `hecho_movimiento` | Un ingreso o una salida | del evento | ✓ | ✓ | ✓ | ✓ | ✓ |
| `hecho_dotacion_mes` | Una persona vigente a fin de mes | fin de mes | ✓ | ✓ | ✓ | ✓ | |
| `hecho_plaza` | Una plaza, con apertura y cobertura | apertura | ✓ | ✓ | | | |
| `hecho_contrato` | Un contrato, con inicio, vencimiento y fin efectivo | inicio | ✓ | ✓ | ✓ | | |

| Dimensión | Filas | Contenido |
|---|---|---|
| `dim_fecha` | Un día, del 01/01/2010 al 31/12/2027 | Cubre los ingresos antiguos y los vencimientos posteriores al corte |
| `dim_servicio` | 10 | Orden de la sección 2 |
| `dim_grupo` | 2 | Enfermeras y Técnicos |
| `dim_persona` | Una por persona | Código sintético y fecha de ingreso. Sin nombre, edad, sexo ni salud |
| `dim_antiguedad` | 4 | Tramos de K6 |
| `dim_motivo` | 7 y «No corresponde» | Motivo, responsable y si da acción. «No corresponde» es para los ingresos |

**Reglas de modelado**

- **La dotación es una foto:** se promedia entre meses y nunca se suma.
- **Una salida lleva su costo** en 3 columnas (selección, sobretiempo e inducción). Un ingreso lleva 0.
- **La foto de apertura** trae la dotación, el contrato vigente y las plazas abiertas al 31/12/2021. Los ingresos anteriores a 2022 no
  son movimientos: viven como fecha en `dim_persona`.
- **Cada ingreso cubre una sola plaza** del mismo servicio y grupo, y su fecha es la de cobertura.
- **El modelo es propio** y no comparte tablas con los otros reportes. La copia interna y la pública usan las mismas medidas, y una
  prueba lo exige.

## 8. Gobierno del dato

### Glosario de datos críticos

| Término | Definición | Responsable | Regla (abajo) |
|---|---|---|---|
| Dotación | Personas vigentes al cierre del mes | RRHH | R2, R9 |
| Ingreso | Primer día de trabajo de una persona | RRHH | R2, R3 |
| Salida | Último día de trabajo, por cualquier motivo | RRHH | R3, R9 |
| Motivo de salida | Lo que la persona declara al irse. «No declarado» es un valor válido y visible | RRHH | R8 |
| Servicio | Área donde trabaja la persona. Una sola por persona en este alcance | Enfermería | R2, R7 |
| Grupo | Enfermeras o Técnicos | RRHH | R2 |
| Plaza | Puesto por cubrir, desde la salida o la ampliación hasta el ingreso | RRHH | R10 |
| Contrato | Vínculo con inicio y, si es a plazo fijo, vencimiento | RRHH | R4, R5, R6 |
| Rotación | K2 | RRHH | R9 |
| Permanencia | K5 | Enfermería | R3 |

En el texto visible se dice «salida» y no «cese», «grupo de ingreso» y no «cohorte», «plaza por cubrir» y no «vacante».

### Reglas de calidad

Se miden en cada carga mensual, sobre el mes cerrado. **Cuarentena** aparta la fila con su motivo hasta que el origen la corrige.

| # | Dimensión | Regla | Umbral | Qué pasa | Bloquea | Responsable |
|---|---|---|---|---|---|---|
| R1 | Unicidad | Cada persona, contrato y plaza aparece una vez por carga | 0 repetidos después de limpiar | La copia exacta se quita y se cuenta; con datos distintos, cuarentena | Sí, si queda alguno | Datos |
| R2 | Completitud | Toda persona tiene servicio, grupo y fecha de ingreso | 0 vacíos | Cuarentena | Sí, desde 1 % de la carga | RRHH |
| R3 | Validez | La salida no es anterior al ingreso ni posterior al mes de la carga | 0 casos | Cuarentena | Sí, desde 1 % de la carga | RRHH |
| R4 | Integridad | Todo contrato pertenece a una persona de la planilla | 0 casos | Cuarentena | Sí, desde 1 % de la carga | RRHH |
| R5 | Consistencia | Una persona no tiene 2 contratos vigentes el mismo día | 0 casos | Cuarentena del contrato nuevo | Sí, desde 1 % de la carga | RRHH |
| R6 | Consistencia | Toda persona vigente tiene un contrato vigente | 99 % o más | Aviso | No | RRHH |
| R7 | Consistencia | El servicio de una persona no cambia entre cargas | 0 casos | Aviso; se conserva el servicio anterior | No | Enfermería |
| R8 | Validez | El motivo está en la lista, y «No declarado» no pasa de 10 % de K1 | 0 fuera de lista; 10 % | Fuera de lista pasa a «No declarado»; aviso | No | RRHH |
| R9 | Conciliación | Dotación final = inicial + ingresos − salidas, por servicio y grupo | 0 diferencias | Se detiene la carga y sigue publicado el mes anterior | Sí | Datos |
| R10 | Conciliación | Plazas cubiertas en el mes = ingresos del mes, por servicio y grupo | 0 diferencias | Se detiene la carga | Sí | Datos |
| R11 | Oportunidad | La carga llega hasta el día 5 del mes siguiente | Día 5 | Aviso | No | RRHH |
| R12 | Volumen | La dotación del hospital no cambia más de 5 % de un mes a otro | 5 % | Aviso | No | Datos |

R9 y R10 se calculan con lo aceptado y lo que está en cuarentena por separado: la diferencia se explica fila por fila o la carga no
pasa.

### Seguridad por servicio (RLS)

- **Una tabla de accesos** con una fila por cuenta y servicio, oculta en el modelo. Las cuentas son de ejemplo, del dominio reservado
  `example.com`.
- **Un rol dinámico, «Lector por servicio».** Filtra `dim_servicio` por los servicios de la cuenta que consulta
  (`USERPRINCIPALNAME()`), y la tabla de accesos por esa misma cuenta: nadie ve los accesos de otro.
- **RRHH y la dirección de enfermería** usan el mismo rol con los 10 servicios. No hay un rol sin filtro.
- **El total de una jefatura es el de sus servicios.** No ve el del hospital, ni siquiera como referencia.
- **Con un solo servicio visible no hay comparación entre servicios.** El subtítulo del gráfico por servicio queda
  vacío: diría que el suyo es el de rotación más alta.

| Cuenta de prueba | Servicios | Se espera |
|---|---|---|
| Una por jefatura, 10 cuentas | El suyo | Cada KPI igual al de ese servicio, y 0 filas de los otros 9 |
| `rrhh@example.com` y `direccion.enfermeria@example.com` | Los 10 | Igual al total sin RLS |
| `sin.acceso@example.com`, que no está en la tabla | Ninguno | 0 filas en todos los hechos |

La RLS solo limita a quien entra con permiso de lector. La copia pública no la lleva, porque Publish to Web no la admite: puede
publicarse porque todo es sintético.

### Privacidad

El reporte llega hasta servicio y grupo. El código de persona aparece solo en el paginado interno de contratos. El aviso mensual lleva
conteos por servicio, sin códigos.

## 9. Supuestos del generador

Todos van a `generadores/salud/parametros.toml`. Ninguno viene de un hospital real.

**Jornada.** 150 horas al mes, el máximo legal para los 2 grupos: en enfermeras, artículo 17 de la Ley 27669; en técnicos, artículo 9
del reglamento de la Ley 28561 (DS 004-2012-SA). Las 2 normas alcanzan al sector privado. De ahí salen 5 horas por día calendario.

**Costo por salida, en soles**

| Parte | Cálculo | Enfermera | Técnico |
|---|---|---|---|
| Sueldo mensual | supuesto | 4,200 | 2,400 |
| Valor de la hora | sueldo / 150 | 28.00 | 16.00 |
| Selección | supuesto fijo | 2,000 | 1,200 |
| Sobretiempo | 45 días × 5 horas × valor de la hora × 35 % de recargo | 2,205 | 1,260 |
| Inducción, menor rendimiento | 2 meses a media capacidad; en técnicos, 1 mes | 4,200 | 1,200 |
| Inducción, tutor | 40 horas; en técnicos, 24 | 1,120 | 384 |
| **Total por salida** | | **9,525** | **4,044** |

El sobretiempo cuenta solo el recargo, porque el sueldo de la plaza vacía no se paga. Usa los 45 días del estándar y no los reales,
para que el costo de una salida no cambie cuando su plaza se cubre (D11).

**Contratos.** El primero dura 6 meses y se renueva una vez por 12. A los 18 meses la persona pasa a plazo indeterminado. Una salida
por «Contrato no renovado» ocurre el día del vencimiento.

**Motivos**, en su orden: Horario y turnos, Otra oferta laboral, Sueldo, Contrato no renovado, Jefatura y equipo, Traslado o familia, No
declarado. Los 2 últimos no dan acción.

**Historia.** El hospital crece de cerca de 830 personas a fines de 2021 a cerca de 905 en el corte. Hasta setiembre de 2025 la
rotación ronda el tope. En los 12 meses siguientes sube por 3 lados: Medicina, por el horario; Emergencia, por otras ofertas; y UCI,
que pierde a su personal nuevo. Maternidad, Pediatría y Consulta externa mejoran un poco. Quien
ingresa desde octubre de 2024 dura menos que quien ingresó antes, así que las salidas del primer año empiezan a subir ya en el año
anterior.

**Origen de datos.** Tablas `persona`, `contrato`, `plaza` y sus catálogos. Guardan solo el estado actual: una renovación reescribe la
fila del contrato. Cada carga mensual queda en bronze, y silver arma con ellas la historia de contratos.

**Errores a propósito**

| Error | Cantidad | Regla que lo detecta |
|---|---|---|
| Fila repetida, copia exacta | 40 | R1 |
| Persona sin grupo | 6 | R2 |
| Salida anterior al ingreso | 12 | R3 |
| Contrato sin persona | 8 | R4 |
| Contrato que se traslapa con el anterior | 6 | R5 |
| Persona que aparece en otro servicio | 5 | R7 |
| Motivo fuera de la lista | 4 | R8 |

Cada error es una fila de más o el origen lo corrige en la carga siguiente, y ninguno llega en la carga de setiembre de 2026. Los
errores de una misma carga no pasan de 5 filas en R2 a R5, para no activar el bloqueo. Así la capa final es igual a los datos limpios
y las cifras de control cuadran sin excepción.

**Repetible.** La misma semilla da los mismos bytes (ADR 0002), con un flujo de azar por tabla. El generador fija los totales y
después reparte (ADR 0008).

**Lo que el bloque 2 puede mover.** Las probabilidades de salida por mes, servicio y antigüedad, hasta que las cifras caigan en su
rango. No puede mover definiciones, mínimos, rangos, costos ni la tabla de errores: si no alcanza, se detiene y lo reporta.

## 10. Cifras de control

Python, T-SQL y DAX las calculan por separado. Las de **igualdad** se prueban en cada corrida, sin tolerancia. Las de **rango** se
firman aquí, el bloque 2 congela su valor y desde ahí cuadran sin tolerancia.

**Igualdad**, en los 57 meses, por servicio y grupo, con sus totales

| # | Cifra | Tiene que cumplirse |
|---|---|---|
| C1 | Dotación | La del fin de mes = la del mes anterior + ingresos − salidas |
| C2 | Motivos y antigüedad | La suma de los 7 motivos y la de los 4 tramos = salidas, en toda ventana |
| C3 | Rotación | K2 recalculada desde los movimientos y la foto de apertura = la del modelo, en los 21 meses elegibles |
| C4 | Permanencia | Nunca sube de un mes k al siguiente; ingresos del grupo − los que siguen al mes 12 = sus salidas en los 2 primeros tramos |
| C5 | Plazas | Abiertas = las del mes anterior + aperturas − cubiertas; cubiertas = ingresos |
| C6 | Contratos | Cada persona vigente tiene exactamente un contrato vigente |
| C7 | Costo | Selección + sobretiempo + inducción = total; total = salidas de enfermeras × 9,525 + salidas de técnicos × 4,044 |
| C8 | Errores | Detectados por regla = los de la sección 9, y 0 filas en cuarentena después de la última carga |
| C9 | Seguridad | Los resultados de la tabla de cuentas de prueba (sección 8) |
| C10 | Dos copias | Cada KPI de la copia pública = el de la interna, vista con los 10 servicios |

**Rango**, a setiembre de 2026

| # | Cifra | Actual | Año anterior |
|---|---|---|---|
| C11 | Dotación al corte | 880 a 920 | |
| C12 | Salidas | 140 a 160 | 125 a 139 |
| C13 | Rotación | 15.6 % a 17.8 % | 14.2 % a 15.8 % |
| C14 | Salidas de más de Medicina | 9 a 15: la mayor de los 10 servicios, y al menos la mitad del aumento del hospital | |
| C15 | UCI | La rotación más alta entre los 10 servicios, con menos salidas de más que Medicina | |
| C16 | Salidas en el primer año, mayores que las del año anterior | 42 a 54 | 32 a 44 |
| C17 | Permanencia al mes 3 | 83 a 89 de cada 100 | 88 a 94 |
| C18 | Permanencia al mes 12 | 69 a 75 de cada 100 | 76 a 82 |
| C19 | Días para cubrir una plaza | 48 a 56 | 42 a 48 |
| C20 | Plazas por cubrir | 18 a 32, con Medicina primera | |
| C21 | Contratos por vencer en 90 días | 50 a 80 | |
| C22 | Costo estimado | 0.9 M a 1.4 M | |
| C23 | «No declarado» | 4 % a 8 % de las salidas | |
| C24 | Las 3 acciones del corte | Medicina por horario, Emergencia por otra oferta y UCI por el primer año, en ese orden | |

**De dónde salen los rangos.** Un cálculo del flujo esperado de ingresos y salidas, mes a mes, comprobó que C11 a C13, C16, C20 y C21
pueden cumplirse juntos con las curvas de C17 y C18. Unas 170 plazas al año que tardan 52 días dejan cerca de 24 abiertas
(170 × 52 / 365). Con contratos que vencen a los 6 y a los 18 meses, y unos 160 ingresos al año, vencen cerca de 60 cada 90 días.

## 11. Páginas

El contenido se aprobó con el pitch; la composición, los textos y las cifras de cada bloque están en el
[wireframe](diseno/wireframe.md) y se ven en el [prototipo](diseno/prototipo.html).

**Página 1, «Salidas de personal».** Titular con el cambio vs el año anterior y el servicio en foco. Cuatro cifras: salidas (K1), rotación
con su tope (K2), salidas en el primer año (K6) y costo estimado (K10). Salidas por servicio, actual y año anterior, con su diferencia y
su rotación (K3); los servicios en foco llevan su acción en la misma fila. Motivos con su responsable (K4).

**Página 2, «Permanencia y reemplazo».** Curva de permanencia, actual y año anterior (K5): es la pieza que distingue al reporte. Plazas
por cubrir y días para cubrirlas vs el estándar (K7, K8). Contratos por vencer (K9). Una tabla por servicio con antigüedad (K6), plazas,
días y contratos.

**En las 2.** Cabecera con página, reporte y titular, riel con ícono por página, «Restablecer filtros» y «¿Cómo leer?». Nada esencial
depende del mouse (ADR 0029).

**Uso interno.** [Paginado](diseno/paginado.html) de contratos por vencer: una fila por contrato, agrupada por servicio, con
vencimiento, días que faltan, código de persona, grupo, etapa y decisión. Aviso mensual: contratos por vencer por servicio. Los dos leen
K9 del mismo modelo.

## 12. Decisiones

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D1 | Rotación sobre 12 meses y 12 dotaciones de fin de mes | Multiplicar un mes por 12 | Con 10 o 15 salidas al mes, la cifra salta sin sentido |
| D2 | Tope de 15 % como supuesto del hospital | Usar el 17.6 % de NSI como meta | Es un promedio de hospitales de Estados Unidos: sirve de contexto, no de meta local. No se encontró una cifra nacional |
| D3 | Toda salida cuenta, también el contrato no renovado | Solo las voluntarias | Es el criterio de la referencia pública, y el motivo distingue lo que decidió el hospital |
| D4 | Mínimos de 30, 20 y 10 | 30 en todo, o 10 en todo | Con 30, la permanencia concluiría casi solo en el total. Con 10, una persona movería 10 puntos |
| D5 | Permanencia solo de grupos con 12 meses cumplidos | Kaplan-Meier, que usa también a los recientes | «De cada 100, cuántos siguen» se entiende en una reunión |
| D6 | Foco por personas de más | El peor porcentaje | UCI tiene la peor rotación, pero Medicina suma más salidas (ADR 0028) |
| D7 | Detalle hasta servicio y grupo | Riesgo por persona | Señalar a un empleado es delicado, y la vitrina ya muestra un modelo así en Deserción |
| D8 | Sin traslados internos: un cambio de servicio en el origen es un aviso (R7) | Contarlo como salida o armar su historia | Inflaría la rotación. Ajusta el pitch, que hablaba de historia de servicio: la historia es solo de contratos |
| D9 | Sin turnos en el origen | Simular los turnos, como decía el pitch | Ninguna pregunta ni hecho los usa. El horario entra por el motivo declarado |
| D10 | Los motivos se muestran desde 10 salidas | Mostrar siempre el desglose | Con pocas salidas, el motivo señala a la persona |
| D11 | Costo con el estándar de 45 días | Los días reales de cada plaza | Una plaza abierta no tiene días finales: el costo de un mes cerrado cambiaría después |
| D12 | Costo de unos 9,500 y 4,000 soles por salida | Los 12,400 de la maqueta, o los 60,090 dólares de NSI | La maqueta era ilustrativa y no tenía cálculo. La cifra de NSI responde a otra realidad salarial |
| D13 | De 18 a 32 plazas por cubrir | Las 34 de la maqueta | 34 plazas abiertas no cuadran con 52 días para cubrirlas |
| D14 | Transformación en PySpark y T-SQL de Fabric | dbt con DuckDB, como el resto de la vitrina | Serían 2 versiones de la misma lógica. El ADR se escribe con lo construido, en el bloque 4 |
| D15 | Copia pública sin RLS y copia interna con ella | Una sola copia | Publish to Web no admite RLS |
| D16 | Acciones cortas: «Revisar el rol de turnos», «Decidir antes las renovaciones» y «Alargar la tutoría de cada ingreso» | «Revisar la rotación de noches», «Decidir las renovaciones con más anticipación» y «Asignar un tutor a cada ingreso» | «Rotación» ya nombra al KPI y no hay dato de noches (D9). El costo ya incluye 40 horas de tutor: el tutor existe, y lo que se decide es su duración |
| D17 | La acción va en la fila de su servicio, junto a su cifra | Un panel de acciones aparte | Se lee de izquierda a derecha: cuánto subió, por qué y quién hace qué |
| D18 | Primero los servicios en foco y después el resto por su cambio | Un solo orden por personas de más | Un servicio con menos de 10 salidas puede subir más que uno en foco, y las acciones quedarían salteadas |
| D19 | Un superlativo solo se dice si es cierto entre todos y sin empate; si no, la frase cambia | Nombrar al primero de la lista | Con grupos chicos los empates son frecuentes: 57 de los 284 estados que muestran motivos |
| D20 | Contratos en bandas de 1 a 30, 31 a 60 y 61 a 90 días | Por mes calendario | 90 días pueden tocar 4 meses, y el primero o el último quedaría cortado |
| D21 | Con menos de 20 ingresos, una marca por persona a los 3, 6 y 12 meses | La curva con un aviso | Con un servicio elegido es lo habitual: 179 de 210 combinaciones de mes y servicio |
| D22 | El paginado muestra la etapa del contrato y la decisión que le toca | El tipo de contrato | Todo contrato que vence es a plazo fijo: la columna diría 60 veces lo mismo |
| D23 | Sin fotos por servicio | Fotos que filtran, como en otros reportes | Serían rostros junto a cifras de renuncias |

## 13. Fuentes leídas el 2026-12-25

- Ley 27669, Ley del Trabajo de la Enfermera(o), del 15/02/2002: artículo 1 (ámbito, sector público y privado) y artículo 17 (jornada
  máxima de 36 horas semanales o 150 mensuales, con guardias). Copia de EsSalud:
  http://www.essalud.gob.pe/downloads/c_enfermeras/ley_de_trabajo_del_enfermero.pdf
- DS 004-2002-SA, reglamento de la Ley 27669, artículo 17:
  https://www.trabajoarequipa.gob.pe/uploads/documentos/4/5d600806ee5e0.pdf
- DS 004-2012-SA, reglamento de la Ley 28561 (técnicos y auxiliares asistenciales de salud), artículos 1 y 9. El texto de la Ley 28561 no
  se pudo leer, y por eso se cita solo su reglamento: https://busquedas.elperuano.pe/dispositivo/NL/771039-2
- Congreso, nota sobre los cambios a la Ley 27669 que aprobó la Cámara de Diputados el 29/10/2026. No menciona la jornada ni su
  promulgación. Si se promulga, se revisa la sección 9:
  https://comunicaciones.congreso.gob.pe/despacho-informa/historico-el-pleno-del-congreso-aprueba-con-118-votos-a-favor-la-ley-que-respalda-y-fortalece-la-profesion-de-enfermeria/
- NSI Nursing Solutions, «2026 NSI National Health Care Retention & RN Staffing Report», 527 hospitales de Estados Unidos, datos de
  2025. Método en la página 2; rotación de enfermeras de 17.6 % en la 5; 29.0 % de sus salidas en el primer año en la 10; 78 días para
  cubrir una plaza en la 11; fórmula en el apéndice A:
  https://www.nsinursingsolutions.com/documents/library/nsi_national_health_care_retention_report.pdf
