"""Invariance aux dimensions : la taille de la pièce n'entre dans le modèle que par la physique.

Politique (JOURNAL_V5, E3b) : aucun paramètre de la configuration n'est propre à une taille de pièce.
  - Mécanique 1D : la loi σ(ε_bois) ne dépend pas de la section (contrainte nominale).
  - Séchage : τ_v = 1 / (π² D_v (1/W² + 1/L²)), D_v intrinsèque → τ_v ∝ dimension².
  - L'épaisseur entre par la conduction (Fourier), jamais par une constante.
"""
import copy
import dataclasses

import numpy as np
import pytest

from densif5.hydrique.sechage import temps_echappement_s


def test_temps_echappement_loi_d_echelle():
    """Doubler la largeur et la longueur multiplie τ_v par 4 ; une plaque infinie ne sèche pas par les bords."""
    D = 2e-6
    t1 = temps_echappement_s(31.0, 83.0, D)
    assert temps_echappement_s(62.0, 166.0, D) == pytest.approx(4.0 * t1, rel=1e-12)
    assert temps_echappement_s(31.0, 83.0, 2 * D) == pytest.approx(t1 / 2.0, rel=1e-12)
    assert temps_echappement_s(1e9, 1e9, D) > 1e10


def test_aucune_constante_dimensionnelle_dans_la_config(config):
    """Garde-fou : plus de temps caractéristique de séchage fixé à la main."""
    hyd = config["materiau"]["hydrique"]
    assert "tau_v_s" not in hyd and "temps_echappement_s" not in hyd
    assert "diffusivite_vapeur_m2_s" in hyd


def test_loi_sigma_eps_independante_de_la_section(config, essais):
    """Même pièce, section × 4 (L et W doublés), séchage coupé, presse infiniment raide : la courbe σ(ε_bois)
    est identique. (Avec une presse réelle, une section plus grande déforme plus la presse : le bois se
    déforme un peu plus tard, donc plus chaud — effet physique d'environ 2 %, pas un paramètre.)"""
    from densif5.resolution import integrateur
    cfg = copy.deepcopy(config)
    cfg["modele"]["hydrique"] = "constante"
    cfg["projet"]["machine"]["raideur_kN_mm"] = 1e9
    e = next(x for x in essais if x.code == "C1a.2")
    g = dataclasses.replace(e, L0_mm=2 * e.L0_mm, W0_mm=2 * e.W0_mm)
    r1, r2 = integrateur.simuler_charge(e, cfg), integrateur.simuler_charge(g, cfg)
    grille = np.linspace(0.02, 0.5, 25)
    s1 = np.interp(grille, r1.eps_bois, r1.sigma_MPa)
    s2 = np.interp(grille, r2.eps_bois, r2.sigma_MPa)
    assert np.max(np.abs(np.log(s2 / s1))) < 0.02


def test_sechage_effet_dimension_faible_en_regime_thermique(config, essais):
    """Avec séchage : une pièce 2× plus large et longue (τ_v × 4) garde une courbe proche,
    car le séchage est limité par la chaleur disponible, pas par l'échappement (contrôle E3b)."""
    from densif5.resolution import integrateur
    cfg = copy.deepcopy(config)
    cfg["modele"]["hydrique"] = "sechage_surface"
    e = next(x for x in essais if x.code == "D8a.2")
    g = dataclasses.replace(e, L0_mm=2 * e.L0_mm, W0_mm=2 * e.W0_mm)
    r1, r2 = integrateur.simuler_charge(e, cfg), integrateur.simuler_charge(g, cfg)
    grille = np.linspace(0.02, 0.5, 25)
    d = np.log(np.interp(grille, r2.eps_bois, r2.sigma_MPa) / np.interp(grille, r1.eps_bois, r1.sigma_MPa))
    assert np.max(np.abs(d)) < 0.15
