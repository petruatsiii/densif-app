"""Contrainte d'effondrement des cellules (début du plateau).

Deux mécanismes (🔵 Gibson & Ashby 1997, hexagones réguliers) :
  flambement élastique des parois : σ_el = C_el Es ρr^3,  C_el = 0.143 (= 0.22 (√3/2)^3)
      → mécanisme attendu pour les bois peu denses (🔵 Wolcott, Kamke & Dillard) ;
  rotules plastiques :              σ_pl = C_pl σys ρr^2, C_pl = 0.50 (= (2/3)(√3/2)^2),
      avec σys = ε_ys Es (🟠 déformation d'écoulement de la paroi, ~3 %).
  proportionnel (E2b) :             σ_c = κ E*, κ 🟢 calibré sur les courbes de presse
      (mesuré en E2 : σ_pl/E_app ≈ 0.02, indépendant de l'état ; flambement : 0.095).
Choix dans config/modele.json → "effondrement" : proportionnel, flambement, plastique ou minimum.

Rapport indépendant de Es (test du mécanisme sur les mesures, sans aucun paramètre ajusté) :
  flambement : σ_c / E* = C_el / C_E ≈ 0.095 ;  plastique : σ_c / E* = C_pl ε_ys / (C_E ρr).
"""
from __future__ import annotations

import numpy as np

from ..configuration import valeur


def contrainte(Es_MPa, rho_rel, mat: dict, mecanisme: str = "flambement", kappa: float | None = None):
    sc = "solide_cellulaire"
    if mecanisme == "proportionnel":
        from . import elastique
        k = valeur(mat, f"{sc}.kappa") if kappa is None else kappa
        return k * elastique.module(Es_MPa, rho_rel, mat)
    s_el = valeur(mat, f"{sc}.C_flambement") * Es_MPa * rho_rel ** 3
    s_pl = valeur(mat, f"{sc}.C_plastique") * valeur(mat, f"{sc}.deformation_ecoulement_paroi") * Es_MPa * rho_rel ** 2
    if mecanisme == "flambement":
        return s_el
    if mecanisme == "plastique":
        return s_pl
    if mecanisme == "minimum":
        return np.minimum(s_el, s_pl)
    raise ValueError(f"mécanisme d'effondrement inconnu : {mecanisme}")


def rapport_contrainte_module(rho_rel, mat: dict, mecanisme: str = "flambement"):
    """σ_c / E* prévu, indépendant de Es."""
    from . import elastique
    return contrainte(1.0, rho_rel, mat, mecanisme) / elastique.module(1.0, rho_rel, mat)
