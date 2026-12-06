"""Densification : les parois effondrées entrent en contact.

🔵 [LIT] Gibson & Ashby 1997 (mousses élastomères) : au-delà du plateau,
    σ = σ_p (1/D) (ε_D / (ε_D − ε))^m,   ε_D = 1 − α ρr,  α = 1.4,  D ≈ 2.3,  m ≈ 1.
Le facteur G(ε) = (1/D)(ε_D/(ε_D − ε))^m vaut 1 en ε1 = ε_D (1 − D^(−1/m)) ≈ 0.57 ε_D : la
densification ne commence qu'à la fin du plateau (E3 ; en E2 le facteur était appliqué dès ε = 0,
ce qui durcissait le plateau beaucoup trop tôt).
"""
from __future__ import annotations

import numpy as np

from ..configuration import valeur

EPS_MARGE = 1e-4


def eps_D(rho_rel, mat: dict):
    return 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rho_rel


def eps_1(rho_rel, mat: dict):
    """Début de la densification (fin du plateau)."""
    m = valeur(mat, "solide_cellulaire.exposant_densification")
    D = valeur(mat, "solide_cellulaire.D_densification")
    return eps_D(rho_rel, mat) * (1.0 - D ** (-1.0 / m))


def facteur(eps, rho_rel, mat: dict):
    """G(ε) = max(1, (1/D)(ε_D/(ε_D − ε))^m) ; borné juste avant ε_D."""
    eD = eps_D(rho_rel, mat)
    m = valeur(mat, "solide_cellulaire.exposant_densification")
    D = valeur(mat, "solide_cellulaire.D_densification")
    e = np.minimum(np.maximum(np.asarray(eps, float), 0.0), eD - EPS_MARGE)
    return np.maximum(1.0, (eD / (eD - e)) ** m / D)


def eps_efficacite_max(rho_rel, mat: dict) -> float:
    """ε où W/σ est maximal pour la loi complète d'une couche (module très grand, plateau avec dispersion)."""
    from . import loi_couche
    et = loi_couche.EtatCouche(Es_MPa=1.0, E_MPa=1e4, sigma_c_MPa=1.0, eps_D=float(eps_D(rho_rel, mat)), rho_rel=rho_rel)
    e = np.linspace(1e-4, et.eps_D - 1e-4, 20001)
    s = loi_couche.contrainte(e, et, mat)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (s[1:] + s[:-1]) * np.diff(e))])
    return float(e[np.argmax(W / s)])
