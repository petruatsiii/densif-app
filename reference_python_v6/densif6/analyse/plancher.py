"""Planchers : l'écart naturel entre deux planches dans les mêmes conditions, sans aucun modèle.

Une pièce est « prévue » par la moyenne des pièces des AUTRES planches (autres réplicats) de sa condition
(humidité × température des plateaux × durée de maintien, 20 mm/min, phase A). Aucun modèle piloté par les seules
conditions initiales ne peut, en moyenne, faire mieux. Mêmes grandeurs et mêmes grilles que l'évaluation.
Épaisseur après sortie : RMS des écarts-types à l'intérieur d'une condition (définition du v5).
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from ..mesure import indicateurs as ind
from . import evaluation as ev


def _cle(e):
    return (e.H, e.T_plateaux_C, e.t_maintien_min)


def planchers(essais, projet: dict) -> dict:
    cal = projet["calibration"]
    A = [e for e in essais if e.utilisable and e.phase == "A" and e.v_mm_min == cal["vitesse_mm_min"]]
    G = defaultdict(list)
    for e in A:
        G[_cle(e)].append(e)
    lo, hi = cal["eps"]
    courbe, maint, ins, dif, eap = [], [], [], [], []
    for e in A:
        autres = [o for o in G[_cle(e)] if o.replicat != e.replicat]
        if not autres:
            continue
        em, sm = ind.courbe_charge(e, projet["mesure"])
        fins = [ind.courbe_charge(o, projet["mesure"]) for o in autres]
        g = ev.grille(lo, min(hi, em[-1], min(f[0][-1] for f in fins)), cal["n_points_courbe"])
        prev = np.mean([np.log10(np.interp(g, *f)) for f in fins], axis=0)
        d = prev - np.log10(np.interp(g, em, sm))
        courbe.append(float(np.sqrt(np.mean(d ** 2))))
        if ev.a_maintien(e) and all(ev.a_maintien(o) for o in autres):
            gt = ev.grille_maintien(e, cal["t_max_maintien_s"])
            gt = gt[gt <= min(o.courbe.duree_maintien_s - 1 for o in autres)]
            p = np.mean([ev.relaxation_mesuree(o, gt) for o in autres], axis=0)
            maint.append(float(np.sqrt(np.mean((p - ev.relaxation_mesuree(e, gt)) ** 2))))
        m = ev.mesures_ouverture(e)
        mo = [ev.mesures_ouverture(o) for o in autres]
        mo = [x for x in mo if x]
        if m and mo:
            ins.append(np.mean([x["instantane_mm"] for x in mo]) - m["instantane_mm"])
            dif.append(np.mean([x["differe_mm"] for x in mo]) - m["differe_mm"])
        if e.e_apres_mm and any(o.e_apres_mm for o in autres):
            eap.append(np.mean([o.e_apres_mm for o in autres if o.e_apres_mm]) - e.e_apres_mm)
    rms = lambda x: float(np.sqrt(np.mean(np.square(x)))) if len(x) else float("nan")
    v = [np.var([o.e_apres_mm for o in g if o.e_apres_mm], ddof=1) for g in G.values()
         if sum(1 for o in g if o.e_apres_mm) > 1]
    return {"courbe_rms_log": rms(courbe), "maintien_rms": float(np.mean(maint)) if maint else float("nan"),
            "e_apres_rms_mm": rms(eap), "e_apres_dispersion_mm": float(np.sqrt(np.mean(v))) if v else float("nan"),
            "instantane_rms_mm": rms(ins), "differe_rms_mm": rms(dif)}
