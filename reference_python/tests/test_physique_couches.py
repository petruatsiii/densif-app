"""Couches en série, presse en série et intégrateur couplé (E3)."""
import copy

import numpy as np
import pytest

from densif5.mecanique import couches_serie, loi_couche


def _etats(config, T):
    m = config["materiau"]
    return loi_couche.etats_couches(np.asarray(T, float), 10.0, 0.245, m, config["modele"])


@pytest.mark.parametrize("loi", ["gibson_ashby", "additive"])
def test_inversion_de_la_loi(config, loi):
    """ε_i(σ) puis σ(ε_i) redonne σ, sur toutes les branches, pour les deux lois de densification."""
    import copy
    cfg = copy.deepcopy(config)
    cfg["modele"]["densification"] = loi
    cfg["modele"]["gonflement_paroi"] = False        # la loi d'une couche isolée (etat) n'a pas le gonflement
    cfg["materiau"]["solide_cellulaire"]["ramollissement_densification"]["valeur"] = 0.0   # ni χ_D (E13)
    pp = cfg["materiau"]["paroi_en_place"]                                               # ni le module élastique propre (E14)
    pp["ramollissement_vitreux_elastique_par_C"]["valeur"] = None
    pp["pente_transition_elastique_par_C"]["valeur"] = None
    pp["module_effondre"] = "elastique"
    m = cfg["materiau"]
    T = np.linspace(20, 170, 7)
    et = _etats(cfg, T)
    for s in (0.05, 0.8, 2.0, 5.0, 12.0):
        eps = couches_serie.deformations(s, et)
        for i, Ti in enumerate(T):
            e1 = loi_couche.etat(Ti, 10.0, 0.245, m, cfg["modele"])
            assert float(loi_couche.contrainte(eps[i], e1, m, loi)) == pytest.approx(s, rel=1e-6)


def test_loi_additive_sans_saut_de_pente(config):
    """E3b : la loi additive a une pente continue après l'effondrement (pas de coude en ε1) et
    rejoint l'asymptote de Gibson-Ashby (même ε_D)."""
    m = config["materiau"]
    e = loi_couche.etat(120.0, 10.0, 0.245, m, config["modele"])
    from densif5.mecanique import densification
    e1 = float(densification.eps_1(e.rho_rel, m))
    eps = np.linspace(e.sigma_c_MPa / e.E_MPa * 1.05, e.eps_D - 0.02, 4000)
    assert np.all(np.diff(loi_couche.contrainte(eps, e, m, "additive")) > 0)

    def saut(loi):          # pente juste après ε1 / pente juste avant
        h = 1e-4
        p = lambda a, b: float(loi_couche.contrainte(b, e, m, loi) - loi_couche.contrainte(a, e, m, loi)) / (b - a)
        return p(e1 + h, e1 + 2 * h) / p(e1 - 2 * h, e1 - h)
    assert saut("additive") == pytest.approx(1.0, abs=0.01)
    assert saut("gibson_ashby") > 3.0          # le coude de l'ancienne loi
    ga = loi_couche.contrainte(e.eps_D - 1e-3, e, m, "gibson_ashby")
    # même asymptote, au facteur (ε_D − ε_y)/ε_D et au plateau près (quelques %)
    assert float(loi_couche.contrainte(e.eps_D - 1e-3, e, m, "additive")) == pytest.approx(float(ga), rel=0.08)


def test_couches_identiques_egalent_une_couche(config):
    """Température uniforme, sans presse : toutes les couches ont la même ε, égale à u/e0."""
    et = _etats(config, np.full(30, 60.0))
    h0 = np.full(30, 20.0 / 30)
    s, eps = couches_serie.contrainte_pour_course(9.0, h0, et, 2500.0, None)
    assert np.allclose(eps, 9.0 / 20.0, atol=1e-6)


def test_partage_course_bois_presse(config):
    """u = Σ h0 ε + σ A / k (la presse en série prend sa part de la course)."""
    et = _etats(config, np.linspace(30, 150, 40))
    h0 = np.full(40, 0.5)
    s, eps = couches_serie.contrainte_pour_course(10.0, h0, et, 2500.0, 100000.0)
    assert np.dot(h0, eps) + s * 2500.0 / 100000.0 == pytest.approx(10.0, abs=1e-6)


def test_couches_chaudes_cedent_d_abord(config):
    et = _etats(config, np.array([30.0, 160.0]))
    eps = couches_serie.deformations(2.0, et)
    assert eps[1] > eps[0]


def test_symetrie_mecanique(config, essais):
    """Test de symétrie : sans mise en place (conditions thermiques symétriques), le profil de
    déformation des couches est symétrique."""
    from densif5.resolution import integrateur
    cfg = copy.deepcopy(config)
    cfg["projet"]["protocole"]["mise_en_place_s"] = 0.0
    e = next(x for x in essais if x.code == "C1a.2")
    r = integrateur.simuler_charge(e, cfg)
    for i in (len(r.t_s) // 3, -1):
        assert np.max(np.abs(r.eps_couches[i] - r.eps_couches[i][::-1])) < 1e-6


def test_integrateur_charge_complete(config, essais):
    from densif5.resolution import integrateur
    e = next(x for x in essais if x.code == "D8a.2")
    r = integrateur.simuler_charge(e, config)
    assert r.course_mm[-1] == pytest.approx(0.6 * e.e0_mm, rel=1e-6)
    assert np.all(np.diff(r.sigma_MPa) > -1e-3 * r.sigma_MPa.max())      # quasi monotone
    assert np.all(r.eps_couches[-1] < 1.0 - config["materiau"]["solide_cellulaire"]["alpha_densification"]["valeur"] * 0.2)


@pytest.mark.lent
def test_ajustement_courbes(exploration, config):
    """E4b : les paramètres sont calibrés sur toutes les pièces à 20 mm/min ; ce test vérifie l'AJUSTEMENT
    (RMS log10 ≤ 0.11, biais ≤ 0.05) et la forme (partie élastique cohérente, plateau sans courbure excessive).
    L'erreur de PRÉDICTION se mesure par validation croisée (python main.py valider : 0.082 en phase A)."""
    from densif5.calibration import courbes, decoupage
    cal_l, _ = decoupage.decouper(exploration["lignes"], config["projet"])
    ev = courbes.evaluer(cal_l, config, {})
    assert ev["rms_log_moyen"] <= 0.11 and abs(ev["biais_log_moyen"]) <= 0.05
    f = ev["forme"]
    assert abs(f["E_app"]["biais"]) <= 0.08, f"module apparent biaisé : {f['E_app']['biais']:+.3f} log10"
    assert abs(f["sigma_y"]["biais"]) <= 0.08, f"limite élastique biaisée : {f['sigma_y']['biais']:+.3f} log10"
    assert abs(f["pente_rel"]["biais"]) <= 0.5, f"pente du plateau biaisée : {f['pente_rel']['biais']:+.2f}"