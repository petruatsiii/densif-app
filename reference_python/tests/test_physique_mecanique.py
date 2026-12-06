"""Loi de paroi et loi d'une couche : cas limites et cohérence avec les sources."""
import math

import numpy as np
import pytest

from densif5.configuration import valeur
from densif5.materiau import paroi
from densif5.mecanique import densification, effondrement, elastique, loi_couche


def test_constituants_retrouvent_cousins(config):
    """Aux conditions des mesures de Cousins (20 °C), le modèle redonne les valeurs publiées."""
    m, mod = config["materiau"], config["modele"]
    assert paroi.module_constituant(20.0, 3.6, "lignine", m, mod) == pytest.approx(6700, rel=0.02)
    assert paroi.module_constituant(20.0, 12.0, "lignine", m, mod) == pytest.approx(3100, rel=0.05)
    assert paroi.module_constituant(20.0, 0.5, "hemicelluloses", m, mod) == pytest.approx(8000, rel=0.02)
    assert paroi.module_constituant(20.0, 30.0, "hemicelluloses", m, mod) < 30.0     # quasi saturées : ~10 MPa


@pytest.mark.parametrize("cons", ["lignine", "hemicelluloses"])
def test_ramollissement_monotone(config, cons):
    m, mod = config["materiau"], config["modele"]
    E_T = paroi.module_constituant(np.linspace(20, 180, 30), 10.0, cons, m, mod)
    E_M = paroi.module_constituant(60.0, np.linspace(0, 25, 30), cons, m, mod)
    assert np.all(np.diff(E_T) < 0) and np.all(np.diff(E_M) < 0)


def test_halpin_tsai_entre_les_bornes():
    """Le module transverse d'un composite est entre la borne en série (Reuss) et en parallèle (Voigt)."""
    for Ef, Em, phi in ((27200, 500, 0.5), (27200, 20, 0.5), (27200, 7000, 0.3)):
        E = paroi.halpin_tsai(Ef, Em, phi, 2.0)
        assert 1 / (phi / Ef + (1 - phi) / Em) <= E <= phi * Ef + (1 - phi) * Em


def test_reuss_inferieur_a_voigt():
    assert paroi.module_matrice(10, 3000, 0.4, 0.6, "reuss") < paroi.module_matrice(10, 3000, 0.4, 0.6, "voigt")


def test_constantes_gibson_ashby(config):
    """Rapport flambement / module = 0.22 / 2.31 (hexagones réguliers), indépendant de la densité.
    Vérifie la loi de Gibson–Ashby elle-même : exposant de densité 3 (E4b : le modèle retient un exposant mesuré)."""
    import copy
    m = copy.deepcopy(config["materiau"])
    m["solide_cellulaire"]["exposant_densite"]["valeur"] = 3.0
    assert effondrement.rapport_contrainte_module(0.25, m, "flambement") == pytest.approx(0.22 / 2.31, rel=0.01)
    assert elastique.module(1.0, 0.2, m) / elastique.module(1.0, 0.1, m) == pytest.approx(8.0)


def test_densification_gibson_ashby(config):
    """E3 : plateau puis densification de Gibson-Ashby, G(ε) = max(1, (1/D)(ε_D/(ε_D − ε))^m)."""
    m = config["materiau"]
    rr = 0.25
    alpha = valeur(m, "solide_cellulaire.alpha_densification")
    eD = float(densification.eps_D(rr, m))
    assert eD == pytest.approx(1 - alpha * rr)
    e1 = float(densification.eps_1(rr, m))
    assert densification.facteur(0.0, rr, m) == pytest.approx(1.0)
    assert densification.facteur(e1, rr, m) == pytest.approx(1.0, rel=1e-9)
    assert densification.facteur(0.5 * (e1 + eD), rr, m) > 1.0
    assert densification.facteur(eD - 1e-3, rr, m) > 30


def test_efficacite_maximale_coherente(config):
    """ε d'efficacité maximale : entre la fin du plateau et ε_D."""
    m = config["materiau"]
    e = densification.eps_efficacite_max(0.25, m)
    assert float(densification.eps_1(0.25, m)) <= e < float(densification.eps_D(0.25, m))


def test_loi_couche_continue_et_croissante(config):
    m, mod = config["materiau"], config["modele"]
    e = loi_couche.etat(40.0, 9.0, 0.245, m, mod)
    eps = np.linspace(0, 0.6, 3001)
    s = loi_couche.contrainte(eps, e, m)
    assert s[0] == 0.0 and np.all(np.diff(s) >= -1e-12)
    assert np.max(np.abs(np.diff(s))) < 0.05 * s.max()          # pas de saut
    assert loi_couche.contrainte(1e-4, e, m) == pytest.approx(e.E_MPa * 1e-4, rel=1e-3)


def test_plus_chaud_plus_humide_plus_mou(config):
    m, mod = config["materiau"], config["modele"]
    a = loi_couche.etat(30.0, 9.0, 0.245, m, mod).sigma_c_MPa
    assert loi_couche.etat(100.0, 9.0, 0.245, m, mod).sigma_c_MPa < a
    assert loi_couche.etat(30.0, 17.0, 0.245, m, mod).sigma_c_MPa < a
