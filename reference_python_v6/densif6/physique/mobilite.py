"""Mobilité de la matrice et fixation de la mémoire.

Mobilité : temps de relaxation segmentaire τ(T*) d'un constituant, τ(Tg) = τ_g = 100 s (définition de Tg),
  au-dessus de Tg : WLF, log10(τ/τ_g) = −C1 T*/(C2 + T*) (Williams, Landel & Ferry 1955, constantes universelles) ;
  sous Tg : Arrhenius, τ = τ_g exp(Ea/R (1/T − 1/Tg)), raccordé à Tg.

Fixation de la mémoire : scission et reformation des liaisons du réseau de la matrice (hydrolyse des
hémicelluloses, liaisons lignine–polysaccharides) : la forme comprimée devient la forme naturelle. Accélérée par
l'eau et par la température (Inoue et al. 1993 ; Navi & Heger 2004 ; Navi & Sandberg 2012) :

    1/τ_fix = a_w / τ_vap(T) + 1 / (r_sec τ_vap(T)),   τ_vap(T) = τ_vap(180 °C) exp(Ea/R (1/T − 1/453 K))

a_w : activité de l'eau de la couche (isotherme) ; r_sec : rapport des durées à sec et sous vapeur (≈ 120).
"""
from __future__ import annotations

import math

from ._jit import jit
from .parametres import P_tau_fix180, P_rapport_sec, P_Ea_fix, P_tau_g, P_C1, P_C2, P_Ea_bas

R_GAZ = 8.314


@jit
def tau_mobilite_s(T_C, Ts, p):
    if Ts >= 0.0:
        lg = -p[P_C1] * Ts / (p[P_C2] + Ts)
        return p[P_tau_g] * 10.0 ** lg
    TK = T_C + 273.15
    Tg = TK - Ts
    x = p[P_Ea_bas] / R_GAZ * (1.0 / TK - 1.0 / Tg)
    if x > 300.0:
        x = 300.0
    return p[P_tau_g] * math.exp(x)


@jit
def tau_fixation_s(T_C, a_w, p):
    TK = T_C + 273.15
    tv = p[P_tau_fix180] * math.exp(p[P_Ea_fix] / R_GAZ * (1.0 / TK - 1.0 / 453.15))
    if a_w < 0.0:
        a_w = 0.0
    if a_w > 1.0:
        a_w = 1.0
    return 1.0 / (a_w / tv + 1.0 / (p[P_rapport_sec] * tv))
