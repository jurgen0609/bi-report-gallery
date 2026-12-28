# Planeamiento financiero: especificación

Qué responde el reporte de Plenabank, con qué definiciones y cómo se comprueba. Los datos son sintéticos, calibrados con
series públicas del BCRP (sección 8). Las columnas del gold están en el [diccionario](../../docs/diccionario/banca.md), y
el detalle visual, en el [wireframe](diseno/wireframe.md).

## 1. Problema y alcance

El directorio de un banco grande revisa cada mes si la utilidad va según el plan, qué la mueve y cómo cerrará el año. El
dato existe repartido entre el estado de resultados, la cartera y el plan, pero llega como un informe largo que no dice
dónde mirar.

El reporte cubre el real de enero de 2025 a setiembre de 2026 contra el plan mensual, el año anterior y la proyección de
cierre, en 2 páginas de nivel estratégico. Sus dimensiones y hechos los reusa Seguimiento comercial.

Quedan fuera:

- Tarjeta de crédito: no tiene un desembolso por operación y su saldo es revolvente.
- Solicitudes y embudo, que son de Seguimiento comercial.
- La cartera con una fila por crédito (D3), la moneda extranjera como dimensión (D6) y la seguridad por agencia, que
  Publish to Web no admite.

## 2. Empresa

Plenabank S.A. es ficticia: un banco múltiple peruano grande, con cerca del 10 % del agregado «Empresas Bancarias» del
BCRP. Los códigos de agencia y de ejecutivo son sintéticos, y ninguna cifra, estructura ni nombre viene de un banco real.

## 3. Audiencia y uso

| Aspecto | Definición |
|---|---|
| Audiencia | Gerencia de Finanzas y directorio |
| Nivel | Estratégico: pocas cifras grandes, real contra plan y proyección, notación inspirada en IBCS |
| Ritmo | Mensual, al cierre contable; se lee en una sala o en PDF |
| Interacción | Mínima: Año y Mes, la foto de un producto que filtra la página 2 y el desglose al reverso de cada lectura |
| Lectura inmediata | «¿Cumplimos la utilidad del plan?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPI | Página |
|---|---|---|---|---|
| P1 | ¿Cumplimos la utilidad del plan en el acumulado del año? | Ratificar o revisar ante el directorio la guía de utilidad del año | K1 | Resultados vs plan |
| P2 | ¿Qué palanca explica la brecha: volumen, tasa, mezcla, riesgo de crédito, gastos u otros? | Dónde poner el foco del mes siguiente: precios, crecimiento, cobranza o gasto | K1, K7, K8 | Las dos |
| P3 | ¿La calidad de la cartera va dentro de lo planeado? | Ajustar el apetito de riesgo y la admisión por producto | K4, K6 | Las dos |
| P4 | ¿La eficiencia sostiene el plan? | Contener el gasto operativo o diferir inversiones | K5 | Las dos |
| P5 | ¿Cómo cerramos el año y con qué rentabilidad? | Revisar la meta anual y la propuesta de dividendos | K1, K2, FC | Resultados vs plan |

## 5. KPIs

Cada definición cita la fuente pública que la usa. Donde el reporte fija una convención propia, lo dice.

| # | KPI | Definición | Fuente pública |
|---|---|---|---|
| K1 | Utilidad neta | Resultado del ejercicio después de impuestos; acumulado del año y del mes | Serie PN07782EM del BCRP, «Utilidad acumulada» |
| K2 | ROE | Utilidad neta / patrimonio promedio. Para el acumulado, convención propia: utilidad acumulada × 12 / meses transcurridos, sobre el promedio simple de los patrimonios de cierre desde diciembre del año anterior | Serie PM06279MA del BCRP |
| K3 | Colocaciones | Saldo de créditos directos a fin de mes, en soles | Series PN00552MM y PN00573MM del BCRP |
| K4 | Morosidad | Cartera atrasada (créditos vencidos y en cobranza judicial) / créditos directos | Serie PM06272MA del BCRP |
| K5 | Eficiencia | Gastos operativos / (margen financiero bruto + ingresos netos por servicios). Menor es mejor | Series PN07764EM y PM06278MA del BCRP |
| K6 | Cobertura | Saldo de provisiones / cartera atrasada | Serie PM06276MA del BCRP |
| K7 | Margen financiero bruto | Ingresos financieros menos gastos financieros | Término de la serie PN07764EM del BCRP |
| K8 | Palancas del puente | Descomposición de la utilidad real menos la del plan (abajo) | Análisis de precio, volumen y mezcla de FTI Consulting, adaptado a saldos y margen |

**Puente (K8).** Por producto *p*, con saldo promedio *S* (promedio simple de los fines de mes), margen unitario
*m* = margen financiero bruto / saldo promedio y *w*<sub>PL,p</sub> = *S*<sub>PL,p</sub> / *S*<sub>PL</sub>:

- Volumen = (*S*<sub>AC</sub> − *S*<sub>PL</sub>) × *m*<sub>PL</sub> del total.
- Mezcla = Σ<sub>p</sub> (*S*<sub>AC,p</sub> − *S*<sub>AC</sub> × *w*<sub>PL,p</sub>) × *m*<sub>PL,p</sub>.
- Tasa = Σ<sub>p</sub> *S*<sub>AC,p</sub> × (*m*<sub>AC,p</sub> − *m*<sub>PL,p</sub>).
- Riesgo de crédito, Gastos y Otros: real menos plan del gasto en provisiones, de los gastos operativos y del resto
  (servicios, otros ingresos y gastos, e impuesto), con su signo del estado de resultados.

Volumen, mezcla y tasa suman exacto la diferencia del margen bruto, y las seis palancas, la de la utilidad (C10). Los
gastos financieros se asignan a cada producto con una tasa interna de fondeo sobre su saldo, para que el margen por
producto exista.

**Notación.** Real (AC) sólido, plan (PL) en contorno, año anterior (PY) en gris y proyección (FC) rayada. Verde y rojo solo
en las varianzas, que además llevan el signo y el lado de la barra. Está inspirada en IBCS, sin certificación.

## 6. Escenarios

| Escenario | Qué es | Origen |
|---|---|---|
| AC | Real | `hecho_resultado`, `hecho_cartera`, `hecho_desembolso`, `hecho_patrimonio` |
| PL | Plan del año, mensual | `hecho_plan`, escenario PL |
| PY | Real del mismo período del año anterior | El AC de 2025; no es un dato aparte |
| FC | Proyección de cierre que Finanzas publica al cierre de setiembre | `hecho_plan`, escenario FC |

**Regla de la proyección (D5).** De enero a setiembre, FC = AC. De octubre a diciembre, por rubro y por celda del plan:
FC = PL del mes × (AC / PL acumulado de enero a setiembre del rubro). En las metas de saldo se usa la razón del corte. Se
guarda como dato, porque en un banco es una cifra que se compromete, no un cálculo del tablero.

## 7. Hechos y grano

Los montos van en millones de soles, como `DECIMAL(18,4)`, con el signo del estado de resultados (+ ingreso, − gasto). El
gold está en `gold/banca/`, que comparte Seguimiento comercial. En los hechos mensuales, `IdFecha` es el primer día del mes
([ADR 0007](../../docs/adr/0007-cartera-agregada-y-patrimonio.md)).

| Hecho | Grano | Filas | Lo usa |
|---|---|---|---|
| `hecho_desembolso` | Una fila por operación desembolsada | ~1.2 millones | Finanzas y Comercial |
| `hecho_cartera` | Mes, agencia, ejecutivo, producto, segmento y estado | 312,480 | Finanzas y Comercial |
| `hecho_resultado` | Mes, agencia, producto y rubro | 78,225 | Finanzas |
| `hecho_plan` | Mes, agencia, producto, rubro o meta y escenario | 185,580 | Finanzas y Comercial |
| `hecho_patrimonio` | Mes y escenario | ~60 | Finanzas |

`dim_fecha` va del 01/12/2024, por el patrimonio que usa el ROE de 2025, al 31/12/2026, con los días hábiles de Perú. Las
demás dimensiones son agencia (120 en 6 zonas y la sede central), producto, segmento, ejecutivo, rubro y escenario.

Rubros del estado de resultados, en orden: ingresos financieros; gastos financieros; **margen financiero bruto**;
provisiones para créditos directos; **margen financiero neto**; ingresos netos por servicios financieros; gastos de
personal; gastos generales; depreciación y amortización; **resultado de operación**; otros ingresos y gastos; impuesto a
la renta; **utilidad neta**. Los totales en negrita son medidas, no filas.

**Reglas de modelado**

- **El plan vive al mes.** Para comparar a mitad de mes, una medida lo prorratea por días hábiles; el gold lo guarda tal
  como se aprobó (C9).
- **El plan no baja a segmento ni a ejecutivo.** Al filtrar por segmento se muestra el real, y el visual dice que el plan no
  existe a ese nivel. Nunca se reparte en silencio.
- **Los gastos sin producto** van al miembro «Sin producto», y los de la sede, a «Sede central».
- **Los saldos de fin de mes** (cartera, patrimonio) no se suman en el tiempo: se toma el último mes del período.

## 8. Calibración

Cada magnitud sale de una serie del agregado «Empresas Bancarias» de BCRPData o de un parámetro declarado en
[calibracion.toml](../../generadores/banca/calibracion.toml). Las series se consultaron el 2026-12-07.

| Código | Serie | Período | Valor | Uso |
|---|---|---|---|---|
| PN07782EM | Utilidad acumulada (millones S/) | dic. 2024; set. 2025; dic. 2025; set. 2026 | 10,475.86; 10,674.13; 14,147.09; 12,376.09 | × 10 %: utilidad real por año (C1 a C3) |
| PN00552MM | Crédito al sector privado en MN (millones S/) | set. 2026 | 292,227.59 | Colocaciones (C4) |
| PN00573MM | Crédito al sector privado en ME (millones US$) | set. 2026 | 31,058.39 | Colocaciones (C4) |
| PN01210PM | Tipo de cambio bancario promedio (S/ por US$) | set. 2026 | 3.3789 | ME a soles (C4), con todos sus decimales |
| PN07746EM | Cartera atrasada neta / colocaciones netas (%) | set. 2025; set. 2026 | 3.42; 2.76 | Morosidad (C5) |
| PN07764EM | Gastos operativos / margen financiero e ingreso neto por servicios (%) | set. 2026 | 41.27 | Eficiencia (C6) |
| PN07728EM | Colocaciones, crecimiento mensual (%) | ene. 2025 a set. 2026 | −0.62 a 0.93 | Trayectoria del saldo |
| PN07807NM, PN07816NM | TAMN y TIPMN (%) | set. 2026 | 16.89; 2.01 | Tasa activa promedio y costo del fondeo |
| PN07841NM, PN07842NM | Corporativo, grandes y medianas, hasta y más de 360 días (%) | set. 2026 | 6.31; 7.27 | Tasa de Empresas |
| PN07843NM, PN07844NM | Pequeña y microempresa, hasta y más de 360 días (%) | set. 2026 | 52.77; 19.26 | Tasa de MYPE |
| PN07846NM, PN07847NM | Consumo, hasta y más de 360 días (%) | set. 2026 | 66.78; 18.46 | Tasa de Consumo |
| PN07848NM | Hipotecario (%) | set. 2026 | 7.47 | Tasa de Hipotecario |
| PN00533MM, PN00534MM | Saldos de consumo e hipotecario de las sociedades creadoras de depósito (millones S/) | set. 2026 | 119,447.26; 79,037.68 | Mezcla de la cartera: 25.4 % y 16.8 % |
| PM06279MA | ROE (%), anual | 2019 a 2022 | 4.0 a 18.3 | Rango de ROE |
| PM06276MA | Provisiones / cartera atrasada (%), anual | 2019 a 2022 | 148 a 178 | Rango de cobertura |

- La serie PN07746EM se llama «neta», pero mide lo mismo que K4: en diciembre de 2022 da 3.96, y la anual PM06272MA, 3.946.
- El saldo retrocede desde C4 con PN07728EM, la morosidad de cada mes es PN07746EM y la eficiencia de 2025 es PN07764EM de
  setiembre y diciembre.
- El resto del saldo (57.8 %) se reparte 48 % a Empresas y 9.8 % a MYPE. Es un parámetro propio, sin serie pública que lo
  fije.
- Se cita «Fuente: BCRP» en el README. No se versiona ningún archivo de la fuente ni se usan series por banco.

## 9. Cifras de control

El generador en Python, la transformación en SQL y el modelo en DAX las calculan por separado y tienen que coincidir sin
tolerancia. El generador las alcanza por construcción: fija los totales y después reparte por agencia, producto y día con
la semilla, conservando la suma
([ADR 0008](../../docs/adr/0008-totales-primero-y-huella-del-gold.md)). Montos en millones de soles.

| # | Cifra | Valor | Derivación |
|---|---|---|---|
| C1 | Utilidad neta real, enero a setiembre de 2026 | 1,237.61 | 10 % de PN07782EM, set. 2026 |
| C2 | Utilidad neta real, enero a setiembre de 2025 | 1,067.41 | 10 % de PN07782EM, set. 2025 |
| C3 | Utilidad neta real de 2025 | 1,414.71 | 10 % de PN07782EM, dic. 2025 |
| C4 | Colocaciones a setiembre de 2026 | 39,716.97 | 10 % de (PN00552MM + PN00573MM × PN01210PM) |
| C5 | Cartera atrasada a setiembre de 2026 | 1,096.19 | 2.76 % de C4 |
| C6 | Eficiencia, enero a setiembre de 2026 | 41.27 % | PN07764EM, set. 2026 |
| C7 | Plan de 2026 a setiembre: utilidad 1,190.00; colocaciones 39,200.00; morosidad 2.50 %; eficiencia 42.00 %. Plan anual de utilidad: 1,620.00. Plan de 2025: 1,380.00 | parámetros | La utilidad va 4.0 % sobre el plan y la mora, peor que lo previsto |
| C8 | Patrimonio a setiembre de 2026 | 9,230.25 | 8,700.00 a dic. 2025 (parámetro) + C1 − dividendo de marzo de 707.36 (50 % de C3) |
| C9 | Prorrateo del plan | Igualdad | En cada mes cerrado, la suma del plan diario es igual al plan del mes |
| C10 | Palancas del puente | Igualdad | Las seis palancas suman C1 menos la utilidad del plan de enero a setiembre |
| C11 | Desembolsos | Igualdad | Filas y monto de enero a setiembre de 2026, iguales en el manifiesto, en dbt y en DAX |
| C12 | Proyección | Igualdad | De enero a setiembre, FC igual a AC en cada rubro |

El patrimonio de diciembre de 2024 se deduce: 8,700.00 − C3 + dividendo de marzo de 2025 (523.79, el 50 % del 10 % de la
utilidad de 2024) = 7,809.08.

Una prueba de rangos comprueba además que la tasa de cada producto, el crecimiento mensual del saldo, la cobertura y el ROE
caen dentro de los rangos de la sección 8. El ROE se compara con el año completo 2025 (17.4 %); el acumulado de 2026
(18.7 %) queda sobre el máximo de la serie y no se acota.

## 10. Páginas

El [wireframe](diseno/wireframe.md) define los bloques y los textos. El lienzo es de 1920 x 1080. La cabecera lleva el
nombre de la página y del reporte, el titular con el hallazgo, Año y Mes, la línea de contexto, «Restablecer filtros» y
«¿Cómo leer?». El pie, la página y la fecha de la información.

| Página | Preguntas | Bloques |
|---|---|---|
| Resultados vs plan | P1, P2, P4 y P5 | Puente del plan al real (K8), 3 lecturas con su reverso y su enlace a la otra página, 5 indicadores (K1 a K5) y proyección de cierre |
| Estado de resultados y cartera | P2, P3 y P4 | Estado de resultados, utilidad neta mensual, colocaciones por producto con foto que filtra, morosidad, desembolsos y cobertura (K6) |

«¿Cómo leer?» abre 5 marcadores numerados por página y un panel con la misma numeración. El de la página 2 cierra con los
autores de las fotos.

## 11. Supuestos del generador

- Semilla única del sector banca; dos corridas dan los mismos bytes.
- Totales mensuales por rubro a partir de la sección 9, con una estacionalidad declarada: enero bajo y diciembre alto en
  desembolsos de consumo, y gratificaciones en julio y diciembre.
- Desembolsos solo en días hábiles, con ticket y plazo lognormales acotados y la tasa de cada producto alrededor de la del
  BCRP.
- Reparto por zona y agencia con pesos fijos: Lima concentra cerca del 60 % del saldo.
- Cartera con transiciones mensuales entre estados por producto, calibradas para dar C5.
- Gasto en provisiones ligado al cambio de la cartera atrasada y de la cobertura objetivo.
- Plan repartido como el real del año anterior, con un crecimiento declarado por producto. «Otros ingresos y gastos»
  cierra cada bloque, con un tope del 10 % del margen bruto.

## 12. Decisiones

Las de arquitectura están en los [ADR](../../docs/adr/README.md). Aquí van las propias del reporte.

| # | Decisión | Alternativa descartada | Motivo |
|---|---|---|---|
| D2 | Escala de ~10 % del agregado | ~4 %, un banco mediano | Un banco grande, cuyo volumen de filas cabe con D3 |
| D3 | Cartera como foto mensual agregada | Una fila por crédito y mes | Serían ~30 millones de filas, que no caben en el CI ni en un modelo importado. Mora y cobertura salen igual |
| D4 | `hecho_patrimonio` para el ROE | Dejar el ROE fuera | El directorio lee el ROE, y un hecho de ~60 filas no complica la estrella |
| D5 | Proyección guardada como escenario | Calculada en DAX | Es una cifra que Finanzas compromete; guardarla permite cuadrarla (C12) |
| D6 | Todo en soles, la moneda extranjera al tipo de cambio del mes | La moneda como dimensión | La pregunta del directorio es en soles |
| D7 | Tarjeta de crédito fuera | Un quinto producto | No tiene desembolso por operación y cambiaría el grano del hecho compartido |
| D8 | Morosidad como cartera atrasada / créditos directos | Cartera morosa con refinanciados | Es la definición de las series del BCRP que calibran el dato |
| D9 | Real de enero de 2025 a setiembre de 2026, con corte al 30/09/2026 | Solo 2026 | 2025 da el año anterior de cada cifra |
| D10 | Plenabank en claro, superficie plana con filetes y riel compacto | La superficie flotante con riel ancho de Comercial | Comparten marca y no pueden compartir silueta; el filete sin caja es el estilo de un informe de directorio |
| D11 | El puente del plan al real a 2/3 del ancho; los 5 indicadores en filas y el cierre del año debajo | 5 tarjetas arriba y el puente al medio | El puente responde P1 y P2 de una vez |
| D12 | Año (solo 2026) y Mes bajo el titular | Sumar 2025 al filtro | 2025 no tiene año anterior en el dato |
| D13 | Las 4 fotos de producto encabezan la cartera en la página 2 y filtran hasta la contribución | Repartir los gastos centrales y el impuesto entre productos | Ni el plan ni el real los reparten: repartirlos inventaría un dato. La contribución se concilia a la vista |
| D14 | Texto visible en lenguaje llano: Real, Plan, Año pasado, Proyección, «puntos» y «Mezcla de productos» | AC, PL, PY, FC, ROE, pp y Mix | El lector es de negocio y de otra área |
| D15 | Cada lectura nombra al responsable con su monto y, si la palanca resta, la acción | Señalar el peor porcentaje | P2 pide dónde poner el foco: por monto es Consumo (51.1 M de provisiones de más); por porcentaje sería MYPE, con 20.8 M |
| D16 | Rentabilidad, morosidad y gasto sobre ingresos muestran sus 2 partes vs el plan | Abrir la cifra al pasar el mouse | El directorio lee en sala o en PDF. La morosidad sube porque el atraso creció 11.9 % y las colocaciones, 1.3 % |
| D17 | Ventaja acumulada sobre el plan bajo la utilidad de cada mes | Un gráfico aparte o un selector | La utilidad va sobre el plan, pero la ventaja bajó de 93.9 M en mayo a 47.6 en setiembre |
| D18 | Una línea de contexto junto a los filtros y subtítulos que concluyen | Notas laterales y la clave de colores en el subtítulo | Período, referencia y unidad se leen una vez |
| D19 | Frases completas, sin punto y coma en titulares ni subtítulos, y cada variante escrita entera | Una plantilla «dato; dato» para todos | Con plantilla, los textos suenan a informe automático |
| D20 | El riel lleva cada página con su ícono y un nombre de una palabra | Un número dentro de un recuadro | El número no dice qué hay en la página |
| D21 | Cada lectura lleva su desglose al reverso y un enlace a la página 2 con el producto que explica la palanca | Una página de detalle | Muestra que Consumo ingresó 58.2 M de más y provisionó 51.1. La conclusión sigue al frente, para la sala y el PDF |
| D22 | Si una sola palanca sostiene la ventaja, el titular dice cuánto faltaría sin ella | Nombrar solo la que más suma | Sin el efecto de la tasa, la utilidad iría 79.2 M bajo el plan |
| D23 | Bajo el cierre, la utilidad por mes reciente, la necesaria para el plan del año y la prevista | Solo el cierre proyectado | P5 pide revisar la meta: los últimos 3 meses promedian 124.7 M, hacen falta 127.5 y la proyección supone 146.4 |
| D24 | Cada chip de color lleva un símbolo | Verde y rojo solos | Se lee sin distinguir colores y en una impresión gris |
| D25 | La cabecera lleva el nombre de la página y del reporte, un filete y el titular | Solo el titular | Una hoja suelta del PDF se entiende antes de leer el hallazgo |
| D26 | Páginas, secciones y gráficos llevan el nombre de lo que muestran | Títulos que narran | El título ubica y el titular concluye |
| D27 | Un decimal por debajo de 100 y ninguno desde 100 | Decimales fijos por tipo de cifra | En un importe grande el decimal no aporta |
| D28 | El reporte no muestra origen de los datos ni cifras de control; el pie lleva la página y la fecha | Un panel de origen y cifras de control | Es información técnica que un gerente no usa; está en el README |

## 13. Fuentes

Consultadas el 2026-12-07.

- BCRPData: [condiciones de uso](https://estadisticas.bcrp.gob.pe/estadisticas/series/ayuda/condiciones-de-uso),
  [indicadores de las empresas
  bancarias](https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/indicadores-de-las-empresas-bancarias),
  [indicadores de
  solidez](https://estadisticas.bcrp.gob.pe/estadisticas/series/anuales/indicadores-de-solidez-de-las-empresas-bancarias-porcentajes)
  y [API de series](https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN07782EM/json/2024-12/2026-9), con el mismo
  formato para cada código de la sección 8.
- FTI Consulting, [«A Quantifiable Approach to Price Volume Mix
  Analysis»](https://www.fticonsulting.com/uk/insights/white-papers/quantifiable-approach-price-volume-mix-analysis).
