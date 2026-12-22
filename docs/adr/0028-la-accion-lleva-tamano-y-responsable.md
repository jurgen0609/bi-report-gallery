# ADR 0028: la acción lleva tamaño y responsable

- Estado: aceptada
- Fecha: 2026-12-21
- Tramo: V1 Finanzas, R8 paso 6

## Contexto

Los reportes de la vitrina señalaban el peor porcentaje, y el problema más grande solía estar en otro lado. En V1
Finanzas, MYPE era el producto más lejos del plan en morosidad (+0.59 puntos), pero Consumo explicaba 51.1 de los
60.1 M que restaba el riesgo de crédito. Con los datos de cada prototipo pasaba lo mismo en V3 Comercial y en P1 ITSM.
Un porcentaje alto sobre una base chica manda a la persona equivocada.

## Decisión

- **El foco se elige por tamaño en la unidad del negocio** (M de soles, toneladas, horas, alumnos). El porcentaje
  acompaña y no ordena.
- **La frase nombra al responsable con su monto** y, solo si la cifra resta, la acción. La acción empieza con un verbo
  concreto y dice a quién o qué: «Revisar la admisión y la cobranza de Consumo».
- **Empate:** gana el primero en el orden declarado de la lista (palanca, rubro, producto o id). El orden es estable y
  no depende del motor.
- **Sin problema:** la frase dice que no lo hay, con su propia redacción, y no lleva acción. Cada variante es una frase
  entera, escrita aparte.
- **Grupo chico:** bajo el mínimo de casos que declare la spec del reporte, se muestra la cifra con la marca «grupo
  chico: no se concluye» y no lleva acción. V4 Deserción usa 30 alumnos.
- **No se afirma causa sin dato.** Una cifra que acompaña (los desembolsos que faltan, con el saldo bajo el plan) se
  dice como dato, sin atribuirle la brecha.

## Alternativas

- Ordenar por el peor porcentaje: es lo que se corrige; con bases de tamaño distinto señala al grupo equivocado.
- Mostrar los dos órdenes: duplica la lista y deja la decisión al lector.
- Dar la acción siempre, también cuando la cifra suma: la acción deja de distinguir lo urgente.

## Consecuencias

- `diseno/componentes/patrones/lista-accion.dax` lleva el tamaño, el porcentaje, la acción y los 3 casos.
- V1 elige a Empresas en volumen (495 M de desembolsos), Consumo en riesgo (51.1 M) y personal en gastos (23.4 M).
- `herramientas/barrer_textos.py` revisa las variantes de cada frase en todos los estados del filtro.
- Los reportes publicados que señalan el peor porcentaje cambian al republicarse.
