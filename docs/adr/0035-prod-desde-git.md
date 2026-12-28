# ADR 0035: PROD de Retención sale de Git, con lo que cambia por área puesto en el área

- Estado: aceptada
- Fecha: 2026-12-26

## Contexto

El área de producción sincroniza `main` con un token de solo lectura: el repo es público y un commit desde Fabric
publicaría sus ids. Al traer los cuadernos aparecieron dos problemas. Las celdas `# MAGIC %run x` llegaban como
`%run x%run x`, y el lakehouse predeterminado no se reasigna solo: puesto a mano, se pierde en la siguiente
actualización.

## Decisión

- `%run` se escribe como línea suelta, que es como Fabric lo guarda. `# MAGIC` queda para las celdas `%%`.
- El lakehouse se fija en la primera celda de código, con `%%configure` y `defaultLakehouse` por nombre: el mismo
  archivo sirve en desarrollo y producción, sin ids.
- El servidor y la base del modelo, su conexión y el pipeline se completan en cada área.
- `herramientas/cuaderno_fabric.py` comenta el `%run` para que ruff, los linters y las pruebas lean el cuaderno como
  Python.

## Alternativas

- **Dejar `# MAGIC %run` y corregir las celdas tras cada actualización.** Descartada: un paso manual que, olvidado,
  hace fallar la carga.
- **Versionar los ids de cada área.** Descartada: el repo es público.
- **`fabric-cicd` con una entidad de servicio.** Reemplazaría los parámetros al desplegar. Es el paso siguiente si
  hubiera más áreas; con una sola no compensa.

## Consecuencias

- Un área nueva se levanta desde `main`: se crean el lakehouse, la base SQL y el Warehouse con los mismos nombres, se
  cargan y se completan los parámetros. En producción las 11 tablas de gold salieron iguales, fila por fila, a las
  versionadas.
- Los cuadernos con `%run` no son Python válido tal como están: `ruff.toml` los excluye de su pasada general y el gate
  los revisa sobre una copia.
- Cambiar los parámetros del modelo deja el área distinta de Git en esa sola parte.
