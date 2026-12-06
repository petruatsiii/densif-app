"""Transitions vitreuses des constituants amorphes de la paroi et température réduite T*.

🔵 [LIT] Deux transitions séparées existent dans la paroi, lignine et hémicelluloses,
la matrice étant non miscible ; Tg(humidité) de chacune suit l'équation de Kwei
(Kelley, Rials & Glasser 1987, J. Mater. Sci. 22:617-624).

Équation de Kwei (1984), constituant 1 = polymère, 2 = eau, w = fractions massiques :
    Tg = (w1 Tg1 + k w2 Tg2) / (w1 + k w2) + q w1 w2        (températures en K)
k, q : Kelley et al. 1987 (lus dans Morsing 2000, Tab. 3.3).

⚪ [HYP] / 🟠 [PROP] Teneur en eau vue par le constituant :
    'bois'    : w2 = M / (100 + M), humidité du bois (hypothèse simple) ;
    'partage' : M_constituant = facteur x M (les hémicelluloses absorbent plus
                d'eau que le bois, la lignine moins) — proposition à sourcer.

Le modèle de la v4 (Gordon-Taylor, lignine seule) reste disponible pour comparaison.

Unités : M en %, Tg et T en °C. T* = T - Tg (écart en °C = K).
"""
from __future__ import annotations

import numpy as np

from ..configuration import valeur

K0 = 273.15
CONSTITUANTS = ("lignine", "hemicelluloses")
CLES_TG = {"lignine": "tg_lignine", "hemicelluloses": "tg_hemicelluloses"}


def kwei(w_eau, Tg_sec_C: float, Tg_eau_C: float, k: float, q: float):
    """Tg (°C) d'un polymère plastifié par l'eau, fraction massique d'eau w_eau."""
    w2 = np.clip(np.asarray(w_eau, dtype=float), 0.0, 0.6)
    w1 = 1.0 - w2
    T1, T2 = Tg_sec_C + K0, Tg_eau_C + K0
    return (w1 * T1 + k * w2 * T2) / (w1 + k * w2) + q * w1 * w2 - K0


def gordon_taylor(w_eau, Tg_sec_C: float, Tg_eau_C: float, k: float):
    """Tg (°C), loi de Gordon-Taylor (= Kwei avec q = 0)."""
    return kwei(w_eau, Tg_sec_C, Tg_eau_C, k, 0.0)


def fraction_eau(M_pct):
    M = np.asarray(M_pct, dtype=float)
    return M / (100.0 + M)


def Tg(M_pct, constituant: str, mat: dict, modele: dict):
    """Tg (°C) du constituant ('lignine' ou 'hemicelluloses') à l'humidité du bois M (%)."""
    if constituant not in CONSTITUANTS:
        raise ValueError(f"constituant inconnu : {constituant} (attendu : {CONSTITUANTS})")
    M = np.asarray(M_pct, dtype=float)
    if modele.get("eau_constituants", "bois") == "partage":
        M = M * valeur(mat, f"partage_eau.{constituant}")
    w = fraction_eau(M)
    Tg_eau = valeur(mat, "eau.Tg_C")
    loi = modele["tg"][constituant]
    if loi == "kwei":
        cle = "tg_lignine" if constituant == "lignine" else "tg_hemicelluloses"
        return kwei(w, valeur(mat, f"{cle}.Tg_sec_C"), Tg_eau, valeur(mat, f"{cle}.k"), valeur(mat, f"{cle}.q"))
    if loi == "gordon_taylor_v4":
        return gordon_taylor(w, valeur(mat, "tg_gordon_taylor_v4.Tg_sec_C"), Tg_eau,
                             valeur(mat, "tg_gordon_taylor_v4.k"))
    raise ValueError(f"loi de Tg inconnue : {loi}")


def T_reduite(T_C, M_pct, constituant: str, mat: dict, modele: dict):
    """T* = T - Tg(M) (°C). T* > 0 : constituant caoutchoutique (ramolli)."""
    return np.asarray(T_C, dtype=float) - Tg(M_pct, constituant, mat, modele)
