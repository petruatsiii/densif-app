"""Découpage de la validation croisée, IDENTIQUE à celui du v5 (calibration/decoupage.plis_replicats).

Pour chaque réplicat r de la phase A (vitesse 20 mm/min) : calibration sur les deux autres réplicats (autres
planches), prévision du réplicat r. Puis calibration sur toute la phase A, prévision des pièces des autres phases
(planches et conditionnements différents) à 20 mm/min. Les pièces à 2 et 200 mm/min (phase B) servent à juger
l'effet de vitesse, jamais à calibrer.
"""
from __future__ import annotations


def plis_replicats(essais, vitesse: float = 20.0):
    L = [e for e in essais if e.utilisable and e.v_mm_min == vitesse]
    A = [e for e in L if e.phase == "A"]
    reps = sorted({e.replicat for e in A if e.replicat is not None})
    plis = [(f"réplicat {r:g}", [e for e in A if e.replicat != r], [e for e in A if e.replicat == r]) for r in reps]
    autres = [e for e in L if e.phase != "A"]
    if autres:
        plis.append(("autres phases", A, autres))
    return plis


def autres_vitesses(essais, vitesse: float = 20.0):
    return [e for e in essais if e.utilisable and e.v_mm_min != vitesse]
