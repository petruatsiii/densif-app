"""Découpage calibration / validation.

Calibration : pièces de la sélection config/projet.json → calibration.selection (par défaut phase A,
réplicat 1 : 18 pièces, une par condition humidité × température × maintien).
Validation : toutes les autres pièces à la même vitesse, en excluant les ÉCHANTILLONS utilisés en
calibration (des pièces voisines dans une même planche ne sont pas des données indépendantes).
"""
from __future__ import annotations

from ..donnees.chargement import selectionner


def decouper(lignes: list[dict], projet: dict, selection: str | None = None) -> tuple[list[dict], list[dict]]:
    """selection : nom d'une sélection de config/projet.json ; par défaut calibration.selection (chargements).
    Les maintiens, le test du modèle minimal et la méthode E2b utilisent calibration.selection_reference
    (phase A, réplicat 1) : voir reference()."""
    c = projet["calibration"]
    v = c.get("vitesse_mm_min", 20.0)
    L = [l for l in lignes if l["v_mm_min"] == v]
    sel = selectionner([l["essai"] for l in L], projet["selections"][selection or c["selection"]])
    codes = {e.code for e in sel}
    ech = {e.echantillon for e in sel}
    return [l for l in L if l["code"] in codes], [l for l in L if l["essai"].echantillon not in ech]


def reference(lignes: list[dict], projet: dict) -> tuple[list[dict], list[dict]]:
    """Découpage de référence (phase A, réplicat 1 / autres échantillons) : maintiens, modèle minimal, E2b."""
    return decouper(lignes, projet, projet["calibration"].get("selection_reference", "calibration"))


def plis_replicats(lignes: list[dict], projet: dict) -> list[tuple[str, list[dict], list[dict]]]:
    """Validation croisée E4b : pour chaque réplicat r de la phase A, calibration sur les autres pièces de la
    phase A, test sur le réplicat r (échantillons disjoints) ; puis calibration sur toute la phase A, test sur
    les pièces des autres phases (planches et conditionnements différents)."""
    v = projet["calibration"].get("vitesse_mm_min", 20.0)
    L = [l for l in lignes if l["v_mm_min"] == v]
    A = [l for l in L if l["essai"].phase == "A"]
    reps = sorted({l["essai"].replicat for l in A if l["essai"].replicat is not None})
    plis = [(f"réplicat {r:g}", [l for l in A if l["essai"].replicat != r], [l for l in A if l["essai"].replicat == r])
            for r in reps]
    autres = [l for l in L if l["essai"].phase != "A"]
    if autres:
        plis.append(("autres phases", A, autres))
    return plis
