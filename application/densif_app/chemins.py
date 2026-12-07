"""Emplacements des ressources, que l'application tourne depuis les sources ou depuis un installateur."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def racine_installee() -> Path:
    """Dossier installé qui contient contenu/ et reference_python/ (jamais modifié par une mise à jour)."""
    if getattr(sys, "frozen", False):                      # application installée (PyInstaller)
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]             # sources : racine du dépôt


def est_racine(d: Path) -> bool:
    """Dossier de ressources complet : contenu/ et reference_python/densif5/."""
    return (d / "contenu").is_dir() and (d / "reference_python" / "densif5").is_dir()


def racine_active() -> Path | None:
    """Ressources de la mise à jour de contenu active (dossier utilisateur, maj/ACTIF.json), None sans mise à jour."""
    import json
    f = dossier_utilisateur() / "maj" / "ACTIF.json"
    try:
        nom = json.loads(f.read_text(encoding="utf-8")).get("actif")
    except (OSError, ValueError):
        return None
    d = dossier_utilisateur() / "maj" / "versions" / str(nom) if nom else None
    return d if d is not None and est_racine(d) else None


def racine_ressources() -> Path:
    """Dossier qui contient contenu/ et reference_python/ : celui forcé par DENSIF_RACINE (tests de non-régression
    d'une mise à jour), sinon celui de la mise à jour de contenu active, sinon le dossier installé."""
    force = os.environ.get("DENSIF_RACINE")
    if force:
        return Path(force)
    return racine_active() or racine_installee()


def dossier_reference() -> Path:
    return racine_ressources() / "reference_python"


def dossier_contenu() -> Path:
    return racine_ressources() / "contenu"


def dossier_utilisateur() -> Path:
    """Dossier modifiable par l'utilisateur (jeux de constantes, mises à jour de contenu, résultats)."""
    force = os.environ.get("DENSIF_UTILISATEUR")          # tests : dossier utilisateur isolé
    if force:
        d = Path(force)
        d.mkdir(parents=True, exist_ok=True)
        return d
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
