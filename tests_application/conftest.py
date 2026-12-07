import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# dossier utilisateur isolé (jeux de constantes, mises à jour) : les tests ne touchent pas celui de l'utilisateur
import tempfile  # noqa: E402
os.environ.setdefault("DENSIF_UTILISATEUR", tempfile.mkdtemp(prefix="densif_tests_utilisateur_"))
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "application"))
