"""J8 : animations. Chaque valeur affichée vient du moteur C++ (comparée au bit près à un appel direct) ; chaque
animation s'ouvre depuis le bloc du schéma ; les curseurs relancent le calcul."""
import densif_core as dc
import numpy as np
import pytest

from densif_app import moteurs
from densif_app.animations import ANIMATIONS, PageAnimations
from densif_app.animations.materiau import AnimationCellules, AnimationModulesParoi
from densif_app.animations.ouverture import MAINTIENS_MIN, AnimationOuverture
from densif_app.animations.page import AnimationTransitionVitreuse
from densif_app.animations.piece import (AnimationCouchesSerie, AnimationSechage, AnimationThermique,
                                         AnimationViscosite, piece_de_base)


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def p():
    cfg = moteurs.configuration()
    return dc.parametres(cfg["materiau"], cfg["modele"])


def _egal(a: dict, b: dict):
    for k in ("t_s", "sigma_MPa", "T_C", "M", "eps", "eps_p", "h_mm", "pores_ouverts", "Tg_C", "sc_MPa"):
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)


def test_huit_animations_et_schema():
    """Les 8 animations du cahier des charges (point 11), chacune rattachée à un bloc du schéma."""
    assert len(ANIMATIONS) == 8 and len({a.bloc for a in ANIMATIONS}) == 8
    blocs = moteurs.schema()["blocs"]
    ids = {b["id"] for b in blocs}
    blocs_anim = {b["animation"] for b in blocs if b.get("animation")}
    assert {a.bloc for a in ANIMATIONS} <= ids
    assert blocs_anim == {a.bloc for a in ANIMATIONS}             # chaque animation est accessible du schéma


def test_transition_vitreuse(app, p):
    a = AnimationTransitionVitreuse()
    a.c_M.regler(12.0)
    a.c_T.regler(20.0)
    v = a.dernier
    assert v["Tg_C"] == float(dc.Tg_paroi(12.0, p)) and v["T_etoile_C"] < 0 and "vitreux" in a.info.text()
    assert v["Es_MPa"] == float(dc.module_paroi_en_place(20.0, 12.0, p))
    a.c_T.regler(200.0)
    assert a.dernier["T_etoile_C"] > 0 and "caoutchoutique" in a.info.text()
    assert a.dernier["Es_MPa"] < v["Es_MPa"]                  # la paroi ramollit en passant Tg
    x, y = a.g_tg.listDataItems()[0].getData()
    np.testing.assert_array_equal(y, dc.Tg_paroi(x, p))
    a.animer()
    for _ in range(5):
        a._tic()
    assert a.c_T.valeur() == pytest.approx(25.0, abs=1.0)
    a.arreter()


def test_thermique(app):
    a = AnimationThermique()
    a.curseurs["mise_en_place_s"].regler(20.0)
    a.curseurs["T_plateaux_C"].regler(160.0)
    a.calculer()
    e = moteurs.essai_libre(piece_de_base(), **{k: c.valeur() for k, c in a.curseurs.items()
                                                 if k != "mise_en_place_s"})
    assert e.T_plateaux_C == 160.0
    ref = moteurs.releve_interieur(e, True, config=moteurs.config_protocole(mise_en_place_s=20.0))
    _egal(a.d, ref)
    assert ref["t_s"][0] == pytest.approx(-20.0 + 0.1, abs=0.05)              # la pose dure 20 s
    assert moteurs.configuration()["projet"]["protocole"]["mise_en_place_s"] == 35.0   # référence intacte
    a.aller_a(-5.0)                                                           # pendant la pose
    i = a.i()
    assert a.d["phase"][i] == "mise_en_place" and a.dernier["pose"]
    assert a.dernier["T_bas"] == ref["T_C"][i, 0] and a.dernier["T_coeur"] == ref["T_C"][i, ref["T_C"].shape[1] // 2]
    assert a.dernier["T_bas"] > a.dernier["T_haut"]                  # seul le plateau inférieur touche
    x, y = a.c_profil.getData()
    np.testing.assert_array_equal(y, ref["T_C"][i])
    a.temps.setValue(a.temps.maximum())
    assert not a.dernier["pose"] and a.dernier["T_coeur"] < a.dernier["T_bas"]     # le cœur reste plus froid
    a.b_lire.setChecked(True)
    a.temps.setValue(a.temps.maximum())
    a._suivant()
    assert not a.b_lire.isChecked()                                  # la lecture s'arrête à la fin
    a.arreter()


def test_sechage(app):
    a = AnimationSechage()
    _egal(a.d, moteurs.releve_interieur(a.essai(), True))
    a.temps.setValue(a.temps.maximum())
    i = a.i()
    assert a.dernier["M_face"] == a.d["M"][i, 0] < a.essai().M0_pct           # la face chaude a séché
    np.testing.assert_array_equal(a.c_f.yData, 10.0 * a.d["pores_ouverts"][i])
    assert a.dernier["ouverts_min"] < 0.5                                     # pores fermés par la compression
    assert np.all(a.d["pores_ouverts"][0] == 1.0)                             # rien n'est fermé pendant la pose
    a.arreter()


def test_couches_en_serie(app):
    a = AnimationCouchesSerie()
    phases = np.array(a.d["phase"])
    fin = int(np.nonzero(phases == "charge")[0][-1])
    a.aller_a(float(a.d["t_s"][fin]))
    i = a.i()
    np.testing.assert_array_equal(a.c_sc.yData, a.d["sc_MPa"][i])
    np.testing.assert_array_equal(a.c_eps.yData, a.d["eps"][i])
    assert a.dernier["au_dela"] > 0
    # milieu de la charge : les couches des faces (chaudes, molles) sont plus écrasées que le cœur
    a.aller_a(0.5 * float(a.d["t_s"][fin]))
    e = a.d["eps"][a.i()]
    assert max(e[0], e[-1]) > e[len(e) // 2]
    a.arreter()


def test_viscosite_et_mecanosorption(app):
    a = AnimationViscosite()
    sans = moteurs.config_modifiee({"viscosite.mecanosorption": 0.0})
    _egal(a.d, moteurs.releve_interieur(a.essai(), True))
    _egal(a.sans, moteurs.releve_interieur(a.essai(), True, config=sans))
    a.temps.setValue(a.temps.maximum())
    assert a.dernier["sigma"] == a.d["sigma_MPa"][-1] and a.dernier["sigma_sans"] == a.sans["sigma_MPa"][-1]
    assert a.dernier["sigma"] < a.dernier["sigma_sans"]          # la mécanosorption accélère la relaxation
    assert a.d["sigma_MPa"][-1] < a.d["sigma_MPa"].max()         # la force chute au maintien
    a.curseurs["t_maintien_min"].regler(2.0)
    a.calculer()
    assert a.d["t_s"][-1] < 200.0
    a.arreter()


def test_modules_de_paroi(app, p):
    a = AnimationModulesParoi()
    a.c_M.regler(12.0)
    a.c_rho.regler(400.0)
    rr = 400.0 / moteurs.configuration()["materiau"]["rho_paroi"]["valeur"]
    T = a.T
    et = dc.etats_couches(T, np.full_like(T, 12.0), rr, p)
    np.testing.assert_array_equal(a.c_E.yData, et.E)
    np.testing.assert_array_equal(a.c_sc.yData, et.sc)
    np.testing.assert_array_equal(a.c_Es.yData, dc.module_paroi_en_place(T, np.full_like(T, 12.0), p))
    np.testing.assert_array_equal(a.c_ey.yData, 100.0 * dc.reperes_squelette(et)["ey"])
    assert a.Tg == float(dc.Tg_paroi(12.0, p))
    a.c_T.regler(40.0)
    froid = dict(a.dernier)
    a.c_T.regler(180.0)
    assert a.dernier["E_MPa"] < froid["E_MPa"] / 10 and a.dernier["sc_MPa"] < froid["sc_MPa"]   # chute après Tg
    assert "caoutchoutique" in a.info.text()
    a.arreter()


def test_cellules(app, p):
    a = AnimationCellules()
    a.c_T.regler(150.0)
    a.c_M.regler(10.0)
    et = dc.etats_couches(np.full(len(a.eps), 150.0), np.full(len(a.eps), 10.0), a.rho_rel(), p)
    np.testing.assert_array_equal(a.sig, dc.squelette(a.eps, et)[0])
    r = dc.reperes_squelette(et)
    assert (a.ey, a.e1, a.eD) == (r["ey"][0], r["e1"][0], r["eD"][0]) and a.ey < a.e1 < a.eD
    vus = []
    for e in (0.5 * a.ey, 0.5 * (a.ey + a.e1), 0.5 * (a.e1 + a.eD)):
        a.c_eps.regler(e)
        vus.append(a.dernier["phase"])
        assert a.dernier["sigma_MPa"] == float(dc.squelette([a.c_eps.valeur()], dc.etats_couches(
            [150.0], [10.0], a.rho_rel(), p))[0][0])
    assert vus == ["elastique", "effondrement", "densification"]
    # dessin : la déformation moyenne des rangées est celle du curseur
    for e in (0.01, 0.2, 0.35, 0.6):
        assert np.mean(a._deformations_rangees(e, 9)) == pytest.approx(e, abs=0.5 * (a.e1 - a.ey) / 9 + 1e-12)
    a.b_animer.click()
    for _ in range(4):
        a._tic()
    assert a.c_eps.valeur() == pytest.approx(0.01, abs=0.003)
    a.arreter()


def test_ouverture(app):
    a = AnimationOuverture()
    a.curseurs["t_maintien_min"].regler(5.0)
    a.calculer()
    e = a.essai()
    cfg = moteurs.configuration()
    et = dc.etat_ouverture(e, cfg)
    oc = dc.ouverture_complete(e, et, cfg)
    assert a.oc["epaisseur_apres_mm"] == oc["epaisseur_apres_mm"] == moteurs.prediction(e)["e_apres_mm"]
    np.testing.assert_array_equal(a.c_suivi.yData, oc["suivi_delta_mm"])
    assert list(a.parts["maintien_min"]) == list(MAINTIENS_MIN)
    assert np.all(np.diff(a.parts["instantane_mm"]) < 0)          # le maintien réduit la part instantanée
    a.temps.setValue(0)
    assert a.dernier["epaisseur_mm"] == pytest.approx(e.e0_mm - et["u_bois_mm"])
    a.temps.setValue(a.temps.maximum())
    assert a.dernier["delta_mm"] == oc["suivi_delta_mm"][-1]
    a.arreter()


def test_page_et_schema(app):
    from densif_app.fenetre import FenetrePrincipale
    f = FenetrePrincipale()
    attendu = {"tg": AnimationTransitionVitreuse, "conduction": AnimationThermique, "echappement": AnimationSechage,
               "elastique": AnimationModulesParoi, "densification": AnimationCellules, "serie": AnimationCouchesSerie,
               "mecanosorption": AnimationViscosite, "parts": AnimationOuverture}
    for bloc, cls in attendu.items():
        f.pages["schema"].choisir(bloc)
        assert f.pages["schema"].b_animation.isEnabled(), bloc
        f.pages["schema"].b_animation.click()
        assert f.pile.currentWidget() is f.pages["animations"]
        assert isinstance(f.pages["animations"].pile.currentWidget(), cls), bloc
    f.pages["schema"].choisir("entrees")
    assert not f.pages["schema"].b_animation.isEnabled()
    f.close()


def test_page_seule(app):
    pa = PageAnimations()
    for i in range(len(ANIMATIONS)):
        pa.montrer(i)
        assert isinstance(pa.pile.currentWidget(), ANIMATIONS[i])
    assert pa.montrer_bloc("ouverture") and not pa.montrer_bloc("entrees")
    pa.fermer()
