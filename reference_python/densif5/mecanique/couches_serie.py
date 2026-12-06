"""Couches en SÉRIE (même contrainte) et presse en série (E3).

Chaque couche i suit la loi d'une couche (loi_couche.py) avec SA température : élastique, plateau
linéaire de σc(1 − δ) à σc(1 + δ), densification de Gibson-Ashby. Loi strictement croissante, donc
inversible branche par branche :
    σ < σc(1 − δ)            : ε = σ / E
    σc(1 − δ) ≤ σ ≤ σc(1 + δ) : ε = εy + (ε1 − εy) (σ − σc(1 − δ)) / (2 δ σc)
    σ > σc(1 + δ)            : ε = εD (1 − (σc(1 + δ) / (D σ))^(1/m)).
Loi « additive » (E3b, retenue) : voir _deformations_additive (inverse exacte du second degré).
La course de la traverse u se partage entre le bois et la presse :
    u = Σ h0_i ε_i(σ) + σ A / k_machine
σ est trouvée par dichotomie (la course est strictement croissante en σ).
⚪ [HYP] E3 : chargement monotone, loi évaluée à la température ACTUELLE de chaque couche (pas encore
d'irréversibilité ni de viscosité : E4, E5).
Unités : MPa, mm, N.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class EtatsCouches:
    E: np.ndarray        # MPa
    sc: np.ndarray       # MPa
    eD: np.ndarray       # -
    m: float
    D: float = 2.3
    delta: float = 0.2
    rho_rel: float = 0.25          # densité relative moyenne (pour la dispersion de ε_D)
    alpha: float = 1.4
    dispersion: float = 0.0        # Δ : dispersion relative de la densité des cellules dans une couche
    loi: str = "gibson_ashby"      # "gibson_ashby" (plateau puis densification) ou "additive" (E3b)
    beta: float = 0.0              # E4e : effondrement progressif (Voce), seuil initial (1 − β) σc
    eps_t: float = 0.02            # E4e : déformation de saturation du seuil
    b_dens: np.ndarray | None = None   # E4f : amplitude du contact des parois (None : σc/D)
    pic: float = 0.0               # E4f : limite haute d'amorçage (1 + pic) σ_y, levée par une bande voisine
    l_bande_mm: float = 0.0        # E4f : épaisseur minimale d'une bande d'effondrement
    ep_voisin: np.ndarray | None = None   # E4f : ε_p moyenne du voisinage (pas précédent)
    fermeture_lumens: float = 0.0          # E4h : Δ_cl / (ε_D − ε_y), fermeture progressive des lumens
    p_pores: np.ndarray | None = None      # E4f : surpression de vapeur piégée (MPa), ce pas
    p_pores_prec: np.ndarray | None = None # E4f : idem, pas précédent
    d_ms: np.ndarray | None = None      # E6 : déformation mécanosorptive du pas (imposée, explicite)
    d_libre: np.ndarray | None = None   # E6 : retrait / gonflement hydrique du pas (déformation libre, non plastique)
    E_r: np.ndarray | None = None       # E14 : module des parois effondrées (module relaxé) ; None : E


N_SOUS_POPULATIONS = 7


def moyenne_non_locale(x: np.ndarray, h_mm: np.ndarray, l_mm: float) -> np.ndarray:
    """Moyenne de x sur une épaisseur ℓ autour de chaque couche (noyau gaussien de même variance qu'une
    fenêtre de largeur ℓ, tronqué et renormalisé aux faces). E4f."""
    if l_mm <= 0 or h_mm is None or len(x) < 2:
        return x
    h = np.asarray(h_mm, float)
    z = np.cumsum(h) - 0.5 * h
    s = l_mm / np.sqrt(12.0)
    W = np.exp(-0.5 * ((z[:, None] - z[None, :]) / s) ** 2) * h[None, :]
    return (W @ x) / W.sum(axis=1)


def _deformations_additive(sigma, et: EtatsCouches, eD):
    """Loi ADDITIVE (🟠 E3b) : σ = σc(1−δ) + a (ε − εy) + (σc/D)(ε − εy)/(εD − ε) au-delà de εy,
    a = 2δσc/(ε1 − εy). Le contact des parois commence dès l'effondrement et croît progressivement
    (pas de saut de pente en ε1) ; même asymptote que Gibson-Ashby (σc/D)·εD/(εD − ε), mêmes D et εD.
    Inverse exacte (second degré) : x = ε − εy, L = εD − εy, s = σ − σc(1−δ) :
        a x² − (aL + b + s) x + s L = 0, b = σc/D → x = 2 s L / ((aL+b+s) + √((aL+b+s)² − 4 a s L))."""
    if et.m != 1.0:
        raise ValueError("loi additive avec m ≠ 1 : seulement avec la viscosité (mecanique/viscosite.py)")
    lo = et.sc * (1 - et.delta)
    ey = lo / et.E
    e1 = eD * (1.0 - et.D ** (-1.0 / et.m))
    a = 2 * et.delta * et.sc / np.maximum(e1 - ey, 1e-9)
    b = et.sc / et.D if et.b_dens is None else et.b_dens
    L = eD - ey
    sp = np.maximum(sigma - lo, 0.0)
    B = a * L + b + sp
    x = 2 * sp * L / (B + np.sqrt(np.maximum(B * B - 4 * a * sp * L, 0.0)))
    return np.where(sigma < lo, sigma / et.E, ey + x)


def _deformations_une_population(sigma, et: EtatsCouches, eD):
    if et.loi == "additive":
        return _deformations_additive(sigma, et, eD)
    lo, hi = et.sc * (1 - et.delta), et.sc * (1 + et.delta)
    ey = lo / et.E
    e1 = eD * (1.0 - et.D ** (-1.0 / et.m))
    el = sigma / et.E
    pl = ey + (e1 - ey) * (sigma - lo) / np.maximum(hi - lo, 1e-12)
    de = eD * (1.0 - (hi / (et.D * sigma)) ** (1.0 / et.m))
    return np.where(sigma < lo, el, np.where(sigma <= hi, pl, de))


def deformations(sigma: float, et: EtatsCouches) -> np.ndarray:
    """ε_i(σ) pour toutes les couches. Avec une dispersion Δ > 0, chaque couche est une suite (en série) de
    sous-populations de cellules de densité relative ρr (1 + ξ Δ), ξ réparti uniformément dans [−1, 1].
    🔵 Gibson-Ashby : module et seuil d'effondrement varient comme ρr³, ε_D = 1 − α ρr. Les cellules moins
    denses s'effondrent plus tôt et se densifient plus tard : l'entrée en densification devient progressive.
    ε de la couche = moyenne des sous-populations (même contrainte, épaisseurs égales)."""
    if sigma <= 0:
        return np.zeros_like(et.E)
    if et.dispersion <= 0:
        return _deformations_une_population(sigma, et, et.eD)
    if et.loi != "gibson_ashby":
        raise ValueError("dispersion de densité : seulement avec la loi gibson_ashby")
    f = (1.0 + np.linspace(-1.0, 1.0, N_SOUS_POPULATIONS) * et.dispersion)[:, None]     # (K, 1)
    E, sc = et.E[None, :] * f ** 3, et.sc[None, :] * f ** 3                              # (K, N)
    eD = 1.0 - et.alpha * et.rho_rel * f
    lo, hi = sc * (1 - et.delta), sc * (1 + et.delta)
    ey = lo / E
    e1 = eD * (1.0 - et.D ** (-1.0 / et.m))
    pl = ey + (e1 - ey) * (sigma - lo) / np.maximum(hi - lo, 1e-12)
    de = eD * (1.0 - (hi / (et.D * sigma)) ** (1.0 / et.m))
    eps = np.where(sigma < lo, sigma / E, np.where(sigma <= hi, pl, de))
    return eps.mean(axis=0)


def contrainte_pour_course(u_mm: float, h0_mm: np.ndarray, et: EtatsCouches, aire_mm2: float,
                           k_N_mm: float | None, s_max: float = 1e3) -> tuple[float, np.ndarray]:
    """σ (MPa) et ε_i tels que Σ h0_i ε_i + σ A / k = u (dichotomie, 60 itérations)."""
    if u_mm <= 0:
        return 0.0, np.zeros_like(h0_mm)
    souple = aire_mm2 / k_N_mm if k_N_mm else 0.0

    def course(s):
        return float(np.dot(h0_mm, deformations(s, et))) + s * souple

    lo, hi = 0.0, 1.0
    while course(hi) < u_mm and hi < s_max:
        hi *= 2.0
    for _ in range(60):
        mi = 0.5 * (lo + hi)
        if course(mi) < u_mm:
            lo = mi
        else:
            hi = mi
    s = 0.5 * (lo + hi)
    return s, deformations(s, et)
