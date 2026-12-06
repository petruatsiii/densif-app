"""Outils partagés par les tests (données chargées une seule fois)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from densif5.configuration import charger_tout  # noqa: E402


@pytest.fixture(scope="session")
def config():
    return charger_tout()


@pytest.fixture(scope="session")
def essais(config):
    from densif5.donnees.chargement import charger_essais
    return charger_essais(config, journal=lambda *a: None)


@pytest.fixture(scope="session")
def exploration(config):
    from densif5.analyse import exploration as ex
    return ex.explorer(config, journal=lambda *a: None)
