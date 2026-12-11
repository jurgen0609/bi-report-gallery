# ADR 0017: Finanzas y Comercial usan cada uno su modelo, con las tablas comunes copiadas

- Estado: aceptada
- Fecha: 2026-12-11
- Tramo: V3 Comercial, paso 0

## Contexto

Comercial y Finanzas comparten dimensiones y medidas, y la opción preferida era un modelo semántico compartido con los
dos reportes delgados. La documentación de Publish to Web en Microsoft Learn (actualizada el 2026-11-20) no admite
«Shared and certified semantic models» ni «Reports containing report-level DAX measures», y solo excluye de forma
explícita el modelo de otra área de trabajo.

La regla acordada antes de probar: si pasan las pruebas 1, 2 y 3 se usa el modelo compartido; si falla una, cada
reporte lleva su modelo. La prueba 4 solo decide cómo se pasa del ranking al detalle.

Las 4 pruebas se corrieron entre el 2026-12-10 y el 2026-12-11 en «Mi área de trabajo» de una cuenta de prueba, con copias de Finanzas y
datos sintéticos.

| Prueba | Resultado |
|---|---|
| 1. Publish to Web de un informe delgado sobre un modelo de la misma área | Pasa. El enlace abre sin cuenta y la página oculta no aparece en el paginador |
| 2. Agregar una tabla calculada y una medida al modelo | Pasa. El informe delgado y el mismo enlace responden sin código nuevo |
| 3. Pasar a delgado un informe ya publicado sin cambiar su URL | No pasa |
| 4. En el enlace público, un botón a una página oculta y un drill-through por producto | Pasa. El drill-through abre filtrado por el producto elegido |

Detalle de la prueba 3, que decide el resultado:

- Power BI Desktop, conectado en vivo al modelo compartido, publica un informe delgado con el nombre del informe
  existente: no ofrece reemplazarlo y crea un segundo informe. La URL sigue en el original, con su modelo propio.
- El servicio no deja descargar el informe con conexión dinámica si el modelo está en «Mi área de trabajo».
- Importar en el servicio un `.pbix` delgado armado a mano, eligiendo reemplazar, falla con error 404 y no cambia nada.
- La operación «Reports - Rebind Report» de la API REST no se llegó a probar: el inicio de sesión del módulo
  `MicrosoftPowerBIMgmt.Profile` 1.3.84 no mostró su ventana.

## Decisión

Cada reporte de banca es un PBIP con su propio modelo semántico:

- Comercial lleva una copia del TMDL de las tablas que comparte con Finanzas.
- Una prueba de conformidad compara, en los dos modelos, las tablas compartidas y las medidas del mismo nombre.
- Finanzas no se toca: su informe, su modelo y su URL pública siguen iguales.
- El paso del ranking de agencias al detalle se hace con drill-through hacia la página 2.

## Alternativas

- **Un modelo `plenabank` compartido y dos reportes delgados:** evita la copia, pero exige migrar el informe publicado
  de Finanzas y la prueba 3 no pasó.
- **Modelo compartido y un código de Publish to Web nuevo para Finanzas:** cambia la URL que ya usa el sitio.

## Consecuencias

- La prueba de conformidad entra al gate: sin ella, las dos copias se separan sin aviso.
- Un cambio en una tabla común se hace en los dos modelos.
- Cada modelo se publica y se actualiza por separado.
- Si «Reports - Rebind Report» se prueba y conserva la URL, un ADR nuevo puede reemplazar a este. Antes de construir
  el modelo de Comercial (R1) el cambio de rumbo todavía no tiene costo de retrabajo.
