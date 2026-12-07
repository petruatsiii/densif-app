"""J6 : constantes. Liste lue dans la configuration de référence (jamais modifiée) ; une constante changée change
le calcul C++ comme une configuration modifiée à la main ; jeux sauvés et rechargés ; la page pilote tout cela."""
import copy
import time

import numpy as np
import pytest

from densif_app import chemins, moteurs
from densif_app.constantes import PageConstantes
from densif_app.constantes.page import bornes

ES = "paroi_en_place.Es_v_MPa"


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def dossier(tmp_path, monkeypatch):
    monkeypatch.setattr(chemins, "dossier_utilisateur", lambda: tmp_path)


def test_liste():
    c = moteurs.constantes()
    assert len(c) >= 80
    assert {x["statut"] for x in c} <= set(moteurs.STATUTS) | {""}
    es = next(x for x in c if x["chemin"] == ES)
    assert es["statut"] == "CAL" and es["plage"]
    for x in c:
        lo, hi, _ = bornes(x)
        if isinstance(x["valeur"], (int, float)):
            assert lo <= x["valeur"] <= hi


def test_config_modifiee_sans_toucher_la_reference():
    avant = copy.deepcopy(moteurs.configuration())
    v0 = next(x["valeur"] for x in moteurs.constantes() if x["chemin"] == ES)
    cfg = moteurs.config_modifiee({ES: 1.2 * v0})
    assert cfg["materiau"]["paroi_en_place"]["Es_v_MPa"]["valeur"] == 1.2 * v0
    assert moteurs.configuration() == avant
    e = next(x for x in moteurs.essais() if x.phase == "A")
    ref, mod = moteurs.prediction(e), moteurs.prediction(e, cfg)
    assert mod["sigma_MPa"][-1] > ref["sigma_MPa"][-1]          # parois plus raides → contrainte plus élevée


def test_jeux():
    f = moteurs.sauver_jeu("essai Es +20 %", {ES: 11000.0})
    assert f.exists() and moteurs.jeux() == {"essai Es +20 %": {ES: 11000.0}}


def attendre(app, p, delai=60):
    t0 = time.perf_counter()
    app.processEvents()
    while (p.minuteur.isActive() or p._effet is not None) and time.perf_counter() - t0 < delai:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()


def test_page(app):
    e = next(x for x in moteurs.essais() if x.phase == "A")
    p = PageConstantes([e])
    p.remplir()
    p.recherche.setText("Es_v_MPa")
    assert [c["chemin"] for c in p.visibles] == [ES]
    p.table.setCurrentCell(0, 0)
    v0 = p.ref[ES]
    p.valeur.setValue(1.2 * v0)
    attendre(app, p)
    ref, mod, (val, _) = p.dernier
    assert val == {ES: pytest.approx(1.2 * v0)}
    direct = moteurs.prediction(e, moteurs.config_modifiee(val))
    np.testing.assert_array_equal(mod["sigma_MPa"], direct["sigma_MPa"])
    p.nom_jeu.setText("raide")
    p.sauver()
    p.tout_revenir()
    attendre(app, p)
    assert not p.modifs and p.dernier[2] == ({}, {})
    p.choix_jeu.setCurrentText("raide")
    p.charger()
    assert p.modifs == {ES: pytest.approx(1.2 * v0)}
    p.revenir()
    assert not p.modifs
    p.statut.setCurrentIndex(1)
    assert all(c["statut"] == p.statut.currentData() for c in p.visibles)
    attendre(app, p)
    p.fermer()
