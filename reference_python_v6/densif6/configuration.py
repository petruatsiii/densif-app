"""Lecture des fichiers de configuration (config/*.json) du v6.

Chaque constante du matériau est stockée avec ses métadonnées : valeur, unité, étiquette (LIT, DER, PROP, HYP, MES,
CAL), source, raison du choix, plage plausible. `valeur(mat, "paroi.E_cellulose_MPa")` renvoie le nombre seul ;
`entree(mat, ...)` renvoie tout le dictionnaire.

Une constante marquée « fige »: true (ou étiquette MES) n'est jamais recalibrée : c'est le moyen de remplacer une
valeur calibrée par une MESURE (DMA, micro-compression...) sans toucher au code.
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
        "materiau": charger_json("materiau_v6.json", dossier),
        "modele": charger_json("modele.json", dossier),
    }


def entree(mat: dict, cle: str) -> Any:
    obj: Any = mat
    for morceau in cle.split("."):
        if not isinstance(obj, dict) or morceau not in obj:
            raise ErreurConfiguration(f"Paramètre « {cle} » absent de materiau_v6.json")
        obj = obj[morceau]
    return obj


def valeur(mat: dict, cle: str) -> float:
    e = entree(mat, cle)
    if isinstance(e, dict):
        if "valeur" not in e:
            raise ErreurConfiguration(f"Paramètre « {cle} » sans champ 'valeur'")
        return float(e["valeur"])
    return float(e)


def est_fige(mat: dict, cle: str) -> bool:
    """Vrai si la constante ne doit pas être calibrée (mesurée, ou figée à la main)."""
    e = entree(mat, cle)
    return isinstance(e, dict) and (bool(e.get("fige")) or e.get("etiquette") == "MES")


def chemin_projet(projet: dict, cle: str) -> Path:
    p = Path(projet["chemins"][cle])
    return p if p.is_absolute() else RACINE / p


def parcourir(mat: dict, prefixe: str = ""):
    """(chemin, entrée) de chaque constante (dictionnaire avec « valeur »)."""
    for k, v in mat.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and "valeur" in v:
            yield prefixe + k, v
        elif isinstance(v, dict):
            yield from parcourir(v, prefixe + k + ".")
