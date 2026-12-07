# ADR 0002: la misma semilla da los mismos bytes

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V0 paso 2

## Contexto

Las cifras de cada reporte se publican y se comparan entre el generador, dbt y el modelo de Power BI. Si una
corrida nueva cambia los datos, ninguna cifra publicada se puede volver a comprobar.

## Decisión

Cada sector usa una sola semilla, y cada flujo de azar deriva la suya del par semilla y nombre
(`generadores/comun/azar.py`). Los montos se sortean en céntimos enteros y se guardan como decimal. Los
Parquet se escriben ordenados por una clave sin repetidos, con zstd y parámetros fijos. Los datos no se
versionan; sí el manifiesto de cada sector, con el sha256 de cada archivo y las cifras de control.

## Alternativas

- Versionar los Parquet: el historial crece con cada cambio del generador y el diff no se lee.
- Un solo flujo de azar: agregar una tabla cambiaría todas las siguientes.
- Comparar solo conteos y sumas: dos archivos distintos pueden sumar igual.

## Consecuencias

Subir NumPy o PyArrow puede cambiar los bytes: la prueba del manifiesto falla y el cambio se revisa antes de
aceptarlo. Las versiones quedan fijadas en `restricciones.txt`.
