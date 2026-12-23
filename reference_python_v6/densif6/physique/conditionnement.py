"""Profil d'humidité initial dans l'épaisseur, depuis l'HISTOIRE de conditionnement de la pièce (pesées datées).

Avant l'essai, les pièces H1/H2 passent 1 à 2 jours en enceinte à 95 °C ; leur humidité moyenne y change de
plusieurs points. Sur 20 mm, l'eau liée ne s'équilibre pas en un jour : à l'essai, faces et cœur n'ont pas la même
humidité (une pièce qui sèche a un cœur plus humide). L'humidité pesée n'est que la MOYENNE.

Modèle 🔵 : diffusion de Fick de l'eau liée dans l'épaisseur (les deux grandes faces échangent ; symétrique).
Coefficient transverse de l'eau liée (Siau 1984, Transport Processes in Wood 🔎 ; Stamm 1964) :
    D = 7·10⁻⁶ exp(−(38 500 − 290 M%) / (R T))  m²/s     (≈ 1.3·10⁻¹⁰ m²/s à 95 °C et 18 %)
évalué à la température de conditionnement (T initiale de la pièce) et à l'humidité moyenne de chaque intervalle.
Pour chaque intervalle entre deux pesées, l'humidité de surface (ambiance vue par la pièce, non mesurée) est
calculée pour que la moyenne prévue retrouve la pesée suivante (inversion exacte, bornée à [0, 30] %). Départ :
profil uniforme à la première pesée ; le profil final est recalé sur M0 (masse avant l'essai). ⚪ Essai supposé juste
après la dernière pesée. AUCUNE constante calibrée. Reprend la démarche E7 du v5 (D constant), avec D(T, M) physique.
"""
from __future__ import annotations

import datetime as dt
import math

import numpy as np
from scipy.linalg import solve_banded

R_GAZ = 8.314


def diffusivite_eau_liee(T_C: float, M_pct: float, A=7e-6, Ea=38500.0, b=290.0) -> float:
    return A * math.exp(-(Ea - b * M_pct) / (R_GAZ * (T_C + 273.15)))


def _pas_fick(M, Ms, D, h, dt_s):
    n = len(M)
    a = D * dt_s / h ** 2
    A = np.zeros((3, n))
    A[1, :] = 1 + 2 * a
    A[0, 1:] = -a
    A[2, :-1] = -a
    A[1, 0] = 1 + a                       # centre : flux nul (symétrie)
    A[1, -1] = 1 + 3 * a                  # face : demi-maille jusqu'à la surface
    b = M.copy()
    b[-1] += 2 * a * Ms
    return solve_banded((1, 1), A, b)


def _evoluer(M, Ms, D, h, duree_s, n_pas=30):
    if duree_s <= 0:
        return M.copy()
    d = duree_s / n_pas
    for _ in range(n_pas):
        M = _pas_fick(M, Ms, D, h, d)
    return M


FACTEUR_D = 1.0        # transport transverse total / eau liée seule (réglé par config : eau.facteur_diffusion_transverse)


def profil_demi(historique, M0: float, e0_mm: float, T_cond_C: float, n: int = 20, M_max: float = 30.0, D_transv=None):
    """Profil (%) sur la demi-épaisseur, du centre (0) vers la face ; None si moins de deux pesées."""
    if historique is None or len(historique) < 2:
        return None
    h = 0.5 * e0_mm * 1e-3 / n
    t = [dt.datetime.fromisoformat(a) for a, _ in historique]
    Mm = [b for _, b in historique]
    M = np.full(n, Mm[0], float)
    for k in range(1, len(t)):
        d = (t[k] - t[k - 1]).total_seconds()
        Mmoy = 0.5 * (Mm[k - 1] + Mm[k])
        # v6.5 : D_T(T, M) calculé (paroi et lumen en série, eau.diffusivite_transverse), la même loi que pendant
        # l'essai ; sinon eau liée × facteur choisi par balayage (v6.3)
        D = D_transv(T_cond_C, Mmoy / 100.0) if D_transv else FACTEUR_D * diffusivite_eau_liee(T_cond_C, Mmoy)
        lo, hi = 0.0, M_max
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if np.mean(_evoluer(M, mid, D, h, d)) < Mm[k]:
                lo = mid
            else:
                hi = mid
        M = _evoluer(M, 0.5 * (lo + hi), D, h, d)
    return M + (M0 - np.mean(M))


_CACHE: dict = {}


def profil_couches(e, z_rel: np.ndarray, facteur_D: float = 1.0, D_transv=None, cle_D=None) -> np.ndarray | None:
    """Humidité (kg/kg) de chaque couche (z_rel ∈ [0, 1]) ; None si l'histoire n'est pas connue."""
    global FACTEUR_D
    FACTEUR_D = facteur_D
    cle = (e.code, round(e.M0_pct, 6), round(e.e0_mm, 4), cle_D if D_transv else facteur_D)
    if cle not in _CACHE:
        _CACHE[cle] = profil_demi(getattr(e, "historique_M", None), e.M0_pct, e.e0_mm, e.T_initiale_C,
                                  D_transv=D_transv)
    pd = _CACHE[cle]
    if pd is None:
        return None
    n = len(pd)
    r = np.abs(2 * np.asarray(z_rel) - 1.0)
    x = (np.arange(n) + 0.5) / n
    return np.clip(np.interp(r, x, pd), 0.0, 30.0) / 100.0
