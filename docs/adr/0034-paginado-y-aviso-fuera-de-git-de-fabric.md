# ADR 0034: el paginado y el aviso se versionan fuera de la carpeta de Fabric

- Estado: aceptada
- Fecha: 2026-12-26

## Contexto

La spec pide para uso interno un paginado con una fila por contrato y un aviso mensual con conteos por servicio. Fabric no
dibuja un paginado que nace en Git, y la cuenta de la prueba no tiene buzón: quedan fuera Office 365 Outlook, las
suscripciones y la actividad de correo de Fabric.

## Decisión

- El paginado es un `.rdl` en `paginado/` que se publica por API o desde el portal. Lee el modelo interno, así que cada
  cuenta ve solo sus servicios.
- El aviso es un flujo programado de Power Automate, con conectores estándar, que envía desde una cuenta de Outlook.com.
  Su definición está en `aviso/flujo.json`, sin ids, conexiones ni correos, y queda apagado.
- Las 2 piezas usan las medidas de contratos del modelo. Sus consultas están en archivos `.dax` y una prueba exige que
  el `.rdl` y el flujo lleven las mismas.
- El flujo no envía si el cierre cargado no es el esperado, no envía sin contratos y no reintenta.
- El PDF exportado y la captura del correo se versionan, porque la capacidad de prueba vence.

## Alternativas

- **Sincronizar el paginado con Git de Fabric.** Descartada: un paginado que nace en Git no se dibuja.
- **Repetir en el `.rdl` las fechas de los contratos en T-SQL.** Descartada: serían 2 definiciones de la misma cifra.
- **Activator o las suscripciones de Power BI.** Descartadas: piden un buzón del tenant.

## Consecuencias

- El paginado se publica a mano en cada área; no viaja con el despliegue.
- El flujo no se importa desde `flujo.json`: se arma con sus acciones y se completan área, modelo y conexiones.
- Con un buzón corporativo solo cambia la conexión de envío.
