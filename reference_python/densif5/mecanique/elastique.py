"""Régime élastique : flexion des parois.

🔵 [LIT] / 🟣 [DER] Gibson & Ashby 1997 (nid d'abeille hexagonal régulier, dans son plan) :
E* = 2.31 Es (t/l)^3 et ρr = (2/√3) t/l, d'où E* = C_E Es ρr^3 avec C_E = 1.50.
"""
from __future__ import annotations

from ..configuration import valeur


def module(Es_MPa, rho_rel, mat: dict):
    """E* = C_E Es ρr³ (Gibson–Ashby). E4b : entre pièces de densités différentes, l'écart suit un exposant
    n_ρ (solide_cellulaire.exposant_densite, ρr normalisée à ρr_ref) : E* = C_E Es ρr_ref³ (ρr/ρr_ref)^n_ρ.
    n_ρ = 3 redonne exactement Gibson–Ashby. 🟠 La densité d'un feuillu varie surtout par la proportion de
    vaisseaux, de fibres et de bois de tension, pas par un épaississement homothétique des parois."""
    sc = mat["solide_cellulaire"]
    if "exposant_densite" in sc and sc["exposant_densite"]["valeur"] != 3.0:
        ref = sc["rho_rel_reference"]["valeur"]
        return valeur(mat, "solide_cellulaire.C_module") * Es_MPa * ref ** 3 * (rho_rel / ref) ** sc["exposant_densite"]["valeur"]
    return valeur(mat, "solide_cellulaire.C_module") * Es_MPa * rho_rel ** 3
