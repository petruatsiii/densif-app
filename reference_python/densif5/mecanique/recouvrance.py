"""E11 : recouvrance d'épaisseur à l'ouverture, COUCHE PAR COUCHE.

Constat (E10, 54 pièces, validation croisée) : l'erreur sur l'épaisseur après sortie est corrélée à −0.83 avec
l'humidité des couches écrasées au moment de l'ouverture (moyenne pondérée par leur écrasement h0·ε), et à −0.68
à −0.84 à l'intérieur de chaque durée de maintien : les pièces encore humides rendent plus que prévu, les pièces
séchées pendant le maintien rendent moins. La température des couches, l'écart à Tg, la surpression de vapeur et
la souplesse de la paroi expliquent beaucoup moins (testés, scratch/e11).

Loi 🟠 (hors références ; base 🔵 : la déformation du bois densifié est « fixée » par le séchage sous charge, les
liaisons hydrogène de la matrice se reforment et bloquent le retour du squelette ; l'eau les rompt et libère la
recouvrance — Navi & Heger 2004, MRS Bulletin 29(5) ; Navi & Sandberg 2012, Thermo-Hydro-Mechanical Processing of
Wood, EPFL Press, chap. 9 et 11) :
    R_i = λ r h0_i ε_i (M_i + M_c) / (M_ref + M_c)        (recouvrance de la couche i, mm)
    R   = Σ_i R_i ;  part instantanée φ R_i g_contact, part différée (1 − φ) R_i f(t)
λ garde le sens de E10 (recouvrance d'une pièce dont les couches écrasées sont à M_ref = 10 %). M_c (≈ 5 %,
calibré sur les épaisseurs après sortie, stable entre plis) : part de la recouvrance qui ne dépend pas de l'eau
(une couche anhydre rend encore M_c / (M_ref + M_c) ≈ 1/3 de la recouvrance de référence).
"""
from __future__ import annotations

import numpy as np


def kww(t, tau: float, beta: float):
    return 1.0 - np.exp(-(np.maximum(np.asarray(t, float), 0.0) / tau) ** beta)


def poids_humidite(M_couches, reglage: dict) -> np.ndarray:
    """(M_i + M_c) / (M_ref + M_c) par couche ; 1 partout si la brique est désactivée (forme « aucune », E10)."""
    M = np.asarray(M_couches, float)
    f = reglage.get("forme", "aucune")
    if f == "aucune":
        return np.ones_like(M)
    Mc = reglage.get("M_c_pct", 0.0) if f == "M_plus_Mc" else 0.0
    return (M + Mc) / (reglage.get("M_ref_pct", 10.0) + Mc)


def facteur(h0_eps_mm, M_couches, reglage: dict) -> float:
    """Moyenne de poids_humidite pondérée par l'écrasement de chaque couche (1 pour E10)."""
    w = np.maximum(np.asarray(h0_eps_mm, float), 0.0)
    if w.sum() <= 0:
        return 1.0
    return float(np.sum(w * poids_humidite(M_couches, reglage)) / w.sum())


def couches(h0_mm, eps, M_couches, r: float, g_contact: float, lam: float, k: dict, reglage: dict,
            t_suivi_s: float, t_mesure_s: float) -> dict:
    """Recouvrance de chaque couche (mm) : instantanée, en fin de suivi, à la mesure ; ε et ρ relatifs après."""
    h0 = np.asarray(h0_mm, float)
    eps = np.asarray(eps, float)
    R = lam * r * h0 * eps * poids_humidite(M_couches, reglage)
    Ri = k["phi"] * g_contact * R
    Rd = (1.0 - k["phi"]) * R * max(r, 1e-12) ** (k.get("q", 1.0) - 1.0)       # E13 : part différée ∝ r^q
    R_suivi = Ri + Rd * kww(t_suivi_s, k["tau"], k["beta"])
    R_mes = Ri + Rd * kww(t_mesure_s, k["tau"], k["beta"])
    eps_apres = np.clip(eps - R_mes / np.maximum(h0, 1e-12), 0.0, None)
    return {"R_instantane_mm": Ri, "R_fin_suivi_mm": R_suivi, "R_mesure_mm": R_mes, "eps_apres": eps_apres}
