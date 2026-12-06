"""E6 : fluage mécanosorptif dε_ms = μ (σ/E*) |dM| (séchage sous contrainte)."""
import copy

import numpy as np

from densif5.configuration import charger_tout, entree
from densif5.donnees.chargement import charger_essais
from densif5.resolution import integrateur


def _piece(C):
    E = [e for e in charger_essais(C, journal=lambda *a: None)
         if e.phase == "A" and e.courbe is not None and e.t_maintien_min >= 10 and e.H == "H2"]
    return E[0]


def _relax(C, mu):
    cfg = copy.deepcopy(C)
    entree(cfg["materiau"], "viscosite.mecanosorption")["valeur"] = mu
    r = integrateur.simuler_charge(_piece(C), cfg, avec_maintien=True)
    return r, np.interp(590.0, r.t_maintien_s, r.sigma_maintien_MPa / r.sigma_MPa[-1])


def test_mu_nul_aucun_effet():
    C = charger_tout()
    r0, _ = _relax(C, 0.0)
    cfg = copy.deepcopy(C)
    cfg["materiau"]["viscosite"].pop("mecanosorption")
    r1 = integrateur.simuler_charge(_piece(C), cfg, avec_maintien=True)
    assert np.allclose(r0.sigma_maintien_MPa, r1.sigma_maintien_MPa, rtol=1e-12)


def test_sechage_sous_contrainte_accelere_la_relaxation():
    C = charger_tout()
    _, r0 = _relax(C, 0.0)
    _, r1 = _relax(C, 2.0)
    assert r1 < r0 - 0.02          # la relaxation continue au lieu de s'arrêter quand le bois sèche


def test_chargement_presque_inchange():
    """Pendant la charge (≈ 35 s), le séchage sous contrainte reste faible : la courbe bouge de moins de 3 %."""
    C = charger_tout()
    r0, _ = _relax(C, 0.0)
    r1, _ = _relax(C, 2.0)
    g = np.linspace(0.01, 0.5, 30)
    s0, s1 = np.interp(g, r0.eps_bois, r0.sigma_MPa), np.interp(g, r1.eps_bois, r1.sigma_MPa)
    assert np.max(np.abs(s1 / s0 - 1)) < 0.03
