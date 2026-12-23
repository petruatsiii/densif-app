"""Raccourci vers densif6/analyse/externe.py (validation sur des mesures publiées). Usage : python outils/validation_externe.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from densif6.analyse.externe import comparer as _comparer, rapport  # noqa: E402
from densif6.configuration import charger_tout  # noqa: E402


def comparer(cfg, dire=print):
    o = _comparer(cfg)
    dire(rapport(o))
    return o


if __name__ == "__main__":
    comparer(charger_tout())
