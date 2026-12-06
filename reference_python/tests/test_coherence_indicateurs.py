"""Les indicateurs retrouvent les valeurs connues sur des courbes synthétiques."""
import numpy as np
import pytest

from densif5.analyse import indicateurs as ind
from densif5.analyse.normalisation import qualite_regroupement

CFG = {"fenetre_module_eps": 0.01, "eps_max_module": 0.08, "plateau_eps": [0.10, 0.30],
       "temps_relaxation_s": [1.0, 10.0, 100.0]}


def _courbe_trilineaire(E=200.0, sy=4.0, h=5.0):
    eps = np.linspace(0, 0.6, 3001)
    ey = sy / E
    sig = np.where(eps < ey, E * eps, sy + h * (eps - ey))
    sig = sig + np.where(eps > 0.45, 400 * (eps - 0.45) ** 2, 0.0)
    return eps, sig


def test_module_et_plateau():
    eps, sig = _courbe_trilineaire()
    r = ind.indicateurs_charge(eps, sig, CFG)
    assert r["E_app_MPa"] == pytest.approx(200.0, rel=1e-3)
    assert r["sigma_pl_MPa"] == pytest.approx(4.0 + 5.0 * (0.2 - 0.02), rel=1e-3)
    assert r["pente_pl_MPa"] == pytest.approx(5.0, rel=1e-3)
    assert r["sigma_y_MPa"] == pytest.approx(4.0, rel=1e-2)


def test_energie():
    eps = np.linspace(0, 0.5, 501)
    r = ind.indicateurs_charge(eps, np.full_like(eps, 2.0), CFG)
    assert r["W_tot_MJ_m3"] == pytest.approx(1.0, rel=1e-6)


def test_qualite_regroupement_parfait():
    x = np.linspace(-50, 50, 30)
    assert qualite_regroupement(x, 10 ** (0.5 - 0.01 * x)) < 1e-10
