"""Paroi cellulaire chargée en travers : raideur et seuil d'écoulement, depuis ses trois constituants.

Raideur. Chaque constituant de la matrice (lignine L, hémicelluloses H) a un module vitreux (Cousins 1976, 1978) et
un module caoutchoutique EN PLACE (rapport r_m, dérivé du rapport caoutchouc/vitreux de la paroi mesuré en DMA,
Salmén 1984). Vu au temps d'observation t, il a relaxé selon SON temps de relaxation τ(T*), T* = T − Tg(M)
(relaxation de Debye, mobilite.py) :

    E_i(T*, t) = E_i,r + (E_i,g(T*) − E_i,r) / (1 + t/τ(T*)),
    E_i,g(T*) = E_i,g · exp(−s_g (min(T*, 0) − T*_ref))          (légère baisse dans l'état vitreux)

Deux temps : la réponse élastique (t_el ≈ 0.6 s) et l'effondrement (t_eff = 60 s).

Matrice : moyenne de Voigt pondérée par la masse (lignine et hémicelluloses en parallèle autour des microfibrilles,
HYP). Paroi : microfibrilles de cellulose (non ramollies) dans la matrice, module transverse de Halpin–Tsai (ξ = 2).

Seuil d'écoulement (charnières plastiques). Dans un polymère vitreux, la contrainte d'écoulement (théorie d'Eyring)
décroît à peu près linéairement avec T et s'annule vers Tg ; au-dessus il n'y a plus de seuil intermoléculaire,
seulement le réseau caoutchoutique (élastique). Lissé autour de Tg :

    σ_ys = σ_y,−100 · Σ x_i · w ln(1 + exp(−T*_i / w)) / 100

σ_y,−100 : seuil de la paroi à T* = −100 °C (CAL, mesurable par micro-compression).
"""
from __future__ import annotations

import math

from ._jit import jit
from .mobilite import tau_mobilite_s
from .parametres import (P_E_c, P_EL_g, P_EH_g, P_Tref_star, P_s_g, P_Em_r_ratio, P_xi, P_Vc, P_xL, P_xH,
                         P_sig_y100, P_w_C, P_beta_r, P_opt_hemi_liees, P_rH_ratio)


@jit
def logistique_descendante(x, w):
    """S = 1/(1 + exp(x/w)) sans dépassement numérique."""
    z = x / w
    if z > 40.0:
        return 0.0
    if z < -40.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(z))


@jit
def softplus(x, w):
    """w ln(1 + exp(x/w)) : rampe lissée (≈ x pour x ≫ w, ≈ 0 pour x ≪ −w)."""
    z = x / w
    if z > 40.0:
        return x
    return w * math.log1p(math.exp(z))


@jit
def halpin_tsai(Ef, Em, Vf, xi):
    eta = (Ef / Em - 1.0) / (Ef / Em + xi)
    return Em * (1.0 + xi * eta * Vf) / (1.0 - eta * Vf)


@jit
def module_constituant(Eg, Ts, T_C, t_obs, p, r=-1.0):
    Er = (p[P_Em_r_ratio] if r < 0.0 else r) * Eg
    tsg = Ts if Ts < 0.0 else 0.0
    Egt = Eg * math.exp(-p[P_s_g] * (tsg - p[P_Tref_star]))
    # transition large (option) : spectre de temps de relaxation (forme de Cole–Cole, β < 1) ; β = 1 : Debye
    u = t_obs / tau_mobilite_s(T_C, Ts, p)
    if p[P_beta_r] < 0.999:
        u = math.exp(p[P_beta_r] * math.log(u)) if u > 1e-300 else 0.0
    return Er + (Egt - Er) / (1.0 + u)


@jit
def module_paroi(TsL, TsH, T_C, t_obs, p):
    """Module transverse de la paroi (MPa) au temps d'observation t_obs (s)."""
    # option : hémicelluloses liées aux microfibrilles (xylanes, glucomannanes) : leur raideur ne relaxe pas
    # librement, seule la lignine se ramollit (Olsson & Salmén) ; elles restent au module vitreux à T*_H = T*_ref
    TsHe = p[P_Tref_star] if p[P_opt_hemi_liees] > 0.5 else TsH
    Em = (p[P_xL] * module_constituant(p[P_EL_g], TsL, T_C, t_obs, p)
          + p[P_xH] * module_constituant(p[P_EH_g], TsHe, T_C, t_obs, p, p[P_rH_ratio]))
    return halpin_tsai(p[P_E_c], Em, p[P_Vc], p[P_xi])


@jit
def module_paroi_caoutchouc(p):
    """Module de la paroi quand toute la matrice est caoutchoutique : rappel élastique du réseau (MPa)."""
    # rappel à long terme du réseau réticulé lignine–hémicelluloses : rapport commun (le rapport propre des
    # hémicelluloses ne joue que sur la réponse viscoélastique de la paroi aux temps de l'essai). Validation v6.3 :
    # le rapport propre appliqué aussi ici dégrade la courbe (0.077 → 0.084) et l'épaisseur (0.35 → 0.43 mm).
    Em = p[P_Em_r_ratio] * (p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g])
    return halpin_tsai(p[P_E_c], Em, p[P_Vc], p[P_xi])


@jit
def module_paroi_vitreux_ref(p):
    """Module de la paroi vitreuse de référence (T* = T*_ref) : complaisance de la mécanosorption (MPa)."""
    Em = p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g]
    return halpin_tsai(p[P_E_c], Em, p[P_Vc], p[P_xi])


@jit
def seuil_paroi(TsL, TsH, p):
    """Seuil d'écoulement intermoléculaire de la paroi (MPa) à la vitesse de référence."""
    w = p[P_w_C]
    return p[P_sig_y100] * (p[P_xL] * softplus(-TsL, w) + p[P_xH] * softplus(-TsH, w)) / 100.0
