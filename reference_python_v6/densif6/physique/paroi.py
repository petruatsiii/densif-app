"""Paroi cellulaire chargée en travers : raideur et seuil d'écoulement, depuis ses trois constituants.

Raideur. Chaque constituant de la matrice (lignine L, hémicelluloses H) a un module vitreux, pris DANS la paroi et en
travers des microfibrilles (Bergander & Salmén 2002, tab. I ; v6.6), et un module caoutchoutique (rapport r, calibré,
mesurable en DMA). Vu au temps d'observation t, il a relaxé selon SON temps de relaxation τ(T*), T* = T − Tg(M)
(relaxation de Debye, mobilite.py) :

    E_i(T*, t) = E_i,r + (E_i,g(T*) − E_i,r) / (1 + t/τ(T*)),
    E_i,g(T*) = E_i,g · exp(−s_g (min(T*, 0) − T*_ref))          (légère baisse dans l'état vitreux)

Deux temps : la réponse élastique (t_el ≈ 0.6 s) et l'effondrement (t_eff = 60 s).

Matrice : moyenne de Voigt pondérée par la masse (lignine et hémicelluloses en parallèle autour des microfibrilles,
HYP). Paroi : microfibrilles de cellulose (non ramollies) dans la matrice, module transverse de Halpin–Tsai (ξ = 2).

Seuil d'écoulement (charnières plastiques) : loi d'Eyring complète, avec le même volume d'activation V* que la vitesse
d'écrasement ; il s'annule à la Tg de la lignine sèche et ne porte que sur la part encore vitreuse de la paroi
(seuil_eyring, v6.5). La rampe linéaire de la v6.3 reste en option :

    σ_ys = σ_y,−100 · Σ x_i · w ln(1 + exp(−T*_i / w)) / 100
"""
from __future__ import annotations

import math

from ._jit import jit
from .mobilite import tau_mobilite_s
from .parametres import (P_E_c, P_EL_g, P_EH_g, P_Tref_star, P_s_g, P_Em_r_ratio, P_xi, P_Vc, P_xL, P_xH,
                         P_sig_y100, P_w_C, P_beta_r, P_opt_hemi_liees, P_rH_ratio, P_opt_visco_mem,
                         P_opt_caoutchouc_unique, P_sig_0, P_Vact_m3, P_opt_seuil_chaud)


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
def retention(u):
    """Part de la contrainte vitreuse encore présente après une flexion à vitesse constante pendant t = u τ
    (solide linéaire standard, module sécant exact) : (1 − e^(−u))/u."""
    if u < 1e-6:
        return 1.0 - 0.5 * u
    if u > 700.0:
        return 1.0 / u
    return (1.0 - math.exp(-u)) / u


@jit
def module_paroi_memoire(TsL, TsH, zL, zH, p):
    """Module transverse de la paroi (MPa) quand les parts vitreuses de la lignine et des hémicelluloses ont relaxé
    jusqu'aux fractions zL et zH (variables d'état de l'intégrateur, option viscoelasticite_memoire)."""
    tL = TsL if TsL < 0.0 else 0.0
    tH = TsH if TsH < 0.0 else 0.0
    rL = p[P_Em_r_ratio]
    rH = p[P_rH_ratio] if p[P_rH_ratio] >= 0.0 else rL
    EL = p[P_EL_g] * (rL + (math.exp(-p[P_s_g] * (tL - p[P_Tref_star])) - rL) * zL)
    EH = p[P_EH_g] * (rH + (math.exp(-p[P_s_g] * (tH - p[P_Tref_star])) - rH) * zH)
    return halpin_tsai(p[P_E_c], p[P_xL] * EL + p[P_xH] * EH, p[P_Vc], p[P_xi])


@jit
def module_constituant(Eg, Ts, T_C, t_obs, p, r=-1.0):
    Er = (p[P_Em_r_ratio] if r < 0.0 else r) * Eg
    tsg = Ts if Ts < 0.0 else 0.0
    Egt = Eg * math.exp(-p[P_s_g] * (tsg - p[P_Tref_star]))
    # transition large (option) : spectre de temps de relaxation (forme de Cole–Cole, β < 1) ; β = 1 : Debye
    u = t_obs / tau_mobilite_s(T_C, Ts, p)
    if p[P_opt_visco_mem] > 0.5:
        return Er + (Egt - Er) * retention(u)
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
    if p[P_opt_caoutchouc_unique] > 0.5:       # v6.5 : la limite relâchée de module_paroi, constituant par constituant
        Em = p[P_Em_r_ratio] * p[P_xL] * p[P_EL_g] + p[P_rH_ratio] * p[P_xH] * p[P_EH_g]
    return halpin_tsai(p[P_E_c], Em, p[P_Vc], p[P_xi])


@jit
def module_paroi_vitreux_ref(p):
    """Module de la paroi vitreuse de référence (T* = T*_ref) : complaisance de la mécanosorption (MPa)."""
    Em = p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g]
    return halpin_tsai(p[P_E_c], Em, p[P_Vc], p[P_xi])


K_B = 1.380649e-23
H_PLANCK = 6.62607015e-34
EPS_REF = 1.0 / 60.0       # vitesse de référence (1/s), comme cellules.py


@jit
def seuil_eyring(Ew, EN, Ev, T_C, p):
    """Seuil d'écoulement de la paroi (MPa) à la vitesse de référence, loi d'Eyring (1936) complète (v6.5) :

        σ_ys = g · [σ_0 − (k_B T/V*) ln((k_B T/h)/ε̇_ref)],   g = (E_paroi − E_réseau)/(E_vitreux − E_réseau)

    σ_0 : seuil sans agitation thermique (CAL) ; V* : LE MÊME volume d'activation que l'écoulement et la relaxation du
    maintien (cellules.py) ; k_B T/h : fréquence d'essai de la théorie du complexe activé, aucune constante. g : part
    encore vitreuse de la paroi (la part réseau, caoutchoutique, reste élastique : elle ne cède pas, elle rappelle)."""
    TK = T_C + 273.15 if p[P_opt_seuil_chaud] > 0.5 else 293.15     # ablation : seuil figé à sa valeur à 20 °C
    s = p[P_sig_0] - K_B * TK / p[P_Vact_m3] * 1e-6 * math.log(K_B * TK / H_PLANCK / EPS_REF)
    if s <= 0.0 or Ew <= EN:
        return 0.0
    return s * (Ew - EN) / (Ev - EN)


@jit
def seuil_paroi(TsL, TsH, p):
    """Seuil d'écoulement intermoléculaire de la paroi (MPa) à la vitesse de référence."""
    w = p[P_w_C]
    return p[P_sig_y100] * (p[P_xL] * softplus(-TsL, w) + p[P_xH] * softplus(-TsH, w)) / 100.0
