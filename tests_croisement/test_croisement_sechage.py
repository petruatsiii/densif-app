"""Séchage : isotherme, équilibre à p_atm, porosité, activité de l'eau, conductivité de la vapeur, pression des
pores, séchage limité par la chaleur (pas isolés et suite thermique + séchage) — C++ contre Python, 1e-9 relatif."""
import numpy as np
import pytest

import densif_core as dc
from densif5.configuration import valeur
from densif5.hydrique import sechage as se
from densif5.thermique import conditions_limites as cl, conduction_1d as cd

from outils_croisement import cl_cpp, config_de_reference, plaque_cpp, proche

T = np.linspace(20.0, 200.0, 91)
M = np.array([0.0, 1.0, 3.0, 6.0, 9.0, 12.0, 15.0, 20.0, 25.0, 30.0, 35.0])
TT, MM = np.meshgrid(T, M)


@pytest.fixture(scope="module")
def config():
    return config_de_reference()


def test_fonctions_scalaires():
    proche(dc.p_sat_kPa(T), se.p_sat_kPa(T))
    proche(dc.p_sat_kPa([98.9, 99.0, 99.1]), se.p_sat_kPa([98.9, 99.0, 99.1]))
    h = np.linspace(0.0, 0.999, 37)[:, None]
    proche(dc.M_isotherme(h, T), se.M_isotherme(h, T))
    proche(dc.M_equilibre_vapeur_atm(T), se.M_equilibre_vapeur_atm(T))
    proche(dc.chaleur_latente_J_kg(T), se.chaleur_latente_J_kg(T))
    proche(dc.rho_vapeur_sat(T), se.rho_vapeur_sat(T))
    for W, L, D in ((50.0, 50.0, 1e-5), (40.0, 120.0, 3e-6), (100.0, 300.0, 2e-5)):
        assert dc.temps_echappement_s(W, L, D) == pytest.approx(se.temps_echappement_s(W, L, D), rel=1e-12)


def test_porosite_et_activite():
    eps = np.linspace(-0.1, 0.9, 41)
    for eD in (0.3, 0.6, 0.75):
        for ex in (1.0, 2.0, 3.0):
            proche(dc.facteur_porosite(eps, eD, ex), se.facteur_porosite(eps, eD, ex))
    proche(dc.activite_eau(MM, TT), se.activite_eau(MM, TT))
    for it in (5, 30, 60):
        proche(dc.activite_eau(MM, TT, it), se.activite_eau(MM, TT, it))


def test_conductivite_vapeur_et_pression_pores():
    ouvert = np.linspace(0.0, 1.0, len(T))
    for D in (0.0, 1e-6, 5e-6):
        proche(dc.conductivite_vapeur(TT, MM, ouvert, D), se.conductivite_vapeur(TT, MM, ouvert, D))
    for eps in (0.0, 0.3, 0.55, 0.7):
        for biot in (0.0, 0.5, 1.0):
            proche(dc.pression_pores_MPa(TT, MM, eps, 0.6, biot), se.pression_pores_MPa(TT, MM, eps, 0.6, biot))


@pytest.mark.parametrize("forme_tau", ["scalaire", "tableau", "zero", "mixte"])
def test_secher_pas_isole(config, forme_tau):
    mat = config["materiau"]
    p_cpp = dc.parametres(mat, config["modele"])
    rng = np.random.default_rng(len(forme_tau))
    for n in (1, 5, 41):
        for dt in (0.02, 1.0, 50.0):
            p = cd.Plaque.uniforme(20.0, rng.uniform(300, 450), 10.0, 20.0, n)
            p.h0_mm = rng.uniform(0.3, 0.7, n)
            p.h_mm = p.h0_mm * rng.uniform(0.4, 1.0, n)
            p.M = rng.uniform(0.0, 30.0, n)
            p.T_C = rng.uniform(90.0, 185.0, n)
            tau = {"scalaire": 12.0, "tableau": rng.uniform(1.0, 1e4, n), "zero": 0.0,
                   "mixte": np.where(rng.random(n) < 0.5, 0.0, rng.uniform(1.0, 100.0, n))}[forme_tau]
            q = plaque_cpp(p)
            ref = se.secher(p, mat, dt, tau)
            res = dc.secher(q, p_cpp, dt, tau)
            proche(q.M, p.M)
            proche(q.T_C, p.T_C)
            assert res == pytest.approx(ref, rel=1e-9, abs=1e-15)


def test_thermique_et_sechage_couples(config):
    """Suite de pas « conduction puis séchage », comme l'intégrateur (cinétique τ_v / porosité par couche)."""
    mat = config["materiau"]
    p_cpp = dc.parametres(mat, config["modele"])
    tau_v = se.temps_echappement_s(50.0, 50.0, valeur(mat, "hydrique.diffusivite_vapeur_m2_s"))
    assert dc.temps_echappement_s(50.0, 50.0, p_cpp.diffusivite_vapeur_m2_s) == pytest.approx(tau_v, rel=1e-14)
    n, dt, e0, v = 41, 0.02, 20.0, 20.0 / 60.0
    p = cd.Plaque.uniforme(e0, 370.0, 18.0, 20.0, n)
    q = plaque_cpp(p)
    bas, haut = cl.Contact(170.0), cl.Contact(170.0)
    eD = 0.6
    t, eau_ref, eau_cpp = 0.0, 0.0, 0.0
    while t < 60.0 - 1e-9:
        t += dt
        e = e0 - v * min(t, 36.0)
        cd.comprimer_uniforme(p, e)
        dc.comprimer_uniforme(q, e)
        cd.pas_implicite(p, bas, haut, dt, mat)
        dc.pas_implicite(q, cl_cpp(bas), cl_cpp(haut), dt, p_cpp)
        eps = 1.0 - p.h_mm / p.h0_mm
        eau_ref += se.secher(p, mat, dt, tau_v / se.facteur_porosite(eps, eD))
        eau_cpp += dc.secher(q, p_cpp, dt, tau_v / dc.facteur_porosite(eps, eD))
    assert eau_ref > 0
    proche(q.T_C, p.T_C)
    proche(q.M, p.M)
    assert eau_cpp == pytest.approx(eau_ref, rel=1e-9)
