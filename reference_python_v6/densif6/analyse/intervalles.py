"""Épaisseur après sortie donnée comme une plage (v6.3).

Une pièce densifiée n'a pas une épaisseur unique : entre son ventre et ses côtés, l'écart mesuré va jusqu'à 0.5 mm.
Le modèle 1D prédit l'épaisseur moyenne ; on la donne donc comme une plage : épaisseur prévue ± 0.25 mm
(config/projet.json, « intervalles »). La commande `intervalles` dit quelle part des pièces jamais vues (validation
croisée) a son épaisseur mesurée dans cette plage.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def construire(validation: dict, essais: dict, projet: dict, source: str = "") -> dict:
    d = float(projet.get("intervalles", {}).get("epaisseur_demi_largeur_mm", 0.25))
    L = [o for p in validation["plis"][:3] for o in p["lignes"]]
    r = np.array([-o["ecart_mm"] for o in L if o.get("ecart_mm") is not None])       # mesure − prévision
    I = {"source": source, "n_pieces": len(L),
         "epaisseur_mm": {"demi_largeur": d, "ecart_median": float(np.median(r)),
                          "ecart_rms": float(np.sqrt(np.mean(r ** 2))), "n": len(r),
                          "_aide": "e_après ∈ [e_prévue − demi_largeur ; e_prévue + demi_largeur] (variation ventre/côtés)"}}
    I["couverture"] = couverture(I, validation)
    return I


def plage_epaisseur(I: dict, e_prevue: float, M0: float | None = None):
    d = I["epaisseur_mm"]["demi_largeur"]
    return e_prevue - d, e_prevue + d


def _couv_lot(I, L):
    d = I["epaisseur_mm"]["demi_largeur"]
    r = [abs(o["e_apres_mesure_mm"] - o["e_apres_prevu_mm"]) for o in L if o.get("ecart_mm") is not None]
    f = lambda x: float(np.mean(x)) if x else float("nan")
    return {"n": len(r), "dans_plage": f([x <= d for x in r]), "dans_2_plages": f([x <= 2 * d for x in r])}


def couverture(I, validation) -> dict:
    out = {"phase_A": _couv_lot(I, [o for p in validation["plis"][:3] for o in p["lignes"]])}
    if len(validation["plis"]) > 3:
        out["autres_planches"] = _couv_lot(I, validation["plis"][3]["lignes"])
    if validation.get("autres_vitesses"):
        out["autres_vitesses"] = _couv_lot(I, validation["autres_vitesses"])
    return out


def ecrire(I: dict, chemin: Path):
    chemin.write_text(json.dumps(I, indent=1, ensure_ascii=False), encoding="utf-8")


def lire(chemin: Path) -> dict | None:
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def rapport(I: dict) -> str:
    e = I["epaisseur_mm"]
    d = e["demi_largeur"]
    lig = ["# Épaisseur après sortie : plage prévue", "",
           f"Source : {I['source']} — {I['n_pieces']} pièces de la phase A prévues sans leur planche (3 plis).", "",
           f"Plage = épaisseur prévue ± {d:.2f} mm (variation mesurée entre le ventre et les côtés d'une même pièce).",
           f"Écart mesure − prévision : médiane {e['ecart_median']:+.2f} mm, RMS {e['ecart_rms']:.2f} mm.", "",
           f"| Pièces jamais vues | n | mesure dans ± {d:.2f} mm | mesure dans ± {2 * d:.2f} mm |", "|---|---|---|---|"]
    noms = {"phase_A": "phase A", "autres_planches": "autres planches", "autres_vitesses": "autres vitesses"}
    for k, v in I["couverture"].items():
        lig.append(f"| {noms[k]} | {v['n']} | {v['dans_plage']:.0%} | {v['dans_2_plages']:.0%} |")
    return "\n".join(lig) + "\n"
