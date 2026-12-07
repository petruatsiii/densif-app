"""J5 : simulateur. Protocole standard d'une pièce réelle = calcul C++ direct (au bit près) ; éditeur de protocole =
segments du protocole standard ; conditions modifiées → essai libre ; protocole refusé par le moteur → message."""
import time

import numpy as np
import pytest

import densif_core as dc
from densif_app import moteurs
from densif_app.simulateur import PageSimulateur


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def page(app):
    e = next(x for x in moteurs.essais() if x.phase == "A" and x.t_maintien_min > 0)
    p = PageSimulateur([e])
    p.remplir()
    yield p
    p.fermer()


def attendre_calcul(app, p, delai=120):
    t0 = time.perf_counter()
    while p._calcul is not None and time.perf_counter() - t0 < delai:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()


def test_protocole_standard(app, page):
    e = page._essais[0]
    seg = page.segments()
    assert seg == moteurs.protocole_standard(e)
    assert page.essai() is e
    page.calculer()
    attendre_calcul(app, page)
    ref = dc.simuler_cycles(e, moteurs.configuration(), moteurs.protocole_standard(e))
    for k in ("t_s", "sigma_MPa", "ecrasement_mm"):
        np.testing.assert_array_equal(page.resultat[k], ref[k])
    assert page.resultat["epaisseur_finale_mm"] == ref["epaisseur_finale_mm"]
    assert "Épaisseur après sortie mesurée" in page.message.text()


def test_conditions_modifiees(app, page):
    page.champs["T_plateaux_C"].setValue(page.champs["T_plateaux_C"].value() + 10.0)
    e = page.essai()
    assert e.code == "libre" and e.T_plateaux_C == page._essais[0].T_plateaux_C + 10.0
    page.champs["t_maintien_min"].setValue(0.0)            # protocole standard suivi : maintien minimal
    assert [s["type"] for s in page.segments()][:2] == ["charge", "maintien"]
    page.calculer()
    attendre_calcul(app, page)
    assert page.resultat is not None and "sans mesure" in page.message.text()


def test_protocole_libre_refuse(app, page):
    page.r_libre.setChecked(True)
    page.ecrire_segments([{"type": "sortie", "delai_s": 10.0}, {"type": "maintien", "duree_s": 10.0}])  # sortie au milieu
    page.calculer()
    attendre_calcul(app, page)
    assert page.resultat is None and "refuse" in page.message.text()
    page.ecrire_segments([{"type": "charge", "taux": 0.5, "vitesse_mm_min": 20.0}, {"type": "decharge", "force_N": 200.0},
                          {"type": "sortie", "delai_s": 10.0}])
    page.calculer()
    attendre_calcul(app, page)
    assert page.resultat is not None and page.resultat["epaisseur_finale_mm"] is not None


def test_hors_domaine_signale(app, page):
    page.champs["M0_pct"].setValue(30.0)                    # au-delà des humidités des essais
    page.calculer()
    attendre_calcul(app, page)
    assert page.resultat is not None and page.hors and "hors du domaine" in page.message.text()
