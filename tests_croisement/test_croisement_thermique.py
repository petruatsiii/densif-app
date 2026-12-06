"""Thermique : conduction 1D (pas implicite isolé et suite de pas), conditions aux limites, série de Fourier —
C++ contre Python, 1e-9 relatif."""
import numpy as np
import pytest

import densif_core as dc
from densif5.thermique import conditions_limites as cl, conduction_1d as cd, estimation_analytique as th

from outils_croisement import cl_cpp, config_de_reference, plaque_cpp, proche, variante

CONDITIONS = [
    (cl.Contact(170.0), cl.Contact(170.0)),
    (cl.Contact(150.0), cl.Convection(150.0, 25.0)),
    (cl.Contact(170.0, 2e-4), cl.Adiabatique()),
    (cl.Convection(20.0, 10.0), cl.Convection(170.0, 20.0)),
    (cl.Adiabatique(), cl.Adiabatique()),
]


@pytest.fixture(scope="module")
def config():
    return config_de_reference()


def _plaque_aleatoire(rng, n, comprimee=True):
    p = cd.Plaque.uniforme(20.0, rng.uniform(300, 450), 10.0, 20.0, n)
    p.h0_mm = rng.uniform(0.3, 0.7, n)
    p.h_mm = p.h0_mm * (rng.uniform(0.3, 1.0, n) if comprimee else 1.0)
    p.M = rng.uniform(0.0, 30.0, n)
    p.T_C = rng.uniform(20.0, 175.0, n)
    return p


@pytest.mark.parametrize("n", [1, 2, 7, 41])
@pytest.mark.parametrize("ic", range(len(CONDITIONS)))
@pytest.mark.parametrize("vapeur", [False, True])
def test_pas_isole(config, n, ic, vapeur):
    c = variante(config, materiau={"hydrique.diffusivite_vapeur_transverse_m2_s": 2e-6} if vapeur else None)
    mat = c["materiau"]
    p_cpp = dc.parametres(mat, c["modele"])
    rng = np.random.default_rng(100 * n + ic)
    bas, haut = CONDITIONS[ic]
    for dt in (1e-3, 0.1, 5.0):
        p = _plaque_aleatoire(rng, n)
        q = plaque_cpp(p)
        proche(q.conductivite_W_mK(p_cpp), p.conductivite_W_mK(mat, None))
        proche(q.capacite_J_m2K(p_cpp), p.capacite_J_m2K(mat, None))
        ref = cd.pas_implicite(p, bas, haut, dt, mat)
        res = dc.pas_implicite(q, cl_cpp(bas), cl_cpp(haut), dt, p_cpp)
        proche(q.T_C, p.T_C)
        proche(res, ref, atol=1e-9)


def test_proprietes_constantes():
    props = cd.ProprietesConstantes(k_W_mK=0.12, rho_c_J_m3K=1e6)
    props_cpp = dc.ProprietesConstantes(0.12, 1e6)
    rng = np.random.default_rng(3)
    for bas, haut in CONDITIONS:
        p = _plaque_aleatoire(rng, 30)
        q = plaque_cpp(p)
        ref = cd.pas_implicite(p, bas, haut, 0.05, None, props)
        res = dc.pas_implicite(q, cl_cpp(bas), cl_cpp(haut), 0.05, props=props_cpp)
        proche(q.T_C, p.T_C)
        proche(res, ref, atol=1e-9)
        proche(q.energie_J_m2(props=props_cpp), p.energie_J_m2(None, props))


def test_conductance_bord():
    for c in (cl.Contact(170.0), cl.Contact(170.0, 1e-3), cl.Convection(20.0, 15.0), cl.Adiabatique()):
        for h, k in ((1e-4, 0.1), (5e-4, 0.2), (2e-3, 0.05)):
            assert cl_cpp(c).U_W_m2K == c.U_W_m2K
            q = dc.Plaque.uniforme(h * 1e3, 400.0, 10.0, 20.0, 1)
            # conductance_bord est interne : vérifiée par le flux d'un pas sur une couche à k constant
            p = cd.Plaque.uniforme(h * 1e3, 400.0, 10.0, 20.0, 1)
            props = cd.ProprietesConstantes(k, 1e6)
            ref = cd.pas_implicite(p, c, cl.Adiabatique(), 0.1, None, props)
            res = dc.pas_implicite(q, cl_cpp(c), dc.ConditionLimite.adiabatique(), 0.1, props=dc.ProprietesConstantes(k, 1e6))
            proche(res, ref, atol=1e-12)


@pytest.mark.parametrize("sequence", ["chauffe_comprimee", "mise_en_place_puis_charge"])
def test_suite_de_pas(config, sequence):
    """Suite de pas (comme simulation.simuler, compression uniforme imposée) : l'écart reste de l'ordre de
    l'arrondi après des milliers de pas."""
    mat = config["materiau"]
    p_cpp = dc.parametres(mat, config["modele"])
    n, dt, e0, v = 41, 0.02, 20.0, 20.0 / 60.0
    p = cd.Plaque.uniforme(e0, 370.0, 12.0, 20.0, n)
    q = plaque_cpp(p)
    if sequence == "chauffe_comprimee":
        etapes = [(cl.Contact(170.0), cl.Contact(170.0), 36.0, True)]
    else:
        etapes = [(cl.Contact(150.0), cl.Convection(150.0, 20.0), 35.0, False),
                  (cl.Contact(150.0), cl.Contact(150.0), 30.0, True)]
    t_comp = 0.0
    for bas, haut, duree, comp in etapes:
        t = 0.0
        while t < duree - 1e-9:
            pas = min(dt, duree - t)
            t += pas
            if comp:
                t_comp += pas
                cd.comprimer_uniforme(p, e0 - v * t_comp)
                dc.comprimer_uniforme(q, e0 - v * t_comp)
                proche(q.h_mm, p.h_mm)
            cd.pas_implicite(p, bas, haut, pas, mat)
            dc.pas_implicite(q, cl_cpp(bas), cl_cpp(haut), pas, p_cpp)
    proche(q.T_C, p.T_C)
    assert np.max(np.abs(q.T_C - p.T_C)) < 1e-9


def test_plaque_uniforme():
    p, q = cd.Plaque.uniforme(19.7, 365.0, 11.0, 23.0, 37), dc.Plaque.uniforme(19.7, 365.0, 11.0, 23.0, 37)
    proche(q.h0_mm, p.h0_mm)
    proche(q.z_mm, p.z_mm)
    proche(q.m0_kg_m2, p.m0_kg_m2)
    assert q.epaisseur_mm == pytest.approx(p.epaisseur_mm, rel=1e-14)


def test_serie_de_fourier():
    xi = np.linspace(0.0, 1.0, 41)
    for Fo in (0.0, 5e-7, 1e-4, 1e-3, 0.01, 0.05, 0.2, 1.0):
        for n in (60, 200):
            proche(dc.theta(xi, Fo, n), th.theta(xi, Fo, n), atol=1e-12)
    t = np.linspace(0.0, 80.0, 33)
    for eps_max in (0.0, 0.3, 0.6):
        proche(dc.fourier_compression(t, 20.0, 20.0, 1.2e-7, eps_max), th.fourier_compression(t, 20.0, 20.0, 1.2e-7, eps_max))
