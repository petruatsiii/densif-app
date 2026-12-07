"""J5 : page Données (mesure et prévision C++ superposées)."""
import numpy as np
import pytest

from densif_app import moteurs
from densif_app.donnees import PageDonnees


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_prediction_et_mesure():
    e = next(x for x in moteurs.essais() if x.phase == "A" and x.t_maintien_min > 0)
    m, p = moteurs.mesures(e), moteurs.prediction(e)
    assert len(m["eps"]) == len(m["sigma_MPa"]) and m["r_maintien"] is not None
    assert p["r_maintien"] is not None and 0 < p["r_maintien"][-1] < 1
    assert abs(p["e_apres_mm"] - e.e_apres_mm) < 2.0           # ordre de grandeur (RMS validation ≈ 0.4 mm)
    # même σ en fin de charge que le croisement des pièces (ordre de grandeur de la mesure)
    assert 0.5 < p["sigma_MPa"][-1] / np.interp(p["eps"][-1], m["eps"], m["sigma_MPa"]) < 2


def test_page(app):
    p = PageDonnees()
    p.remplir()
    n = p.liste.count()
    assert n == len(moteurs.essais())
    for k, ph in ((1, "A"), (2, "B"), (3, "C")):
        p.phase.setCurrentIndex(k)
        assert all(e.phase == ph for e in p.visibles)
    p.phase.setCurrentIndex(1)
    p.liste.setCurrentRow(5)
    assert moteurs.libelle_essai(p.visibles[5]) in p.info.text()
    assert len(p.g_charge.listDataItems()) >= 1
