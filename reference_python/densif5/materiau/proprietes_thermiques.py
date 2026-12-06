"""Propriétés thermiques du bois (🔵 Wood Handbook 2010, FPL-GTR-190, ch. 4).

Conductivité (éq. 4-15) : k = G (B + C M) + A   [W/(m K)], G = densité (masse
anhydre / volume à M), valable pour G > 0.3 et M < 25 %.
Chaleur massique (éq. 4-16a, 4-17, 4-18) :
    c0 = a + b T(K)                         bois anhydre [kJ/(kg K)]
    c  = (c0 + 0.01 M c_eau)/(1 + 0.01 M) + Ac,  Ac = M (b1 + b2 T(K) + b3 M)
Unités renvoyées : SI (W/(m K), J/(kg K), kg/m3, m2/s).
"""
from __future__ import annotations

import numpy as np

from ..configuration import valeur


def densite_G(rho0_anhydre: float, M_pct: float, retrait_vol_pct_par_pct: float = 0.0) -> float:
    """Densité au sens du Wood Handbook : masse anhydre / volume à M, rapportée à l'eau.
    Le gonflement est négligé (⚪ [HYP], effet < 5 % sur G entre 0 et 20 %)."""
    return rho0_anhydre / 1000.0


def conductivite(rho0: float, M_pct, mat: dict):
    G = densite_G(rho0, M_pct)
    M = np.clip(np.asarray(M_pct, dtype=float), 0.0, 25.0)
    A, B, C = (valeur(mat, f"thermique.conductivite_{x}") for x in "ABC")
    return G * (B + C * M) + A


def chaleur_massique(T_C, M_pct, mat: dict):
    """J/(kg_humide K)."""
    TK = np.asarray(T_C, dtype=float) + 273.15
    M = np.clip(np.asarray(M_pct, dtype=float), 0.0, 30.0)
    c0 = valeur(mat, "thermique.c0_a") + valeur(mat, "thermique.c0_b") * TK
    Ac = M * (valeur(mat, "thermique.Ac_b1") + valeur(mat, "thermique.Ac_b2") * TK
              + valeur(mat, "thermique.Ac_b3") * M)
    c = (c0 + 0.01 * M * valeur(mat, "thermique.c_eau")) / (1.0 + 0.01 * M) + Ac
    return 1000.0 * c


def diffusivite(rho0: float, M_pct: float, T_C: float, mat: dict) -> float:
    """a = k / (ρ_humide c)  [m2/s]."""
    rho_h = rho0 * (1.0 + M_pct / 100.0)
    return float(conductivite(rho0, M_pct, mat) / (rho_h * chaleur_massique(T_C, M_pct, mat)))
