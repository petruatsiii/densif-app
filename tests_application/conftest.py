import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# dossier utilisateur isolé (jeux de constantes, mises à jour) : les tests ne touchent pas celui de l'utilisateur
import tempfile  # noqa: E402
os.environ.setdefault("DENSIF_UTILISATEUR", tempfile.mkdtemp(prefix="densif_tests_utilisateur_"))
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "application"))

import gc  # noqa: E402

import pytest  # noqa: E402

gc.disable()        # ramasse-miettes seulement dans le fil principal, après chaque test (comme l'application)


@pytest.fixture(autouse=True)
def _ramasser_dans_le_fil_principal():
    """Après chaque test : objets Qt orphelins (fenêtres des tests précédents) détruits ici, dans le fil principal.
    Sinon le ramasse-miettes peut se déclencher dans un fil de calcul (QThread) : il y détruit un QObject (verrou
    interne de Qt pris) puis attend le GIL, tandis que le fil principal, qui tient le GIL, détruit un autre QObject et
    attend ce verrou : les deux se bloquent (observé : test_interieur::test_page figé, PySide6 6.12.1)."""
    yield
    gc.collect()
