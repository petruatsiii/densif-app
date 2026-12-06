"""Validation contre les mesures : arrive avec le modèle (E2 à E6).
En E0, on vérifie seulement que les indicateurs mesurés ont des valeurs physiques."""
import numpy as np
import pytest


@pytest.mark.lent
def test_indicateurs_physiques(exploration):
    for l in exploration["lignes"]:
        assert 20 < l["E_app_MPa"] < 600, l["conditions"]
        assert 0.3 < l["sigma_pl_MPa"] < 12, l["conditions"]
        assert l["sigma_max_MPa"] > l["sigma_pl_MPa"], l["conditions"]


@pytest.mark.lent
def test_tendances_attendues(exploration):
    """Monotonie physique entre groupes : plus humide (à même T initiale) => plateau plus bas ;
    plateaux plus chauds => plateau plus bas."""
    g = exploration["groupes"]
    for T in (130.0, 170.0):
        assert g[("H2", T)]["sigma_pl_MPa"] < g[("H1", T)]["sigma_pl_MPa"]
    for H in ("H0", "H1", "H2"):
        assert g[(H, 170.0)]["sigma_pl_MPa"] < g[(H, 130.0)]["sigma_pl_MPa"]


@pytest.mark.lent
def test_relaxation_monotone(exploration):
    rm = exploration["relaxation_maitresse"]
    assert np.all(np.diff(rm["F_F0_median"]) <= 1e-9)


@pytest.fixture(scope="module")
def niveau0(exploration, config):
    from densif5.analyse import niveau0 as n0
    return n0.niveau0(exploration, config, journal=lambda *a: None)


@pytest.mark.lent
def test_niveau0_debut_de_densification(niveau0):
    """Seule la géométrie (Gibson-Ashby) tient au niveau 0 : ε_D prévu (α = 1.4 de la littérature, aucune
    calibration) à moins de 35 % de la mesure. (E2 : 25 % ; depuis E4 le niveau 0 n'utilise plus l'α calibré,
    qui avait rendu ce test dépendant de la calibration.)"""
    for g in niveau0["variantes"]["reuss / flambement"]["groupes"].values():
        assert abs(g["eps_D_prevu"] / g["eps_D"] - 1) < 0.35


@pytest.mark.lent
def test_niveau0_module_paroi_implique_plausible(niveau0):
    """Le module de paroi impliqué par les mesures reste dans la plage d'une paroi (1 à 20 GPa)."""
    for v in niveau0["Es_implique"].values():
        assert 1000 < v < 20000
