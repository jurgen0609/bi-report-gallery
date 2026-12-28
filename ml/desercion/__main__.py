"""Valida el modelo de abandono y, en la etapa completa, lo mide sobre la prueba.

Entradas  : ``datos/galeria.duckdb`` con ``stg_alumno`` y ``educacion_dim_carrera``.
Salidas   : etapa ``validacion``: las métricas en el log, sin tocar la prueba. Etapa ``completa``:
            ``datos/educacion/modelo/``, ``manifiesto.json`` y ``registro_prueba.json``.
Ejecución : ``.venv/Scripts/python -m ml.desercion [--etapa completa]``; reejecutable, pero la
            primera corrida completa exige el código con commit y queda registrada.
"""

import argparse
import logging
import tempfile
from pathlib import Path

from generadores.comun.salida import escribir_sector
from generadores.educacion.__main__ import SEMILLA
from ml.desercion import ParadaModeloError, registro
from ml.desercion.corrida import Corrida, correr_prueba
from ml.desercion.datos import Alumnos, exigir_particion, leer_tablas, partir
from ml.desercion.modelos import crear_logistica, entrenar
from ml.desercion.validacion import Validacion, exigir_eleccion, validar
from ml.desercion.variables import LISTA_BLANCA, LISTA_SENSIBILIDAD

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = Path(__file__).resolve().parent
RUTA_BASE = RAIZ / "datos" / "galeria.duckdb"
CARPETA_SALIDA = RAIZ / "datos" / "educacion" / "modelo"
RUTA_MANIFIESTO = CARPETA / "manifiesto.json"
RUTA_REGISTRO = CARPETA / "registro_prueba.json"
ETAPA_VALIDACION = "validacion"
ETAPA_COMPLETA = "completa"
CODIGO_PARADA = 1

logger = logging.getLogger(__name__)


def informar(validacion: Validacion) -> None:
    """Escribe en el log cada métrica de validación con sus 5 pliegues.

    Args:
        validacion: el resultado de la validación cruzada.
    """
    for modelo, metricas in validacion.medias.items():
        for metrica, media in metricas.items():
            pliegues = [pliegue[modelo][metrica] for pliegue in validacion.pliegues]
            valores = " ".join(f"{valor:.4f}" for valor in pliegues)
            logger.info("%s %s: media %.4f, pliegues %s", modelo, metrica, media, valores)
    logger.info("Método de la lista: %s", validacion.metodo_lista)


def validar_entrenamiento(entrenamiento: Alumnos) -> Validacion:
    """Valida, informa y exige las paradas que se deciden antes de abrir la prueba.

    Args:
        entrenamiento: alumnos de entrenamiento.

    Returns:
        La validación.

    Raises:
        ParadaModeloError: si gana el boosting o la logística no converge.
    """
    validacion = validar(entrenamiento, SEMILLA)
    informar(validacion)
    exigir_eleccion(validacion.medias)
    # D32 alcanza al reentrenamiento: se comprueba con todo el entrenamiento.
    for variables in (LISTA_BLANCA, LISTA_SENSIBILIDAD):
        entrenar(crear_logistica(), variables, entrenamiento)
    return validacion


def escribir(corrida: Corrida, carpeta: Path, ruta_manifiesto: Path) -> str:
    """Escribe las tablas y el manifiesto del modelo.

    Args:
        corrida: lo que entregó la corrida de prueba.
        carpeta: destino de los Parquet.
        ruta_manifiesto: destino del manifiesto.

    Returns:
        El sha256 del Parquet de predicciones.
    """
    manifiesto = escribir_sector(
        "educacion",
        SEMILLA,
        corrida.tablas,
        corrida.totales,
        carpeta,
        ruta_manifiesto,
        extras=corrida.extras,
    )
    return next(
        archivo["sha256"]
        for archivo in manifiesto["archivos"]
        if archivo["nombre"] == "prediccion.parquet"
    )


def publicar(corrida: Corrida, opciones: argparse.Namespace, commit: str | None) -> None:
    """Escribe las salidas solo si concuerdan con el registro de la prueba.

    Args:
        corrida: lo que entregó la corrida de prueba.
        opciones: rutas de salida.
        commit: el del código en la primera corrida; ``None`` si ya hay registro.

    Raises:
        ParadaModeloError: si las predicciones no son las registradas.
    """
    # Se escribe primero aparte: una corrida que no concuerda no pisa las salidas.
    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal)
        huella = escribir(corrida, carpeta, carpeta / "manifiesto.json")
    if commit is None:
        registro.exigir_huella(opciones.registro, huella)
    escribir(corrida, opciones.salida, opciones.manifiesto)
    if commit is not None:
        registro.registrar(opciones.registro, commit, huella)
    logger.info("Predicciones con huella %s", huella)


def correr(opciones: argparse.Namespace) -> None:
    """Corre la etapa pedida.

    Args:
        opciones: etapa y rutas.

    Raises:
        ParadaModeloError: en cualquiera de las paradas de la spec.
    """
    alumnos, carreras = leer_tablas(opciones.base, RAIZ)
    entrenamiento, prueba = partir(alumnos, SEMILLA)
    exigir_particion(entrenamiento, prueba)
    validacion = validar_entrenamiento(entrenamiento)
    if opciones.etapa == ETAPA_VALIDACION:
        logger.info("Prueba sin abrir")
        return
    # El commit se lee antes de predecir: sin él, la prueba no se abre.
    commit = None if opciones.registro.is_file() else registro.leer_commit(RAIZ)
    publicar(correr_prueba(entrenamiento, prueba, validacion, carreras), opciones, commit)


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: interpreta los argumentos y corre la etapa.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al terminar y 1 en una parada de la spec.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--etapa", choices=[ETAPA_VALIDACION, ETAPA_COMPLETA], default=ETAPA_VALIDACION
    )
    parser.add_argument("--base", type=Path, default=RUTA_BASE)
    parser.add_argument("--salida", type=Path, default=CARPETA_SALIDA)
    parser.add_argument("--manifiesto", type=Path, default=RUTA_MANIFIESTO)
    parser.add_argument("--registro", type=Path, default=RUTA_REGISTRO)
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        correr(opciones)
    except ParadaModeloError as parada:
        logger.error("%s", parada)
        return CODIGO_PARADA
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
