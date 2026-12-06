"""Lecture des fichiers de configuration (config/*.json).

Les paramètres matériau sont stockés avec leur métadonnée (valeur, unité,
étiquette, source). `valeur(mat, "tg_lignine.k")` renvoie le nombre seul ;
`entree(mat, "tg_lignine.k")` renvoie tout le dictionnaire.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parent.parent


class ErreurConfiguration(Exception):
    """Configuration absente ou incohérente (message destiné à l'utilisateur)."""


def charger_json(nom: str, dossier: Path | None = None) -> dict:
    chemin = (dossier or RACINE / "config") / nom
    if not chemin.exists():
        raise ErreurConfiguration(f"Fichier de configuration introuvable : {chemin}")
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ErreurConfiguration(f"{chemin.name} n'est pas un JSON valide (ligne {err.lineno}) : {err.msg}")


def charger_tout(dossier: Path | None = None) -> dict:
    """{'projet': ..., 'materiau': ..., 'modele': ...}"""
    return {
        "projet": charger_json("projet.json", dossier),
        "materiau": charger_json("materiau_peuplier.json", dossier),
        "modele": charger_json("modele.json", dossier),
    }


def entree(mat: dict, cle: str) -> Any:
    """Entrée brute à un chemin pointé, ex. 'tg_lignine.k'."""
    obj: Any = mat
    for morceau in cle.split("."):
        if not isinstance(obj, dict) or morceau not in obj:
            raise ErreurConfiguration(f"Paramètre « {cle} » absent de materiau_peuplier.json")
        obj = obj[morceau]
    return obj


def valeur(mat: dict, cle: str) -> float:
    """Valeur numérique d'un paramètre matériau."""
    e = entree(mat, cle)
    if isinstance(e, dict):
        if "valeur" not in e:
            raise ErreurConfiguration(f"Paramètre « {cle} » sans champ 'valeur'")
        return float(e["valeur"])
    return float(e)


def chemin_projet(projet: dict, cle: str) -> Path:
    return RACINE / projet["chemins"][cle]
