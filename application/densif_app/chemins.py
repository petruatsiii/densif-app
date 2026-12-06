"""Emplacements des ressources, que l'application tourne depuis les sources ou depuis un installateur."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def racine_ressources() -> Path:
    """Dossier qui contient contenu/ et reference_python/."""
    if getattr(sys, "frozen", False):                      # application installée (PyInstaller)
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]             # sources : racine du dépôt


def dossier_reference() -> Path:
    return racine_ressources() / "reference_python"


def dossier_contenu() -> Path:
    return racine_ressources() / "contenu"


def dossier_utilisateur() -> Path:
    """Dossier modifiable par l'utilisateur (jeux de constantes, mises à jour de contenu, résultats)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / "densif-app"
    d.mkdir(parents=True, exist_ok=True)
    return d


def activer_reference() -> None:
    """Rend le moteur Python de référence (densif5) importable."""
    p = str(dossier_reference())
    if p not in sys.path:
        sys.path.insert(0, p)
