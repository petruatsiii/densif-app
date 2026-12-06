"""Tests de croisement : le moteur C++ (densif_core) doit reproduire le moteur Python de référence."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "reference_python"))
