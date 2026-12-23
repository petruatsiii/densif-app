"""Comparaison v6 / v5 (E14) / plancher, sur EXACTEMENT les mêmes pièces et avec les mêmes définitions.

Les prédictions du v5 viennent de reference_v5/reference_v5_E14.json : chaque pièce de la phase A y est prévue par
le v5 calibré SANS sa planche (constantes de chaque pli de la validation E14). Le fichier se régénère avec
outils/reference_v5.py depuis un dossier du v5.
"""
from __future__ import annotations

import json

import numpy as np

from ..configuration import RACINE
from . import evaluation as ev

CHEMIN_V5 = RACINE / "reference_v5" / "reference_v5_E14.json"

GRANDEURS = [
    ("courbe_rms_log", "Courbe de chargement (RMS log10 σ)", "{:.3f}"),
    ("courbe_biais_log", "Courbe de chargement (biais log10 σ)", "{:+.3f}"),
    ("maintien_rms", "Maintiens 1–600 s (RMS sur r)", "{:.3f}"),
    ("e_apres_rms_mm", "Épaisseur après sortie (RMS, mm)", "{:.2f}"),
    ("e_apres_biais_mm", "Épaisseur après sortie (biais, mm)", "{:+.2f}"),
    ("instantane_rms_mm", "Recouvrance pendant la remontée (RMS, mm)", "{:.2f}"),
    ("differe_rms_mm", "Recouvrance pendant le suivi (RMS, mm)", "{:.2f}"),
    ("suivi_rms_mm", "Courbe d'épaisseur pendant le suivi (RMS, mm)", "{:.2f}"),
    ("remontee_rms_log", "Force pendant la remontée (RMS log10 F)", "{:.3f}"),
    ("eau_biais_pts", "Eau perdue pendant l'essai, contre les pesées (biais, points)", "{:+.2f}"),
    ("eau_rms_pts", "Eau perdue pendant l'essai, contre les pesées (RMS, points)", "{:.2f}"),
]


def charger_v5() -> dict:
    if not CHEMIN_V5.exists():
        return {}
    return json.loads(CHEMIN_V5.read_text(encoding="utf-8"))["pieces"]


def lignes_v5(codes, essais_par_code) -> list[dict]:
    """Lignes « v5 » au format de l'évaluation v6 (mêmes définitions), pour les pièces données."""
    V = charger_v5()
    out = []
    for c in codes:
        if c not in V:
            continue
        v = V[c]
        e = essais_par_code[c]
        o = {"code": c, "rms_log": v["rms_log"], "biais_log": v["biais_log"], "forme": v.get("forme")}
        if "maintien_rms" in v:
            o["maintien_rms"] = v["maintien_rms"]
        if "ecart_mm" in v:
            o["ecart_mm"] = v["ecart_mm"]
        m = ev.mesures_ouverture(e)
        if m and "instantane_prevu_mm" in v:
            o.update(instantane_prevu_mm=v["instantane_prevu_mm"], instantane_mesure_mm=m["instantane_mm"],
                     differe_prevu_mm=v["differe_prevu_mm"], differe_mesure_mm=m["differe_mm"])
        for k in ("suivi_rms_mm", "remontee_rms_log"):
            if k in v:
                o[k] = v[k]
        out.append(o)
    return out


def tableau(s6: dict, s5: dict | None, pl: dict | None) -> str:
    lignes = ["| Grandeur (pièces jamais vues) | v6 | v5 (E14) | Plancher |", "|---|---|---|---|"]
    for k, nom, fmt in GRANDEURS:
        f = lambda d: (fmt.format(d[k]) if d and k in d and d[k] is not None and np.isfinite(d[k]) else "—")
        lignes.append(f"| {nom} | {f(s6)} | {f(s5)} | {f(pl)} |")
    return "\n".join(lignes)


def tableau_forme(f6: dict, f5: dict | None) -> str:
    from ..mesure.forme import CRITERES
    noms = {"E_app": "module apparent (log10)", "sigma_y": "limite élastique (log10)", "sigma_pl": "plateau (log10)",
            "pente_rel": "pente du plateau", "eps_D": "début de densification", "remontee": "raideur de la densification (log10)",
            "E_el": "pente élastique (log10)", "sigma_coude": "contrainte au coude (log10)", "eps_coude": "déformation au coude",
            "larg_coude": "largeur du coude"}
    L = ["| Critère de forme (RMS) | v6 | v5 (E14) |", "|---|---|---|"]
    for k in CRITERES:
        a = f6.get(k, {}).get("rms") if f6 else None
        b = f5.get(k, {}).get("rms") if f5 else None
        fa = f"{a:.3f}" if a is not None and np.isfinite(a) else "—"
        fb = f"{b:.3f}" if b is not None and np.isfinite(b) else "—"
        L.append(f"| {noms.get(k, k)} | {fa} | {fb} |")
    return "\n".join(L)
