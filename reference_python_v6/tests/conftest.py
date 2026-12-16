import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def config():
    from densif6.configuration import charger_tout
    return charger_tout()


@pytest.fixture(scope="session")
def essais(config):
    from densif6.donnees.chargement import charger_essais
    return charger_essais(config, journal=lambda *a: None)


@pytest.fixture(scope="session")
def p(config):
    from densif6.physique import parametres as prm
    return prm.construire(config)
