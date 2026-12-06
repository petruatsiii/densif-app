"""Cas limites physiques des lois matériau."""
import numpy as np
import pytest

from densif5.configuration import valeur
from densif5.materiau import proprietes_thermiques as pt
from densif5.materiau import tg


@pytest.mark.parametrize("cons, cle", [("lignine", "tg_lignine"), ("hemicelluloses", "tg_hemicelluloses")])
def test_tg_bois_sec(config, cons, cle):
    assert tg.Tg(0.0, cons, config["materiau"], config["modele"]) == pytest.approx(
        valeur(config["materiau"], f"{cle}.Tg_sec_C"))


@pytest.mark.parametrize("cons", ["lignine", "hemicelluloses"])
def test_tg_decroit_avec_humidite(config, cons):
    T = tg.Tg(np.linspace(0, 25, 50), cons, config["materiau"], config["modele"])
    assert np.all(np.diff(T) < 0)


def test_hemicelluloses_plus_sensibles_que_lignine(config):
    m, mod = config["materiau"], config["modele"]
    assert tg.Tg(15.0, "hemicelluloses", m, mod) < tg.Tg(15.0, "lignine", m, mod)


def test_kwei_sans_q_egale_gordon_taylor():
    w = np.linspace(0, 0.3, 7)
    assert np.allclose(tg.kwei(w, 200, -137, 2.0, 0.0), tg.gordon_taylor(w, 200, -137, 2.0))


def test_T_reduite_signe(config):
    m, mod = config["materiau"], config["modele"]
    assert tg.T_reduite(170.0, 20.0, "lignine", m, mod) > 0       # bois humide à 170 °C : ramolli
    assert tg.T_reduite(20.0, 9.0, "lignine", m, mod) < 0         # bois ambiant à 20 °C : vitreux


def test_diffusivite_ordre_de_grandeur(config):
    a = pt.diffusivite(370.0, 10.0, 60.0, config["materiau"])
    assert 0.8e-7 < a < 2.5e-7      # bois de faible densité : ~1e-7 m2/s


def test_conductivite_croit_avec_densite_et_humidite(config):
    m = config["materiau"]
    assert pt.conductivite(450, 10, m) > pt.conductivite(350, 10, m)
    assert pt.conductivite(400, 20, m) > pt.conductivite(400, 5, m)


def test_mise_en_place_rechauffe_le_front(config, essais):
    """Plus la pièce reste posée sur le plateau chaud, plus la couche qui s'effondre est chaude ;
    et des plateaux plus chauds donnent un front plus chaud."""
    from densif5.thermique import simulation as si
    e = next(x for x in essais if x.code == "C1a.2")
    eps = np.linspace(0.1, 0.3, 5)
    Tf = {}
    for duree in (0.0, 35.0):
        h = si.simuler(e, config, t_fin_s=20.0, protocole_modifie={"mise_en_place_s": duree})
        Tf[duree] = si.T_front(e, h, eps, 0.66, config["projet"]["numerique"]["n_couches"]).mean()
    assert Tf[35.0] > Tf[0.0] + 5.0
