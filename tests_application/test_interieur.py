"""J5 : intérieur de la pièce. Relevé pas à pas = calcul d'un coup (au bit près) ; dimensions des cartes ; le profil
affiché à un instant est l'état relevé ; la page calcule sans écran."""
import time

import numpy as np
import pytest

import densif_core as dc
from densif_app import moteurs
from densif_app.interieur import PageInterieur


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def essai():
    return next(e for e in moteurs.essais() if e.phase == "A" and e.t_maintien_min > 0)


def test_releve(essai):
    d = moteurs.releve_interieur(essai, True)
    ref = dc.Simulation(essai, moteurs.configuration(), avec_maintien=True)
    ref.simuler()
    r = ref.resultat()
    n, N = len(d["t_s"]), len(d["z0_mm"])
    assert n == ref.chronos()["pas"]
    for k, _, _ in moteurs.GRANDEURS_COUCHES:
        assert d[k].shape == (n, N), k
    np.testing.assert_array_equal(d["T_C"][-1], r["etat_fin"]["T_C"])
    np.testing.assert_array_equal(d["eps"][-1], r["etat_fin"]["eps"])
    # σ relevés pendant la charge = σ du calcul d'un coup
    charge = [i for i, p in enumerate(d["phase"]) if p == "charge"]
    np.testing.assert_array_equal(d["sigma_MPa"][charge], r["sigma_MPa"][: len(charge)])
    assert np.all(np.isnan(d["E_MPa"][0]))                       # mise en place : pas encore de bloc modules
    assert np.all(d["rho_kg_m3"] >= essai.rho0 - 1e-9)
    cfg = moteurs.configuration()                                  # raideur de la paroi : C++ module_paroi
    np.testing.assert_array_equal(d["Es_MPa"], dc.module_paroi(d["T_C"], d["M"], dc.parametres(cfg["materiau"],
                                                                                                 cfg["modele"])))
    assert moteurs.releve_interieur(essai, True, arret=lambda: True) is None


def test_page(app, essai):
    p = PageInterieur([essai])
    p.remplir()
    p.calculer()
    t0 = time.perf_counter()
    while p._calcul is not None and time.perf_counter() - t0 < 120:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()
    assert p.d is not None
    for k in range(p.grandeur.count()):
        p.grandeur.setCurrentIndex(k)
        i = len(p.d["t_s"]) // 2
        p.curseur.setValue(i)
        x, z = p.courbe_p.getData()
        np.testing.assert_array_equal(x, p.d[p.cle()][i])
        np.testing.assert_array_equal(z, p.d["z0_mm"])
    assert len(p.vue.scene().items()) == len(p.d["z0_mm"]) + 1
    p.b_lire.setChecked(True)
    for _ in range(5):
        app.processEvents()
        time.sleep(0.04)
    p.fermer()
