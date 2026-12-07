"""Sonda: comprueba que el CI da NO-GO cuando una prueba falla. No llega a main."""

import pytest


def test_sonda_falla_a_proposito() -> None:
    """Falla siempre."""
    pytest.fail("Sonda del CI: falla a propósito")
