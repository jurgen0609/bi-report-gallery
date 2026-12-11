"""Prueba negativa del embudo de Comercial sobre una copia con el dato alterado.

Entradas  : ``transformacion/``, ``datos/banca/`` y el manifiesto de banca.
Salidas   : una solicitud desembolsada con otro monto frena en la cifra C10.
Ejecución : necesita los datos que deja ``herramientas.construir_datos``.
"""

import shutil
import subprocess
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from herramientas.construir_datos import RAIZ, armar_comando_dbt


def alterar_monto(ruta: Path) -> None:
    """Suma una unidad al monto de la primera solicitud desembolsada."""
    tabla = pq.read_table(ruta)
    primera = tabla["IdSolicitud"].filter(pc.equal(tabla["Estado"], "Desembolsada"))[0]
    posicion = tabla.column_names.index("MontoSolicitado")
    monto = tabla["MontoSolicitado"]
    alterado = pc.if_else(pc.equal(tabla["IdSolicitud"], primera), pc.add(monto, 1), monto)
    tabla = tabla.set_column(posicion, "MontoSolicitado", alterado.cast(pa.decimal128(18, 4)))
    pq.write_table(tabla, ruta)


def test_un_monto_distinto_en_una_solicitud_desembolsada_frena(tmp_path: Path):
    shutil.copytree(
        RAIZ / "transformacion",
        tmp_path / "transformacion",
        ignore=shutil.ignore_patterns("target", "logs", "muestra", "mineria"),
    )
    shutil.copytree(RAIZ / "datos" / "banca", tmp_path / "datos" / "banca")
    (tmp_path / "gold" / "banca").mkdir(parents=True)
    alterar_monto(tmp_path / "datos" / "banca" / "solicitud.parquet")

    resultado = subprocess.run(
        [*armar_comando_dbt("build"), "--select", "+banca_c10_desembolsadas"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert resultado.returncode != 0
    assert "FAIL 1 banca_c10_desembolsadas" in resultado.stdout, resultado.stdout
