# Spec V1: Planeamiento financiero de Plenabank

Estado: **firmada por Jurgen** (2026-12-07), con las enmiendas de la sección 13. Es el paso R1 de la receta de cada
reporte de la vitrina; el siguiente es R2 (datos). Las cifras del BCRP se consultaron el 2026-12-07 por la API de
BCRPData, cada código por separado (sección 8).

## 1. Problema y alcance

El directorio de un banco grande revisa cada mes si la utilidad va según el plan aprobado, qué la mueve y cómo
cerrará el año. El dato existe repartido en el estado de resultados, la cartera y el plan, pero llega como un
informe largo que no dice dónde mirar.

**Dentro del alcance**

- Banco sintético Plenabank: generador con semilla, staging y marts en dbt, gold en Parquet con sus cifras de
  control, modelo de Power BI y un reporte de 2 páginas con nivel estratégico.
- Real de enero de 2025 a setiembre de 2026 contra plan mensual, año anterior y forecast de cierre.
- Las dimensiones y los hechos que después reusa el reporte Comercial (V3).

**Fuera del alcance (camino de crecimiento, se documenta y no se construye)**

- Tarjeta de crédito: no tiene un desembolso por operación y su saldo es revolvente.
- Solicitudes y embudo: llegan con Comercial (V3).
- Cartera con una fila por crédito (sección 7, D3), moneda extranjera como dimensión propia (D6) y seguridad por
  agencia (Publish to Web no admite RLS).

## 2. Empresa ficticia

**Plenabank S.A.**, banco múltiple peruano de tamaño grande, con cerca del 10 % del agregado «Empresas Bancarias»
del BCRP. Nombre de una sola palabra, en el estilo corporativo de la banca local.

Comprobación del 2026-12-07:

- Búsqueda web del nombre exacto: ningún banco, caja, cooperativa ni fintech se llama así. Lo más cercano es Banco
  Plata, de México, que no se confunde.
- Descartados en la misma búsqueda por parecerse a una entidad real: Austrobank (Banco del Austro), Pacifibank
  (Pacific Bank), Cumbrebank (marca BanCumbre), Cimabank (CIM Bank), Nortebank (Banorte), Sumabank (SUM BANK),
  Ondabank (Caja Rural de Onda), Quillca (Quillacoop) y Ceibo (Ceibo Créditos).
- Lista de términos prohibidos del autor: 0 coincidencias.

Los códigos de agencia y de ejecutivo son sintéticos. Ninguna cifra, estructura ni nombre viene de un banco real.

## 3. Audiencia, nivel y ritmo

| Aspecto | Definición |
|---|---|
| Audiencia | Gerencia de Finanzas (CFO) y directorio |
| Nivel | Estratégico: pocas cifras grandes, real contra plan y forecast, notación inspirada en IBCS |
| Ritmo | Mensual, al cierre contable; se lee en una sala o en PDF |
| Interacción | Mínima: Año y Mes bajo el titular, una foto por producto que filtra la página 2 y el desglose al reverso de cada lectura (D12, D13, D21) |
| Prueba de los 5 segundos | «¿Cumplimos la utilidad del plan?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPIs (sección 5) | Página |
|---|---|---|---|---|
| P1 | ¿Cumplimos la utilidad del plan en el acumulado del año? | Ratificar o revisar ante el directorio la guía de utilidad del año | K1 | Tablero |
| P2 | ¿Qué palanca explica la brecha: volumen, tasa, mix, riesgo de crédito, gastos u otros? | Dónde poner el foco del mes siguiente: precios, crecimiento, cobranza o gasto | K1, K7, K8 | Tablero; Varianzas |
| P3 | ¿La calidad de la cartera va dentro de lo planeado? | Ajustar el apetito de riesgo y las políticas de admisión por producto | K4, K6 | Tablero; Varianzas |
| P4 | ¿La eficiencia sostiene el plan? | Contener el gasto operativo o diferir inversiones | K5 | Tablero; Varianzas |
| P5 | ¿Cómo cerramos el año y con qué rentabilidad? | Revisar la meta anual y la propuesta de dividendos | K1, K2, escenario FC | Tablero |

## 5. KPIs

Cada definición cita la fuente pública que la usa. Donde la vitrina fija una convención propia, lo dice.

| # | KPI | Definición | Fuente pública |
|---|---|---|---|
| K1 | Utilidad neta | Resultado del ejercicio después de impuestos; acumulado del año y del mes | Serie PN07782EM, «Utilidad acumulada» del BCRP |
| K2 | ROE | Utilidad neta / patrimonio promedio. Convención propia para el acumulado: utilidad acumulada × 12 / meses transcurridos, sobre el promedio simple de los patrimonios de cierre desde diciembre del año anterior | Serie PM06279MA, «Utilidad Neta / Patrimonio Promedio (ROE)» del BCRP |
| K3 | Colocaciones | Saldo de créditos directos a fin de mes, en soles | Series PN00552MM y PN00573MM, «Crédito de las empresas bancarias al sector privado, fin de periodo» del BCRP |
| K4 | Morosidad | Cartera atrasada / créditos directos. Cartera atrasada: créditos en estado vencido y en cobranza judicial | Serie PM06272MA, «Cartera Atrasada / Créditos Directos» del BCRP |
| K5 | Eficiencia | Gastos operativos / (margen financiero bruto + ingresos netos por servicios financieros). Menor es mejor | Series PN07764EM y PM06278MA del BCRP |
| K6 | Cobertura | Saldo de provisiones / cartera atrasada | Serie PM06276MA, «Provisiones / Cartera Atrasada» del BCRP |
| K7 | Margen financiero bruto | Ingresos financieros menos gastos financieros | Término de la serie PN07764EM del BCRP |
| K8 | Palancas del puente | Descomposición de AC menos PL de la utilidad (fórmulas abajo) | Análisis de precio, volumen y mix de FTI Consulting, adaptado a saldos y margen |

**Fórmulas del puente (K8).** Por producto *p*, con saldo promedio *S* y margen unitario *m* = margen financiero
bruto / saldo promedio, y con *w*<sub>PL,p</sub> = *S*<sub>PL,p</sub> / *S*<sub>PL</sub>:

- Volumen = (*S*<sub>AC</sub> − *S*<sub>PL</sub>) × *m*<sub>PL</sub> del total.
- Mix = Σ<sub>p</sub> (*S*<sub>AC,p</sub> − *S*<sub>AC</sub> × *w*<sub>PL,p</sub>) × *m*<sub>PL,p</sub>.
- Tasa = Σ<sub>p</sub> *S*<sub>AC,p</sub> × (*m*<sub>AC,p</sub> − *m*<sub>PL,p</sub>).
- Riesgo de crédito = AC − PL del gasto en provisiones; Gastos = AC − PL de los gastos operativos; Otros = AC − PL
  de servicios, otros ingresos y gastos e impuesto. Todos con su signo del estado de resultados.

Volumen + Mix + Tasa da exacto el margen bruto AC menos PL, y las seis palancas suman exacto la utilidad AC menos
PL (cifra C10). Los gastos financieros se asignan a cada producto con una tasa interna de fondeo sobre su saldo, para
que el margen por producto exista.

**Notación.** Real (AC) sólido, plan (PL) en contorno, año anterior (PY) en gris y forecast (FC) rayado. Verde y
rojo solo en las varianzas, que también llevan el signo y el lado de la barra. Se declara «inspirada en IBCS», no
certificada.

## 6. Escenarios

| Escenario | Qué es | Origen |
|---|---|---|
| AC | Real | `hecho_resultado`, `hecho_cartera`, `hecho_desembolso`, `hecho_patrimonio` |
| PL | Plan aprobado del año, mensual | `hecho_plan`, escenario PL |
| PY | Real del mismo período del año anterior | El AC de 2025; no es un dato aparte |
| FC | Forecast de cierre que Finanzas publica al cierre de setiembre | `hecho_plan`, escenario FC |

**Regla del FC (D5).** De enero a setiembre, FC = AC. De octubre a diciembre, por rubro y por celda del plan: FC =
PL del mes × (AC / PL acumulado de enero a setiembre del rubro). Se guarda como dato, porque en un banco el
forecast es una cifra que alguien firma, no un cálculo del tablero.

## 7. Hechos y grano

Matriz de bus enmendada (sección 13). Todos los montos van en millones de soles en el gold y con el signo del
estado de resultados: + ingreso, − gasto.

| Hecho | Grano | Calendario | Agencia | Producto | Segmento | Ejecutivo | Rubro | Escenario | Filas esperadas | Lo usa |
|---|---|---|---|---|---|---|---|---|---|---|
| `hecho_desembolso` | Una fila por operación desembolsada | día | ✓ | ✓ | ✓ | ✓ | | | ~1.2 millones | los dos |
| `hecho_cartera` | Una fila por mes, agencia, ejecutivo, producto, segmento y estado | mes | ✓ | ✓ | ✓ | ✓ | | | hasta ~1.5 millones | los dos |
| `hecho_resultado` | Una fila por mes, agencia, producto y rubro | mes | ✓ | ✓ | | | ✓ | | ~140 000 | Finanzas |
| `hecho_plan` | Una fila por mes, agencia, producto, rubro o meta y escenario | mes | ✓ | ✓ | | | ✓ | ✓ | ~300 000 | los dos |
| `hecho_patrimonio` | Una fila por mes y escenario | mes | | | | | | ✓ | ~60 | Finanzas |
| `hecho_solicitud` | Una fila por solicitud, con su estado final | día | ✓ | ✓ | ✓ | ✓ | | | se define en V3 | Comercial |

**Columnas principales**

- `hecho_desembolso`: fecha, claves de agencia, producto, segmento y ejecutivo, código de operación sintético,
  monto, tasa efectiva anual y plazo en meses.
- `hecho_cartera`: mes, claves, estado (Vigente, Refinanciado, Vencido, Judicial), saldo, número de créditos y saldo
  de provisiones.
- `hecho_resultado`: mes, agencia (incluye «Sede central»), producto (incluye «Sin producto»), rubro y monto.
- `hecho_plan`: lo mismo que el resultado, más el escenario y las metas que no son del estado de resultados
  (desembolsos, saldo de colocaciones, saldo de cartera atrasada).
- `hecho_patrimonio`: mes, escenario, patrimonio de cierre y dividendo pagado en el mes.

**Dimensiones**

| Dimensión | Miembros |
|---|---|
| `dim_fecha` | Día, de enero de 2025 a diciembre de 2026, con `EsDiaHabil` (sin sábados, domingos ni feriados nacionales de Perú). El calendario común no lo trae: se agrega en el sector banca |
| `dim_agencia` | 120 agencias en 6 zonas (Lima Centro, Lima Norte, Lima Sur y Este, Norte, Centro, Sur), más «Sede central» para lo que no es de una agencia |
| `dim_producto` | Empresas (corporativo, grandes y medianas), MYPE, Consumo, Hipotecario y «Sin producto» |
| `dim_segmento` | Banca Empresa, Pequeña Empresa, Personas Masivo, Personas Preferente |
| `dim_ejecutivo` | ~1,200 códigos sintéticos, cada uno en una agencia |
| `dim_rubro` | Líneas del estado de resultados y metas, con orden, signo, tipo (resultado o meta) y nivel de total |
| `dim_escenario` | AC, PL, FC |

Rubros del estado de resultados, en orden: ingresos financieros; gastos financieros; **margen financiero bruto**;
provisiones para créditos directos; **margen financiero neto**; ingresos netos por servicios financieros; gastos de
personal; gastos generales; depreciación y amortización; **resultado de operación**; otros ingresos y gastos;
impuesto a la renta; **utilidad neta**. Los totales en negrita son medidas, no filas.

**Reglas de modelado**

- **El plan vive al mes.** Para comparar a mitad de mes, el plan se prorratea por días hábiles en una medida, nunca
  en el dato. El gold guarda el plan tal como se aprobó (cifra C9).
- **El plan no baja a segmento ni a ejecutivo.** Filtrar por segmento muestra el real, y el visual dice que el plan
  no existe a ese nivel. Nunca se reparte en silencio.
- **Los gastos sin producto** van al miembro «Sin producto», y los de la sede, a «Sede central».
- **Saldos de fin de mes** (cartera, patrimonio) no se suman en el tiempo: se toma el último mes del período.

## 8. Calibración

Cada magnitud del generador sale de una serie del agregado «Empresas Bancarias» de BCRPData o de un parámetro
declarado. Esta tabla es la base de `generadores/banca/calibracion.toml`. Cada código se consultó solo, el
2026-12-07, en `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/<código>/json/<desde>/<hasta>`.

| Código | Serie | Período | Valor | Uso |
|---|---|---|---|---|
| PN07782EM | Utilidad acumulada (millones S/) | dic. 2024; set. 2025; dic. 2025; set. 2026 | 10,475.86; 10,674.13; 14,147.09; 12,376.09 | × 10 %: utilidad AC por año (C1 a C3) |
| PN00552MM | Crédito al sector privado en MN, fin de periodo (millones S/) | set. 2026 | 292,227.59 | Colocaciones (C4) |
| PN00573MM | Crédito al sector privado en ME, fin de periodo (millones US$) | set. 2026 | 31,058.39 | Colocaciones (C4) |
| PN01210PM | Tipo de cambio bancario, promedio del periodo (S/ por US$) | set. 2026 | 3.3789 | ME a soles (C4) |
| PN07746EM | Cartera atrasada neta / colocaciones netas (%) | set. 2025; set. 2026 | 3.42; 2.76 | Morosidad AC (C5) |
| PN07764EM | Gastos operativos / margen financiero e ingreso neto por servicios (%) | set. 2026 | 41.27 | Eficiencia AC (C6) |
| PN07728EM | Colocaciones, tasa mensual de crecimiento (%) | ene. 2025 a set. 2026 | −0.62 a 0.93 | Rango del crecimiento mensual del saldo |
| PN07807NM, PN07816NM | TAMN y TIPMN (%) | set. 2026 | 16.89; 2.01 | Tasa activa promedio y costo del fondeo |
| PN07841NM, PN07842NM | Corporativo, grandes y medianas, hasta y más de 360 días (%) | set. 2026 | 6.31; 7.27 | Tasa de Empresas |
| PN07843NM, PN07844NM | Pequeña y microempresa, hasta y más de 360 días (%) | set. 2026 | 52.77; 19.26 | Tasa de MYPE |
| PN07846NM, PN07847NM | Consumo, préstamos hasta y más de 360 días (%) | set. 2026 | 66.78; 18.46 | Tasa de Consumo |
| PN07848NM | Hipotecario (%) | set. 2026 | 7.47 | Tasa de Hipotecario |
| PN00533MM, PN00534MM | Saldos de consumo e hipotecario de las sociedades creadoras de depósito (millones S/) | set. 2026 | 119,447.26; 79,037.68 | Mix de la cartera: 25.4 % y 16.8 % del crédito de esas sociedades |
| PM06279MA | ROE (%), anual | 2019 a 2022 | 4.0 a 18.3 | Rango de ROE |
| PM06276MA | Provisiones / cartera atrasada (%), anual | 2019 a 2022 | 148 a 178 | Rango de cobertura |

- La serie PN07746EM se llama «neta», pero mide lo mismo que la definición de K4: en diciembre de 2022 da 3,96,
  y la serie anual PM06272MA, 3.946.
- Mix de Empresas y MYPE: el resto del saldo (57.8 %) se reparte 48 % y 9.8 %. Es un parámetro propio, sin serie
  pública del agregado que lo fije.
- Se cita «Fuente: BCRP» en el README y en la ficha del sitio (D28); el reporte construido no la muestra (el pie lleva la página y la fecha de la información). Las condiciones de
  BCRPData permiten reproducir citando la fuente. No se versiona ningún archivo de la fuente ni se usan series por
  banco.

## 9. Cifras de control

Se acuerdan antes de construir. El generador (Python), dbt (SQL) y el modelo (DAX) las calculan por separado y
tienen que coincidir sin tolerancia. El generador las alcanza por construcción: primero fija los totales y después
reparte por agencia, producto y día con la semilla, conservando la suma (el residuo del redondeo va a la celda más
grande). Montos en millones de soles.

| # | Cifra | Valor | Derivación |
|---|---|---|---|
| C1 | Utilidad neta AC, enero a setiembre de 2026 | 1,237.61 | 10 % de PN07782EM, set. 2026 |
| C2 | Utilidad neta AC, enero a setiembre de 2025 (el PY de C1) | 1,067.41 | 10 % de PN07782EM, set. 2025 |
| C3 | Utilidad neta AC de 2025 | 1,414.71 | 10 % de PN07782EM, dic. 2025 |
| C4 | Colocaciones AC a setiembre de 2026 | 39,716.97 | 10 % de (PN00552MM + PN00573MM × PN01210PM) |
| C5 | Cartera atrasada AC a setiembre de 2026 | 1,096.19 | 2.76 % de C4 (PN07746EM) |
| C6 | Eficiencia AC, enero a setiembre de 2026 | 41.27 % | PN07764EM, set. 2026 |
| C7 | Plan de 2026, enero a setiembre: utilidad 1,190.00; colocaciones a setiembre 39,200.00; morosidad 2.50 %; eficiencia 42.00 %. Plan anual de utilidad: 1,620.00. Plan de 2025: utilidad 1,380.00 | parámetros | La historia del mes: la utilidad va 4.0 % sobre el plan y la mora, peor que lo previsto |
| C8 | Patrimonio AC a setiembre de 2026 | 9,230.25 | 8,700.00 a dic. 2025 (parámetro) + C1 − dividendo de marzo de 707.36 (50 % de C3). ROE acumulado cerca de 18 % |
| C9 | Prorrateo del plan | igualdad | En cada mes cerrado, la suma del plan prorrateado por día es igual al plan del mes |
| C10 | Palancas del puente | igualdad | Volumen + Mix + Tasa + Riesgo + Gastos + Otros = C1 − utilidad PL de enero a setiembre |
| C11 | Desembolsos | igualdad | Filas y monto de enero a setiembre de 2026, iguales en el manifiesto, en dbt y en DAX |
| C12 | FC | igualdad | FC de enero a setiembre igual a AC en cada rubro |

El patrimonio de diciembre de 2024 se deduce: 8,700.00 − C3 + dividendo de marzo de 2025 (523.79, el 50 % del 10 %
de la utilidad de 2024) = 7,809.08.

Además, una prueba de rangos: la tasa de cada producto, el crecimiento mensual del saldo, la cobertura y el ROE del
gold caen dentro de los rangos de la sección 8.

## 10. Páginas

**Rediseño visual (R3b, firmado el 2026-12-21).** El [wireframe](diseno/wireframe.md) describe el diseño nuevo:
superficie plana con riel compacto (D10), el puente a 2/3 con los indicadores en filas (D11), Año y Mes bajo el titular
(D12), fotos de producto que filtran hasta la contribución (D13), lenguaje llano (D14), las mejoras de impacto, narrativa
y navegación (D15 a D25), los estándares de títulos y cifras (D26 y D27) y un reporte sin textos técnicos (D28). Lo que
sigue describe el reporte construido en R4 y R5, vigente hasta la reconstrucción.

Plantilla de chrome `estrategico`, modo claro, lienzo de 1920 × 1080 en la grilla de 12 px. Mes de cierre y
escenario en la cabecera, sin fila de filtros. Pie de cada página: «Fuente: generador sintético de banca, semilla
fija, calibrado con el agregado «Empresas Bancarias» de BCRPData. Datos sintéticos.» y la fecha de corte, 30/09/2026.

**Página 1. Tablero de directorio (dirección E2).**

- Título de hallazgo dinámico, por ejemplo: «Utilidad 48 M sobre el plan; la mora es la única cifra que va
  peor que lo previsto».
- Cinco cifras grandes: utilidad acumulada (K1), ROE (K2), colocaciones (K3), morosidad (K4) y eficiencia (K5),
  cada una con su ΔPL y su ΔPY con signo.
- Puente del plan al real de la utilidad acumulada por palanca (K8), con el eje recortado y declarado.
- Acumulado del año con AC, FC y PL, y el cierre proyectado contra el plan anual (P5).

**Página 2. Tabla de varianzas (dirección E1).**

- Estado de resultados de enero al mes de cierre: PY, PL, AC, ΔPL, ΔPL %, ΔPY y ΔPY %, con barras de varianza
  (derecha mejora, izquierda empeora; los gastos con signo negativo) y los totales en negrita.
- Utilidad neta por mes: AC de enero a setiembre, FC de octubre a diciembre y PL en contorno.
- Bloque de cartera y actividad: cobertura (K6), morosidad por producto y desembolsos contra meta.

**Overlays.** «¿Cómo leer?» (notación, signos y por qué el eje del puente no empieza en cero) y «Origen y cifras
de control» (semilla, series del BCRP con su cita, C1 a C12 con su estado y la fecha de corte).

## 11. Supuestos del generador

- Semilla única del sector banca; dos corridas dan los mismos bytes.
- Totales mensuales por rubro: salen de las cifras de la sección 9 con una estacionalidad declarada (enero bajo,
  diciembre alto en desembolsos de consumo; gasto de personal con gratificaciones en julio y diciembre).
- Desembolsos: solo en días hábiles. Ticket y plazo por producto con una distribución lognormal acotada. Tasa por
  producto alrededor de la tasa del BCRP de la sección 8, con un ruido acotado.
- Reparto por zona y agencia con pesos fijos de la semilla: Lima concentra cerca del 60 % del saldo.
- Cartera: transiciones mensuales entre estados por producto (de vigente a vencido, de vencido a judicial,
  recuperaciones y castigos), calibradas para dar C5.
- Gasto en provisiones ligado al cambio de la cartera atrasada y de la cobertura objetivo.
- Plan: fijado con las cifras de C7 y repartido como el real del año anterior, con un crecimiento declarado por
  producto.

## 12. Decisiones

D1 a D9 son las de R1. D10 a D14 son del rediseño visual (R3b); D15 a D28, de las mejoras de impacto, narrativa y
navegación. Jurgen las firmó con el [wireframe](diseno/wireframe.md) el 2026-12-21.

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D1 | Nombre Plenabank (Jurgen, 2026-12-07) | Vilcanota y Pariacaca, nombres de lugar | Jurgen pidió un nombre corporativo de banco grande; el elegido es el que menos se parece a una entidad real |
| D2 | Escala de ~10 % del agregado (Jurgen) | ~4 %, banco mediano | Banco grande, con cifras del orden del canvas firmado; el volumen de filas cabe con D3 |
| D3 | Cartera como foto mensual agregada (Jurgen) | Una fila por crédito y mes | ~30 millones de filas no caben en el CI ni en un modelo importado. Mora y cobertura salen igual. ADR en R2 |
| D4 | `hecho_patrimonio` para el ROE (Jurgen) | Dejar el ROE fuera | El directorio lee el ROE; un hecho de ~60 filas no complica la estrella |
| D5 | FC guardado como escenario | FC calculado en DAX | El forecast es una cifra que Finanzas compromete; guardarlo permite cuadrarlo (C12) |
| D6 | Todo en soles, la ME pasada al TC del mes | Moneda como dimensión | La pregunta del directorio es en soles; separar monedas suma una dimensión sin pregunta que la use |
| D7 | Tarjeta de crédito fuera | Tarjeta como quinto producto | No tiene desembolso por operación; cambia el grano del hecho que comparte Comercial |
| D8 | Morosidad como cartera atrasada / créditos directos | Cartera morosa con refinanciados | Es la definición de las series del BCRP que calibran el dato (PM06272MA y PN07746EM) |
| D9 | Real de enero de 2025 a setiembre de 2026, corte fijo al 30/09/2026 | Solo 2026 | Setiembre de 2026 es el último mes del BCRP; 2025 da el PY de cada cifra |
| D10 | Dirección de arte: Plenabank en claro, superficie plana con filetes, radio recto y riel compacto | La superficie flotante con riel ancho de Comercial (V3) | Comparten marca y no pueden compartir silueta; el filete sin caja es el estilo sobrio de un informe de directorio |
| D11 | La página 1 abre con el puente del plan al real a 2/3 del ancho; los 5 indicadores van en filas a la derecha y el cierre del año debajo | Fila de 5 tarjetas arriba y el puente al medio | El puente responde P1 y P2 de una vez; una fila de tarjetas repetiría la silueta de Comercial |
| D12 | Año y Mes en la fila bajo el titular. Año, solo 2026; Mes, de enero a setiembre | Sumar 2025 al filtro | 2025 no tiene año anterior en el dato. El modelo ya calcula cualquier mes de 2026: ninguna medida base cambia |
| D13 | Las 4 fotos de producto encabezan la cartera en la página 2 y filtran hasta la contribución; 3 líneas de contexto llevan de ahí a la utilidad del banco. La página 1 no se filtra | Repartir los gastos centrales y el impuesto entre productos | El plan y el real no los reparten: repartirlos inventaría un dato. La contribución se declara y se concilia a la vista |
| D14 | Texto visible en lenguaje llano: Real, Plan, Año pasado, Proyección, «Rentabilidad sobre el patrimonio», «puntos», «Mezcla de productos» y «Datos de ejemplo» | AC, PL, PY, FC, ROE, pp, T4, Mix y «datos sintéticos» | El lector es de negocio y de otra área. Las definiciones de K1 a K8 no cambian |
| D15 | Las lecturas A, B y C nombran al responsable con su monto y, si la palanca resta, la acción | Explicar solo la cifra; señalar el peor porcentaje | P2 pide dónde poner el foco del mes siguiente. Por tamaño es Consumo (51.1 M de provisiones de más); por porcentaje sería MYPE, con 20.8 M |
| D16 | Rentabilidad, morosidad y gasto sobre ingresos muestran sus 2 partes vs el plan | Abrir la cifra al pasar el mouse | El directorio lee en sala o en PDF, sin mouse. La morosidad sube porque el atraso creció 11.9 % y las colocaciones, 1.3 % |
| D17 | Ventaja acumulada sobre el plan bajo la utilidad de cada mes | Un gráfico aparte; un selector de mes o acumulado | La utilidad va sobre el plan, pero la ventaja bajó de 93.9 M en mayo a 47.6 en setiembre, y no se veía en ninguna parte |
| D18 | Una línea de contexto junto a los filtros y subtítulos que concluyen, con las leyendas dibujadas | Notas laterales y la clave de colores escrita en el subtítulo | Período, referencia y unidad se leen una sola vez y el subtítulo queda libre para el hallazgo |
| D19 | Narrativa: frases completas, sin punto y coma en titulares ni subtítulos, sin repetir estructura entre páginas y con cada variante escrita entera | Una plantilla «dato; dato» para todos los titulares | Los textos sonaban a informe automático |
| D20 | El riel lleva cada página con su ícono y un nombre de una palabra, y la activa en un bloque del color de la marca con una barra de acento | Número dentro de un recuadro | El número no dice qué hay en la página |
| D21 | Cada lectura lleva su desglose al reverso y un enlace a la página 2 con el producto que explica la palanca | Reverso en los 5 indicadores, que ya muestran sus partes; una página de detalle | El reporte se abre también en la web, con mouse. Muestra que Consumo ingresó 58.2 M de más y provisionó 51.1. La conclusión sigue en el frente, para la sala y el PDF |
| D22 | Si una sola palanca sostiene la ventaja, el titular dice cuánto faltaría sin ella | Nombrar solo la palanca que más suma | Sin el efecto de la tasa, la utilidad iría 79.2 M bajo el plan, y es así desde junio |
| D23 | La utilidad por mes reciente, la que hace falta para el plan del año y la prevista, bajo el cierre | Solo el cierre proyectado | P5 pide revisar la meta anual: los últimos 3 meses promedian 124.7 M, hacen falta 127.5 y la proyección supone 146.4 |
| D24 | Cada chip con color lleva un símbolo | Verde y rojo solos | Se lee sin distinguir los colores y en una impresión gris |
| D25 | La cabecera lleva el nombre de la página y el del reporte, un filete y el titular a la derecha | Solo el titular | Quien abre el reporte, o una hoja suelta del PDF, sabe qué está leyendo antes de leer el hallazgo |
| D26 | Páginas, secciones, gráficos y reversos llevan un título ejecutivo: el nombre de lo que muestran | Títulos que narran («Del plan al real», «Consumo también ingresó 58.2 M de más») | El título ubica y el titular concluye. Estándar de Jurgen para todos los reportes, 2026-12-21 |
| D27 | Un decimal por debajo de 100 y ninguno desde 100, para montos, porcentajes y puntos | Decimales fijos por tipo de cifra | En un importe grande el decimal no aporta. Estándar de Jurgen para todos los reportes, 2026-12-21 |
| D28 | El reporte no muestra origen de los datos, cifras de control ni «Datos de ejemplo»; el pie lleva la página y la fecha de la información | Overlay «Origen y cifras de control» y pie con la fuente | Es información técnica que un gerente no usa. Que el banco es ficticio, la fuente y el cuadre están en el README y en la ficha del sitio. Pedido de Jurgen, 2026-12-21 |

## 13. Enmiendas a la arquitectura aprobada

La arquitectura del pitch (2026-12-07) se cambia en tres puntos, con D2 a D4:

1. `hecho_cartera`: de una fila por crédito al cierre de cada mes a una foto mensual agregada (D3).
2. `hecho_patrimonio`: hecho nuevo, solo para Finanzas (D4).
3. `hecho_solicitud`: se define y se construye en V3, no en V1.

**Enmiendas de R2 (datos), 2026-12-07.** Las enmiendas 4 a 9 se aprobaron con el plan de R2; la 10 registra lo medido
al construir. Ninguna cifra de la sección 9 cambia.

4. Prueba de rangos del ROE: compara el año completo 2025 (17.4 %) con la serie anual PM06279MA. El acumulado de
   2026 (18.7 %) queda sobre el máximo de la serie y no se acota.
5. `dim_fecha` empieza el 2024-12-01, por el patrimonio de diciembre de 2024 que usa el ROE de 2025.
6. Montos del gold en millones de soles como `DECIMAL(18,4)`; los hechos mensuales usan en `IdFecha` el primer día
   del mes ([ADR 0007](../../docs/adr/0007-cartera-agregada-y-patrimonio.md)).
7. «Otros ingresos y gastos» es la línea de cierre de cada bloque, con un tope del 10 % del margen bruto; el
   forecast de las metas de saldo usa la razón del corte, y el saldo promedio del puente es el promedio simple de
   fines de mes ([ADR 0008](../../docs/adr/0008-totales-primero-y-huella-del-gold.md)).
8. `dim_rubro` tiene 9 líneas, 4 totales sin filas en los hechos y 3 metas. El gold del sector va en
   `gold/banca/`, que después comparte Comercial.
9. Trayectoria mensual: el saldo retrocede desde C4 con PN07728EM, la morosidad de cada mes es PN07746EM y la
   eficiencia de 2025 es PN07764EM de setiembre y diciembre. C4 usa el tipo de cambio con todos sus decimales
   (3.37886363636364); la tabla de la sección 8 lo muestra redondeado.
10. Filas medidas, distintas de las estimadas en la sección 7: cartera 312,480, resultado 78,225 y plan 185,580.

**Enmienda de R3 (diseño), 2026-12-07.** Decidida por Jurgen con el diseño; ninguna cifra de la sección 9 cambia.
El detalle vive en el [wireframe](diseno/wireframe.md).

11. La cabecera lleva el selector del mes de cierre y, en lugar de un selector de escenario, la leyenda fija de la
    notación (AC, PL, PY y FC): las tarjetas ya muestran ΔPL y ΔPY, y el FC es igual al AC de enero a setiembre.
    El panel de cierre declara cuánto del forecast depende de otros ingresos y gastos del T4 (63.6 en el FC, contra
    −23.0 de enero a setiembre), y las palancas de volumen, riesgo de crédito, gastos y otros llevan su línea de
    contexto bajo el puente. K8 y C10 no cambian. Las páginas se titulan «Resultados vs plan» y «Estado de
    resultados y cartera».

## 14. Fuentes consultadas el 2026-12-07

- BCRPData, condiciones de uso: https://estadisticas.bcrp.gob.pe/estadisticas/series/ayuda/condiciones-de-uso
- BCRPData, indicadores de las empresas bancarias:
  https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/indicadores-de-las-empresas-bancarias
- BCRPData, indicadores de solidez de las empresas bancarias:
  https://estadisticas.bcrp.gob.pe/estadisticas/series/anuales/indicadores-de-solidez-de-las-empresas-bancarias-porcentajes
- BCRPData, API de series: https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN07782EM/json/2024-12/2026-9
  (mismo formato para cada código de la sección 8).
- FTI Consulting, «A Quantifiable Approach to Price Volume Mix Analysis»:
  https://www.fticonsulting.com/uk/insights/white-papers/quantifiable-approach-price-volume-mix-analysis
