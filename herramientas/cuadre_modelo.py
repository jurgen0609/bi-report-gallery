"""Cuadra las cifras de control del generador y del prototipo con las que calcula el modelo.

Entradas  : ``reportes/<reporte>/qa/cuadre.json`` (manifiesto del sector con sus secciones,
            otros manifiestos con las suyas en ``adicionales``, códigos de cifra, las que el
            modelo no carga en ``fuera_del_modelo`` y, si el reporte tiene prototipo, su
            ``datos.json``, las cifras de otros turnos y las referencias escritas a mano), el
            TMDL del PBIP y, para escribir la evidencia, la medición de ``cuadrar_modelo.ps1``.
Salidas   : ``reportes/<reporte>/qa/cuadre-modelo.json``: esperado, obtenido y si cuadra por cifra,
            más la huella del TMDL medido. La capa ``cuadre_modelo`` del gate la vuelve a evaluar.
Ejecución : lo llama ``herramientas/cuadrar_modelo.ps1``; sale con 0 si todo cuadra y con 1 si no.
"""

import argparse
import hashlib
import json
import logging
from collections import Counter
from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, NamedTuple

RAIZ = Path(__file__).resolve().parents[1]
PATRON_DEFINICION = "*.SemanticModel/definition"
CODIGO_SALIDA_NO_CUADRA = 1
# Las medidas son de coma flotante y el prototipo suma decimales: se comparan a 4 decimales.
DECIMALES_PROTOTIPO = 4
# Decimales con que se guarda un número en datos.json: más que los 4 del gold, para no redondear
# dos veces una razón, y pocos para que el archivo no dependa del último bit de un double.
DECIMALES_DATOS = 6
# Texto que reemplaza un vacío de la clave en el código de una cifra del prototipo.
MARCA_TOTAL = "*"
# Secciones del manifiesto de las que salen las ``cifras``, si cuadre.json no declara otras.
SECCIONES_POR_DEFECTO = ["totales"]
# Secciones opcionales de cuadre.json con celdas esperadas y el prefijo de sus códigos.
SECCIONES_DE_DATOS = (("prototipo", ""), ("turnos", "turnos/"))

logger = logging.getLogger(__name__)


class CifraEsperada(NamedTuple):
    """Cifra de control con la precisión con que la entrega el generador.

    Attributes:
        codigo: código de la cifra en el manifiesto, o ``consulta/clave/columna`` del prototipo.
        valor: número o texto esperado; None si el prototipo deja la celda vacía.
        decimales: decimales significativos de un número; 0 exige igualdad exacta.
        decimales_origen: decimales con que la fuente guardó el número antes de llegar al
            cuadre; None si no pasó por ``normalizar_numero``.
    """

    codigo: str
    valor: Decimal | str | None
    decimales: int
    decimales_origen: int | None = None


class CuadreInvalidoError(Exception):
    """El cuadre no se puede dar por bueno: lleva la causa en una línea y el detalle por cifra."""

    def __init__(self, detalle: str, salida: str = "") -> None:
        """Guarda la causa y el detalle.

        Args:
            detalle: causa en una línea.
            salida: una línea por cifra que no cuadra, si hay.
        """
        super().__init__(detalle)
        self.detalle = detalle
        self.salida = salida


def normalizar_numero(valor: Decimal | float, decimales: int = DECIMALES_DATOS) -> float:
    """Deja un número con los decimales con que se guarda en ``datos.json``.

    La usan la extracción del prototipo y la comparación del cuadre, para que lo esperado y lo
    obtenido se redondeen por el mismo camino (ADR 0014).

    Args:
        valor: el número de DuckDB o del modelo.
        decimales: decimales con que se guarda.

    Returns:
        El número como float, con esos decimales.
    """
    return round(float(valor), decimales)


def convertir_celda(valor: Any) -> Decimal | str | None:
    """Deja una celda del prototipo con la forma en que se compara.

    Args:
        valor: la celda leída del JSON.

    Returns:
        El texto o el vacío tal cual; un número, con ``DECIMALES_PROTOTIPO`` decimales.
    """
    if valor is None or isinstance(valor, str):
        return valor
    return Decimal(valor).quantize(Decimal(1).scaleb(-DECIMALES_PROTOTIPO), ROUND_HALF_UP)


def leer_consulta(
    consulta: str,
    filas: Sequence[Mapping[str, Any]],
    clave: str | list[str] | None,
    omitir: set[str],
    prefijo: str = "",
) -> list[CifraEsperada]:
    """Convierte cada celda de una consulta del prototipo en una cifra esperada.

    Args:
        consulta: nombre de la consulta en ``datos.json``.
        filas: sus filas.
        clave: columna, o columnas, que identifican cada fila.
        omitir: columnas que no son un valor del modelo.
        prefijo: texto con que empieza el código de cada cifra.

    Returns:
        Una cifra por celda, con el código ``consulta/clave/columna``; una clave de varias
        columnas une sus valores con ``|``.

    Raises:
        CuadreInvalidoError: si no hay filas o la clave no las identifica una a una.
    """
    columnas_clave = clave if isinstance(clave, list) else [clave]
    # Un vacío en la clave es el total de esa dimensión y se escribe ``*`` en el código.
    claves = [
        "|".join(
            MARCA_TOTAL if fila.get(columna) is None else str(fila[columna])
            for columna in columnas_clave
        )
        for fila in filas
    ]
    if (
        not claves
        or any(columna not in fila for fila in filas for columna in columnas_clave)
        or len(set(claves)) != len(claves)
    ):
        raise CuadreInvalidoError(
            f"Prototipo inválido: {consulta} no tiene filas o una clave única por fila"
        )
    return [
        CifraEsperada(
            f"{prefijo}{consulta}/{codigo_clave}/{columna}",
            convertir_celda(valor),
            DECIMALES_PROTOTIPO,
            DECIMALES_DATOS,
        )
        for fila, codigo_clave in zip(filas, claves, strict=True)
        for columna, valor in fila.items()
        if columna not in columnas_clave and columna not in omitir
    ]


def leer_prototipo(
    raiz: Path, seccion: Mapping[str, Any], prefijo: str = ""
) -> list[CifraEsperada]:
    """Lee las cifras del prototipo aprobado que el modelo tiene que reproducir.

    Args:
        raiz: raíz del repo.
        seccion: ``datos`` (ruta del JSON con ``consultas``), ``claves`` (columna o columnas
            clave por consulta) y ``omitir`` (consultas y columnas que no se comparan).
        prefijo: texto con que empieza el código de cada cifra.

    Returns:
        Una cifra por celda de cada consulta no omitida.
    """
    texto = (raiz / seccion["datos"]).read_text(encoding="utf-8")
    consultas = json.loads(texto, parse_float=Decimal)["consultas"]
    omitir = set(seccion["omitir"])
    return [
        cifra
        for consulta, filas in consultas.items()
        if consulta not in omitir
        for cifra in leer_consulta(
            consulta, filas, seccion["claves"].get(consulta), omitir, prefijo
        )
    ]


class Fuente(NamedTuple):
    """Un manifiesto y las secciones suyas que el reporte cuadra.

    Attributes:
        manifiesto: contenido del manifiesto.
        secciones: secciones donde se buscan los códigos.
    """

    manifiesto: Mapping[str, Any]
    secciones: Sequence[str]


def leer_fuentes(raiz: Path, configuracion: Mapping[str, Any]) -> list[Fuente]:
    """Lee el manifiesto del sector y los ``adicionales`` que declara cuadre.json.

    Args:
        raiz: raíz del repo.
        configuracion: cuadre.json, con ``manifiesto`` y, si aportan, ``secciones`` y
            ``adicionales``, una lista de ``{manifiesto, secciones}``.

    Returns:
        Una fuente por manifiesto, primero la del sector.
    """
    entradas = [configuracion, *configuracion.get("adicionales", [])]
    return [
        Fuente(
            json.loads((raiz / entrada["manifiesto"]).read_text(encoding="utf-8")),
            entrada.get("secciones", SECCIONES_POR_DEFECTO),
        )
        for entrada in entradas
    ]


def leer_cifras_de_manifiestos(
    fuentes: Sequence[Fuente], codigos: Sequence[str]
) -> list[CifraEsperada]:
    """Lee de los manifiestos las cifras que el reporte cuadra.

    Args:
        fuentes: los manifiestos con sus secciones.
        codigos: códigos de las cifras, en el orden en que se cuadran.

    Returns:
        Una cifra por código, con su valor y sus decimales.

    Raises:
        CuadreInvalidoError: si un código no está en las secciones o está en más de una.
    """
    por_codigo: dict[str, Mapping[str, Any]] = {}
    repetidos = []
    for fuente in fuentes:
        for seccion in fuente.secciones:
            for codigo, cifra in fuente.manifiesto[seccion].items():
                if codigo in por_codigo:
                    repetidos.append(codigo)
                por_codigo[codigo] = cifra
    faltantes = [codigo for codigo in codigos if codigo not in por_codigo]
    if faltantes or repetidos or not codigos:
        causa = ", ".join(faltantes + repetidos) or "la lista está vacía"
        secciones = dict.fromkeys(seccion for fuente in fuentes for seccion in fuente.secciones)
        raise CuadreInvalidoError(
            f"Cifra inválida en las secciones {', '.join(secciones)}: {causa}"
        )
    return [
        CifraEsperada(
            codigo, Decimal(por_codigo[codigo]["valor"]), por_codigo[codigo]["decimales"]
        )
        for codigo in codigos
    ]


def validar_cobertura(
    fuentes: Sequence[Fuente], codigos: Sequence[str], fuera_del_modelo: Mapping[str, Any]
) -> None:
    """Exige que cada cifra de los manifiestos se cuadre o se declare fuera del modelo.

    Args:
        fuentes: los manifiestos con sus secciones.
        codigos: códigos de ``cifras``, las que el modelo calcula.
        fuera_del_modelo: ``motivo`` y ``cifras``, las que el modelo no carga y se prueban en
            Python y SQL; vacío si el reporte no declara ninguna.

    Raises:
        CuadreInvalidoError: si una cifra no está en ninguna lista, está en las dos, una
            declarada fuera no existe en el manifiesto o falta el motivo.
    """
    existentes = {
        codigo
        for fuente in fuentes
        for seccion in fuente.secciones
        for codigo in fuente.manifiesto[seccion]
    }
    fuera = fuera_del_modelo.get("cifras", [])
    sin_motivo = ["la lista"] if fuera and not fuera_del_modelo.get("motivo") else []
    problemas = {
        "sin declarar": sorted(existentes - set(codigos) - set(fuera)),
        "en cifras y en fuera_del_modelo": sorted(set(codigos) & set(fuera)),
        "fuera_del_modelo sin manifiesto": sorted(set(fuera) - existentes),
        "fuera_del_modelo sin motivo": sin_motivo,
    }
    causas = (f"{causa}: {', '.join(lista)}" for causa, lista in problemas.items() if lista)
    detalle = "; ".join(causas)
    if detalle:
        raise CuadreInvalidoError(f"Cobertura inválida: {detalle}")


def leer_referencias(referencias: Sequence[Mapping[str, Any]]) -> list[CifraEsperada]:
    """Lee las cifras de referencia que cuadre.json declara a mano.

    Args:
        referencias: una entrada por cifra, con ``codigo``, ``valor`` y ``decimales``; un
            ``valor`` nulo exige que el modelo la deje vacía y uno de texto, el mismo texto.

    Returns:
        Una cifra por entrada.
    """
    return [
        CifraEsperada(
            referencia["codigo"],
            referencia["valor"]
            if referencia["valor"] is None or isinstance(referencia["valor"], str)
            else Decimal(str(referencia["valor"])),
            referencia["decimales"],
        )
        for referencia in referencias
    ]


def leer_esperadas(raiz: Path, carpeta: Path) -> dict[str, CifraEsperada]:
    """Lee las cifras que el reporte tiene que cuadrar: del manifiesto, del prototipo y a mano.

    Args:
        raiz: raíz del repo.
        carpeta: ``reportes/<reporte>``.

    Returns:
        Cada cifra por su código: las de ``cuadre.json`` en su orden, después las del prototipo,
        las de ``turnos`` y al final las ``referencias``.

    Raises:
        CuadreInvalidoError: si falta la configuración, el manifiesto no trae una cifra, una
            cifra del manifiesto no se cuadra ni se declara fuera del modelo, una consulta no
            se puede identificar o un código se repite.
    """
    ruta = carpeta / "qa" / "cuadre.json"
    if not ruta.is_file():
        raise CuadreInvalidoError(f"Falta {carpeta.name}/qa/cuadre.json")
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    fuentes = leer_fuentes(raiz, configuracion)
    esperadas = leer_cifras_de_manifiestos(fuentes, configuracion["cifras"])
    validar_cobertura(fuentes, configuracion["cifras"], configuracion.get("fuera_del_modelo", {}))
    for seccion, prefijo in SECCIONES_DE_DATOS:
        if seccion in configuracion:
            esperadas += leer_prototipo(raiz, configuracion[seccion], prefijo)
    esperadas += leer_referencias(configuracion.get("referencias", []))
    por_codigo = {cifra.codigo: cifra for cifra in esperadas}
    if len(por_codigo) != len(esperadas):
        veces = Counter(cifra.codigo for cifra in esperadas)
        repetidos = ", ".join(codigo for codigo, total in veces.items() if total > 1)
        raise CuadreInvalidoError(f"Código repetido en {carpeta.name}: {repetidos}")
    return por_codigo


def buscar_definicion(carpeta_pbip: Path) -> Path:
    """Ubica la carpeta ``definition`` del único modelo semántico del PBIP.

    Args:
        carpeta_pbip: carpeta que contiene el ``.pbip``.

    Returns:
        La carpeta con el TMDL.

    Raises:
        CuadreInvalidoError: si no hay exactamente un modelo.
    """
    definiciones = sorted(carpeta_pbip.glob(PATRON_DEFINICION))
    if len(definiciones) != 1:
        raise CuadreInvalidoError(
            f"Se esperaba un modelo semántico en {carpeta_pbip.name}; hay {len(definiciones)}"
        )
    return definiciones[0]


def calcular_huella(carpeta_definicion: Path) -> str:
    """Calcula la huella sha256 del TMDL: rutas relativas y contenido de cada archivo.

    Args:
        carpeta_definicion: carpeta ``definition`` del modelo.

    Returns:
        La huella en hexadecimal.
    """
    huella = hashlib.sha256()
    # Orden por la ruta en texto: Path ordena sin mayúsculas en Windows y con ellas en Linux.
    archivos = sorted(
        (ruta.relative_to(carpeta_definicion).as_posix(), ruta)
        for ruta in carpeta_definicion.rglob("*")
        if ruta.is_file()
    )
    for relativa, ruta in archivos:
        # Desktop escribe CRLF y git guarda LF: sin normalizar, la huella del CI no sería la local.
        contenido = ruta.read_bytes().replace(b"\r\n", b"\n")
        huella.update(relativa.encode("utf-8") + b"\0")
        huella.update(contenido + b"\0")
    return huella.hexdigest()


def comparar(esperada: CifraEsperada, obtenido: float | str | None) -> str | None:
    """Compara una cifra del modelo con la del generador.

    Args:
        esperada: la cifra del manifiesto o del prototipo.
        obtenido: el número o el texto que calcula el modelo; None si lo deja en blanco.

    Returns:
        None si cuadra; si no, el motivo en una línea.
    """
    if esperada.valor is None:
        if obtenido is None:
            return None
        return f"{esperada.codigo}: el prototipo la deja vacía y el modelo da {obtenido}"
    if obtenido is None:
        return f"{esperada.codigo}: el modelo no la calcula"
    distinto = f"{esperada.codigo}: el modelo da {obtenido} y se espera {esperada.valor}"
    # Un texto solo cuadra con el mismo texto: nunca con un número escrito igual.
    if isinstance(esperada.valor, str) or isinstance(obtenido, str):
        return None if obtenido == esperada.valor else f"{distinto} (comparación de texto)"
    # Lo esperado de un datos.json pasó por normalizar_numero: lo obtenido también (ADR 0014).
    if esperada.decimales_origen is not None:
        obtenido = normalizar_numero(obtenido, esperada.decimales_origen)
    # str evita el ruido binario del float.
    valor = Decimal(str(obtenido))
    # Sin decimales es un conteo: se exige igualdad exacta, sin redondeo.
    if esperada.decimales:
        valor = valor.quantize(Decimal(1).scaleb(-esperada.decimales), ROUND_HALF_UP)
    return None if valor == esperada.valor else distinto


def armar_evidencia(
    esperadas: Mapping[str, CifraEsperada], medicion: Mapping[str, Any], huella: str
) -> dict[str, Any]:
    """Arma la evidencia del cuadre a partir de la medición del modelo.

    Args:
        esperadas: las cifras esperadas, por código.
        medicion: ``medido``, ``desktop`` y ``cifras`` con ``codigo`` y ``obtenido``.
        huella: la huella del TMDL que Desktop tenía abierto.

    Returns:
        La evidencia, lista para guardar como JSON.
    """
    medidas = {fila["codigo"]: fila["obtenido"] for fila in medicion["cifras"]}
    cifras = [
        {
            "codigo": codigo,
            "esperado": None if esperada.valor is None else str(esperada.valor),
            "obtenido": medidas.get(codigo),
            "cuadra": comparar(esperada, medidas.get(codigo)) is None,
        }
        for codigo, esperada in esperadas.items()
    ]
    return {
        "medido": medicion["medido"],
        "desktop": medicion["desktop"],
        "huella": huella,
        "cifras": cifras,
    }


def evaluar_cuadre(
    esperadas: Mapping[str, CifraEsperada],
    evidencia: Mapping[str, Any] | None,
    huella: str | None = None,
) -> str:
    """Vuelve a evaluar la evidencia contra lo esperado y, si se pide, contra el TMDL del momento.

    Args:
        esperadas: las cifras esperadas de hoy, por código.
        evidencia: el contenido de ``cuadre-modelo.json``; None si no existe.
        huella: la huella del TMDL actual; None donde el modelo no está para compararla.

    Returns:
        El detalle: cuántas cifras cuadran y cuándo se midió.

    Raises:
        CuadreInvalidoError: si falta la evidencia, el TMDL cambió, falta una cifra o no cuadra.
    """
    if evidencia is None:
        raise CuadreInvalidoError("Falta la evidencia: correr herramientas/cuadrar_modelo.ps1")
    if huella is not None and evidencia["huella"] != huella:
        raise CuadreInvalidoError(
            "El TMDL cambió después de la medición: correr herramientas/cuadrar_modelo.ps1"
        )
    medidas = {fila["codigo"]: fila["obtenido"] for fila in evidencia["cifras"]}
    motivos = [
        motivo
        for codigo, esperada in esperadas.items()
        if (motivo := comparar(esperada, medidas.get(codigo))) is not None
    ]
    if motivos:
        raise CuadreInvalidoError(
            f"Cifras de control que no cuadran con el modelo: {len(motivos)}", "\n".join(motivos)
        )
    return f"{len(esperadas)} cifras cuadran con el modelo medido el {evidencia['medido']}"


def serializar_evidencia(evidencia: Mapping[str, Any]) -> str:
    """Escribe la evidencia como JSON con una cifra por línea.

    Args:
        evidencia: la que arma ``armar_evidencia``.

    Returns:
        El texto del archivo, con salto final.
    """
    cabecera = "".join(
        f"  {json.dumps(clave)}: {json.dumps(valor, ensure_ascii=False)},\n"
        for clave, valor in evidencia.items()
        if clave != "cifras"
    )
    cifras = ",\n".join(
        f"    {json.dumps(cifra, ensure_ascii=False)}" for cifra in evidencia["cifras"]
    )
    return f'{{\n{cabecera}  "cifras": [\n{cifras}\n  ]\n}}\n'


def leer_evidencia(ruta: Path) -> dict[str, Any] | None:
    """Lee la evidencia del cuadre.

    Args:
        ruta: archivo de la evidencia.

    Returns:
        Su contenido, o None si no existe.
    """
    if not ruta.is_file():
        return None
    return json.loads(ruta.read_text(encoding="utf-8"))


def evaluar_reporte(raiz: Path, carpeta: Path, huella: str | None = None) -> str:
    """Evalúa la evidencia versionada de un reporte.

    Args:
        raiz: raíz del repo.
        carpeta: ``reportes/<reporte>``.
        huella: la huella del TMDL actual, para exigir que la evidencia sea de ese modelo.

    Returns:
        El detalle del cuadre.
    """
    esperadas = leer_esperadas(raiz, carpeta)
    evidencia = leer_evidencia(carpeta / "qa" / "cuadre-modelo.json")
    return evaluar_cuadre(esperadas, evidencia, huella)


def main(argumentos: Sequence[str] | None = None) -> int:
    """Punto de entrada: escribe la evidencia de una medición y dice si cuadra.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 si todas las cifras cuadran, 1 si no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    parser.add_argument("--medicion", type=Path, required=True, help="JSON de cuadrar_modelo.ps1")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpeta = RAIZ / "reportes" / opciones.reporte
    medicion = json.loads(opciones.medicion.read_text(encoding="utf-8-sig"))
    esperadas = leer_esperadas(RAIZ, carpeta)
    huella = calcular_huella(buscar_definicion(carpeta / "pbip"))
    evidencia = armar_evidencia(esperadas, medicion, huella)
    # newline vacío no traduce los saltos: la evidencia queda en LF también en Windows.
    (carpeta / "qa" / "cuadre-modelo.json").write_text(
        serializar_evidencia(evidencia), encoding="utf-8", newline=""
    )
    try:
        logger.info(evaluar_cuadre(esperadas, evidencia, huella))
    except CuadreInvalidoError as error:
        logger.error("%s\n%s", error.detalle, error.salida)
        return CODIGO_SALIDA_NO_CUADRA
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
