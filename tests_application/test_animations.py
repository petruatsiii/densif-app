"""J8 : animations. Chaque valeur affichée vient du moteur C++ ; l'animation s'ouvre depuis le bloc du schéma."""
import densif_core as dc
import numpy as np
import pytest

from densif_app import moteurs
from densif_app.animations import ANIMATIONS, PageAnimations
from densif_app.animations.page import AnimationTransitionVitreuse


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_blocs_du_schema():
    ids = {b["id"] for b in moteurs.schema()["blocs"]}
    blocs_anim = {b["animation"] for b in moteurs.schema()["blocs"] if b.get("animation")}
    assert {a.bloc for a in ANIMATIONS} <= ids
    assert blocs_anim <= {a.bloc for a in ANIMATIONS}


def test_transition_vitreuse(app):
    a = AnimationTransitionVitreuse()
    cfg = moteurs.configuration()
    p = dc.parametres(cfg["materiau"], cfg["modele"])
    a.c_M.regler(12.0)
    a.c_T.regler(20.0)
    v = a.dernier
    assert v["Tg_C"] == float(dc.Tg_paroi(12.0, p)) and v["T_etoile_C"] < 0 and "vitreux" in a.info.text()
    assert v["Es_MPa"] == float(dc.module_paroi_en_place(20.0, 12.0, p))
    a.c_T.regler(200.0)
    assert a.dernier["T_etoile_C"] > 0 and "caoutchoutique" in a.info.text()
    assert a.dernier["Es_MPa"] < v["Es_MPa"]                  # la paroi ramollit en passant Tg
    # courbe Tg(M) tracée = moteur C++
    x, y = a.g_tg.listDataItems()[0].getData()
    np.testing.assert_array_equal(y, dc.Tg_paroi(x, p))
    a.animer()
    for _ in range(5):
        a._tic()
    assert a.c_T.valeur() == pytest.approx(25.0, abs=1.0)
    a.arreter()


def test_page_et_schema(app):
    from densif_app.fenetre import FenetrePrincipale
    f = FenetrePrincipale()
    f.pages["schema"].choisir("tg")
    assert f.pages["schema"].b_animation.isEnabled()
    f.pages["schema"].b_animation.click()
    assert f.pile.currentWidget() is f.pages["animations"]
    assert isinstance(f.pages["animations"].pile.currentWidget(), AnimationTransitionVitreuse)
    f.pages["schema"].choisir("serie")
    assert not f.pages["schema"].b_animation.isEnabled()
    f.close()
