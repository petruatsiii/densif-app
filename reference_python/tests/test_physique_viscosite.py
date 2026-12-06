"""Viscosité des couches (E4) : élasto-viscoplasticité d'Eyring / Johnson–Cook (mecanique/viscosite.py)."""
import copy

import numpy as np
import pytest

from densif5.configuration import entree
from densif5.hydrique.sechage import facteur_porosite
from densif5.mecanique import loi_couche, viscosite


def _une_couche(config, T=120.0, M=10.0):
    return loi_couche.etats_couches(np.array([T]), M, 0.245, config["materiau"], config["modele"])


def _charge(et, C, v_eps, eps_fin=0.3, dt=0.05, maintien_s=0.0):
    """Une couche, sans presse : déformation imposée à vitesse v_eps, puis maintien. Renvoie (t, ε, σ)."""
    h0 = np.array([1.0])
    eps, ep, s, q = np.zeros(1), np.zeros(1), 0.0, None
    t, out = 0.0, []
    while t < eps_fin / v_eps + maintien_s - 1e-12:
        t += dt
        u = min(v_eps * t, eps_fin)
        s, ep, eps, q = viscosite.pas(u, h0, eps, ep, s, et, 1.0, None, dt, C, q)
        out.append((t, float(eps[0]), s))
    return np.array(out)


def test_limite_sans_viscosite_retrouve_le_squelette(config):
    """C → 0 : la couche suit la loi d'E3b (au décalage élastique près, < 3 % sur le plateau)."""
    et = _une_couche(config)
    o = _charge(et, 1e-3, 1 / 60, eps_fin=0.4)
    e1 = loi_couche.etat(120.0, 10.0, 0.245, config["materiau"], config["modele"])
    loi = config["modele"].get("densification", "gibson_ashby")
    for x in (0.1, 0.2, 0.3):
        s_ref = float(loi_couche.contrainte(x, e1, config["materiau"], loi))
        assert np.interp(x, o[:, 1], o[:, 2]) == pytest.approx(s_ref, rel=0.03)


def test_sensibilite_a_la_vitesse_vaut_C(config):
    """Sur le plateau, log10(σ rapide/σ lent) = C · log10(rapport des vitesses) (Johnson–Cook)."""
    et = _une_couche(config)
    C = 0.08
    lent, rapide = _charge(et, C, 1 / 600, dt=0.5), _charge(et, C, 1 / 6, dt=0.005)
    x = 0.15
    r = np.log10(np.interp(x, rapide[:, 1], rapide[:, 2]) / np.interp(x, lent[:, 1], lent[:, 2]))
    assert r == pytest.approx(np.log10(1 + C * np.log(100) / (1 + C * np.log(0.1))), rel=0.15)


def test_relaxation_logarithmique(config):
    """Maintien à déformation fixée, température fixe : perte ≈ C σ ln(10) par décade de temps."""
    et = _une_couche(config)
    C = 0.08
    o = _charge(et, C, 1 / 60, eps_fin=0.3, dt=0.02, maintien_s=200.0)
    t_fin = 0.3 * 60
    tm, sm = o[:, 0] - t_fin, o[:, 2]
    s0 = sm[np.argmin(np.abs(tm))]
    d = (np.interp(10.0, tm, sm) - np.interp(100.0, tm, sm)) / s0
    assert d == pytest.approx(C * np.log(10), rel=0.25)
    assert np.all(np.diff(sm[tm > 0]) <= 1e-9)          # la contrainte ne remonte jamais


def test_raidissement_ne_cree_pas_de_contrainte(config):
    """Hypoélasticité : à déformation fixée, un état plus raide (séchage, refroidissement) ne fait pas monter σ."""
    chaud, froid = _une_couche(config, T=160.0, M=15.0), _une_couche(config, T=60.0, M=5.0)
    h0 = np.array([1.0])
    eps, ep, s, q = np.zeros(1), np.zeros(1), 0.0, None
    for i in range(300):
        s, ep, eps, q = viscosite.pas(0.3 * (i + 1) / 300, h0, eps, ep, s, chaud, 1.0, None, 0.06, 0.08, q)
    s_av = s
    s, ep, eps, q = viscosite.pas(0.3, h0, eps, ep, s, froid, 1.0, None, 0.06, 0.08, q)
    assert s <= s_av * (1 + 1e-9)


def test_facteur_porosite():
    f = facteur_porosite(np.array([0.0, 0.3, 0.6, 0.75, 0.9]), 0.75)
    assert f[0] == pytest.approx(1.0)
    assert np.all(np.diff(f) <= 0) and f[3] <= 1e-6 * 1.0001


@pytest.mark.lent
def test_validation_maintiens_jamais_vus(exploration, config):
    """Seuils E4 : maintiens des pièces de validation, RMS sur r(t) ≤ 0.05, biais ≤ 0.03."""
    from densif5.calibration import decoupage, maintien
    _, val_l = decoupage.reference(exploration["lignes"], config["projet"])
    ev = maintien.evaluer(val_l, config)
    assert ev["rms_moyen"] <= 0.05 and abs(ev["biais_moyen"]) <= 0.03


def test_effondrement_progressif_voce(config):
    """E4e : β = 0 redonne le seuil net ; β > 0 abaisse le premier seuil à (1 − β) σ_b, qui sature vers σ_b."""
    import copy
    from densif5.mecanique import loi_couche, viscosite
    m = copy.deepcopy(config["materiau"])
    et0 = loi_couche.etats_couches(np.array([120.0]), 10.0, 0.245, m, config["modele"])
    m["solide_cellulaire"]["effondrement_progressif_beta"]["valeur"] = 0.3
    m["solide_cellulaire"]["effondrement_progressif_eps"]["valeur"] = 0.02
    et1 = loi_couche.etats_couches(np.array([120.0]), 10.0, 0.245, m, config["modele"])
    s0, _ = viscosite.limite(np.array([0.0, 0.2]), et0)
    s1, _ = viscosite.limite(np.array([0.0, 0.2]), et1)
    assert s1[0] == pytest.approx(0.7 * s0[0], rel=1e-9)
    assert s1[1] == pytest.approx(s0[1], rel=1e-3)


def test_resistance_de_contact_ralentit_la_chauffe(config, essais):
    """E4e : une résistance plateau-bois abaisse la température de la couche de surface pendant la charge."""
    import copy
    from densif5.resolution import integrateur
    e = next(x for x in essais if x.code == "C1a.1")
    cfg = copy.deepcopy(config)
    r0 = integrateur.simuler_charge(e, cfg)
    cfg["materiau"]["contact"]["resistance_m2K_W"]["valeur"] = 0.003
    r1 = integrateur.simuler_charge(e, cfg)
    assert r1.T_couches[len(r1.t_s) // 2, 0] < r0.T_couches[len(r0.t_s) // 2, 0] - 2.0
