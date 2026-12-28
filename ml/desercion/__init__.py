"""Modelo de abandono del reporte de educación (spec en reportes/desercion-educacion/spec.md)."""


class ParadaModeloError(Exception):
    """Una parada de la spec (D16 y D32): la corrida no sigue sin resolverla."""
