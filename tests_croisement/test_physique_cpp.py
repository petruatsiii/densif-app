"""Tests physiques de la référence (reference_python/tests : test_cycles, test_ouverture, test_recouvrance,
test_physique_dimensions, test_mecanosorption) repris sur le moteur C++ seul : mêmes propriétés, mêmes seuils.
Les tests de la référence ne sont pas modifiés ; ceux-ci vérifient que le moteur C++ a la même physique, pas
seulement les mêmes nombres sur les cas croisés."""
import copy
import dataclasses

import numpy as np
import pytest

import densif_core as dc
from densif5.configuration import entree, valeur

from test_croisement_pieces import CONFIG, ESSAIS

FIN = [{"type": "decharge", "force_N": 200}, {"type": "maintien_force", "duree_s": 60}, {"type": "sortie", "delai_s": 10}]
A_COURBE = [e for e in ESSAIS if e.phase == "A" and e.courbe is not None]
LAM = valeur(CONFIG["materiau"], "solide_cellulaire.recouvrance_contacts")


def _piece(H="H0", tm=0.0, T=170.0):
    return next(e for e in A_COURBE if e.H == H and e.t_maintien_min == tm and e.T_plateaux_C == T)


def _eps_bois(r):
    return r["course_bois_mm"] / r["e0_mm"]


# --- cycles (test_cycles.py) ---------------------------------------------------------------------------------------
def test_protocole_standard_redonne_l_essai():
    e = _piece("H2", 5.0, 130.0)
    r = dc.simuler_charge(e, CONFIG, avec_maintien=True)
    R = dc.simuler_cycles(e, CONFIG, dc.protocole_standard(e))
    s, seg = R["sigma_MPa"], R["segment"]
    assert np.max(np.abs(s[seg == 0] - r["sigma_MPa"])) < 1e-9
    assert np.max(np.abs(s[seg == 1] - r["sigma_maintien_MPa"])) < 1e-9
    o = dc.ouverture_complete(e, dc.etat_ouverture(e, CONFIG), CONFIG)
    assert abs(R["epaisseur_finale_mm"] - o["epaisseur_apres_mm"]) < 0.01


def test_paliers_courts_tendent_vers_le_continu():
    e = _piece()
    cont = dc.simuler_cycles(e, CONFIG, [{"type": "charge", "taux": 0.6}, {"type": "maintien", "duree_s": 60}] + FIN)
    pal = dc.simuler_cycles(e, CONFIG, [{"type": "charge", "taux": 0.3}, {"type": "maintien", "duree_s": 0.2},
                                        {"type": "charge", "taux": 0.6}, {"type": "maintien", "duree_s": 59.8}] + FIN)
    assert abs(max(pal["sigma_MPa"]) / max(cont["sigma_MPa"]) - 1.0) < 0.02
    assert abs(pal["epaisseur_finale_mm"] - cont["epaisseur_finale_mm"]) < 0.05


def test_un_palier_long_relaxe_et_rechauffe():
    e = _piece()
    cont = dc.simuler_cycles(e, CONFIG, [{"type": "charge", "taux": 0.6}] + FIN)
    pal = dc.simuler_cycles(e, CONFIG, [{"type": "charge", "taux": 0.3}, {"type": "maintien", "duree_s": 120},
                                        {"type": "charge", "taux": 0.6}] + FIN)
    assert max(pal["sigma_MPa"]) < max(cont["sigma_MPa"])


def test_recharge_referme_la_recouvrance():
    e = _piece()
    R = dc.simuler_cycles(e, CONFIG, [{"type": "charge", "taux": 0.6}, {"type": "decharge", "force_N": 200},
                                      {"type": "maintien_force", "duree_s": 20}, {"type": "charge", "taux": 0.62}])
    s, seg_i, ec = R["sigma_MPa"], R["segment"], R["ecrasement_mm"]
    i_dech = np.where(seg_i == 1)[0]
    assert ec[i_dech[-1]] < ec[i_dech[0] - 1] - 1.0
    i_rech = np.where(seg_i == 3)[0]
    assert ec[i_rech[-1]] > ec[i_dech[0] - 1]
    assert np.all(np.diff(s[i_rech]) > -1e-6) or s[i_rech[-1]] > s[i_dech[0] - 1] * 0.9


def test_decharge_partielle_rend_moins():
    e = _piece()
    base = [{"type": "charge", "taux": 0.6}]
    R0 = dc.simuler_cycles(e, CONFIG, base)
    F = 0.5 * R0["sigma_MPa"][-1] * e.aire0_mm2
    part = dc.simuler_cycles(e, CONFIG, base + [{"type": "decharge", "force_N": F}, {"type": "maintien_force", "duree_s": 30}])
    tot = dc.simuler_cycles(e, CONFIG, base + [{"type": "decharge", "force_N": 200}, {"type": "maintien_force", "duree_s": 30}])
    assert part["ecrasement_mm"][-1] > tot["ecrasement_mm"][-1]


def test_maintien_zero_dure_une_seconde():
    from types import SimpleNamespace
    e = SimpleNamespace(taux_compression=0.6, v_mm_min=20.0, t_maintien_min=0.0, T_plateaux_C=170.0, e0_mm=20.0)
    seg = dc.protocole_standard(e)
    assert [s["type"] for s in seg] == ["charge", "maintien", "decharge", "maintien_force", "sortie"]
    assert seg[1]["duree_s"] == 1.0
    e.t_maintien_min = 5.0
    assert dc.protocole_standard(e)[1]["duree_s"] == 300.0


# --- ouverture (test_ouverture.py) et recouvrance (test_recouvrance.py) ----------------------------------------------
def test_lambda_nul_donne_epaisseur_minimale():
    e = A_COURBE[0]
    s = dc.etat_ouverture(e, CONFIG)
    o = dc.ouverture_complete(e, s, CONFIG, 0.0)
    assert abs(o["epaisseur_apres_mm"] - (e.e0_mm - s["u_bois_mm"])) < 1e-12
    assert 0.0 < s["r_ouv"] <= 1.0


def test_maintien_reduit_la_recouvrance():
    e = next(x for x in A_COURBE if x.t_maintien_min == 0)
    e10 = copy.copy(e); e10.t_maintien_min = 10.0
    o0 = dc.ouverture_complete(e, dc.etat_ouverture(e, CONFIG), CONFIG, 0.45)
    o1 = dc.ouverture_complete(e10, dc.etat_ouverture(e10, CONFIG), CONFIG, 0.45)
    assert o1["R_mm"] < 0.5 * o0["R_mm"]
    assert o1["epaisseur_apres_mm"] < o0["epaisseur_apres_mm"]


def test_courbes_coherentes():
    e = next(x for x in A_COURBE if x.t_maintien_min == 0)
    s = dc.etat_ouverture(e, CONFIG)
    o = dc.ouverture_complete(e, s, CONFIG, 0.45)
    F = o["remontee_F_N"]
    assert np.all(np.diff(F) < 0) and abs(F[-1] - 200.0) < 1e-6
    assert abs(F[0] - s["sigma_ouv_MPa"] * e.aire0_mm2) < 1e-6
    D = o["suivi_delta_mm"]
    assert np.all(np.diff(D) >= -1e-12) and D[-1] <= o["R_mm"] + 1e-12
    assert abs(D[0] - o["instantane_mm"]) < 1e-12


def test_integrateur_redonne_le_post_traitement():
    e = _piece("H2", 5.0)
    o = dc.ouverture_complete(e, dc.etat_ouverture(e, CONFIG), CONFIG)
    r = dc.simuler_charge(e, CONFIG, avec_maintien=True, avec_ouverture=True)["ouverture"]
    assert abs(r["epaisseur_apres_mm"] - o["epaisseur_apres_mm"]) < 1e-6
    assert np.all(r["eps_couches_apres"] <= r["eps_couches_ouverture"] + 1e-12)
    assert np.all(r["rho_couches_apres_kg_m3"] >= e.rho0 - 1e-9)


def test_piece_plus_humide_rend_plus():
    e = _piece("H2", 0.0)
    s = dc.etat_ouverture(e, CONFIG)
    sec = dict(s, M_couches=np.full_like(s["M_couches"], 2.0))
    hum = dict(s, M_couches=np.full_like(s["M_couches"], 15.0))
    o_s, o_h = dc.ouverture_complete(e, sec, CONFIG, 0.46), dc.ouverture_complete(e, hum, CONFIG, 0.46)
    assert o_h["instantane_mm"] > o_s["instantane_mm"] and o_h["R_mm"] - o_h["instantane_mm"] > o_s["R_mm"] - o_s["instantane_mm"]


# --- dimensions (test_physique_dimensions.py) ----------------------------------------------------------------------
def test_temps_echappement_loi_d_echelle():
    D = valeur(CONFIG["materiau"], "hydrique.diffusivite_vapeur_m2_s")
    assert dc.temps_echappement_s(60.0, 60.0, D) == pytest.approx(4.0 * dc.temps_echappement_s(30.0, 30.0, D))


def test_loi_sigma_eps_independante_de_la_section():
    cfg = copy.deepcopy(CONFIG)
    cfg["modele"]["hydrique"] = "constante"
    cfg["projet"]["machine"]["raideur_kN_mm"] = 1e9
    e = next(x for x in ESSAIS if x.code == "C1a.2")
    g = dataclasses.replace(e, L0_mm=2 * e.L0_mm, W0_mm=2 * e.W0_mm)
    r1, r2 = dc.simuler_charge(e, cfg), dc.simuler_charge(g, cfg)
    grille = np.linspace(0.02, 0.5, 25)
    s1 = np.interp(grille, _eps_bois(r1), r1["sigma_MPa"])
    s2 = np.interp(grille, _eps_bois(r2), r2["sigma_MPa"])
    assert np.max(np.abs(np.log(s2 / s1))) < 0.02


def test_sechage_effet_dimension_faible_en_regime_thermique():
    e = next(x for x in ESSAIS if x.code == "D8a.2")
    g = dataclasses.replace(e, L0_mm=2 * e.L0_mm, W0_mm=2 * e.W0_mm)
    r1, r2 = dc.simuler_charge(e, CONFIG), dc.simuler_charge(g, CONFIG)
    grille = np.linspace(0.02, 0.5, 25)
    d = np.log(np.interp(grille, _eps_bois(r2), r2["sigma_MPa"]) / np.interp(grille, _eps_bois(r1), r1["sigma_MPa"]))
    assert np.max(np.abs(d)) < 0.15


# --- mécanosorption (test_mecanosorption.py) ----------------------------------------------------------------------
def _relax(mu):
    cfg = copy.deepcopy(CONFIG)
    entree(cfg["materiau"], "viscosite.mecanosorption")["valeur"] = mu
    e = next(x for x in A_COURBE if x.t_maintien_min >= 10 and x.H == "H2")
    r = dc.simuler_charge(e, cfg, avec_maintien=True)
    return r, np.interp(590.0, r["t_maintien_s"], r["sigma_maintien_MPa"] / r["sigma_MPa"][-1])


def test_mecanosorption():
    r0, x0 = _relax(0.0)
    r1, x1 = _relax(2.0)
    assert x1 < x0 - 0.02                                    # le séchage sous contrainte accélère la relaxation
    g = np.linspace(0.01, 0.5, 30)
    s0, s1 = np.interp(g, _eps_bois(r0), r0["sigma_MPa"]), np.interp(g, _eps_bois(r1), r1["sigma_MPa"])
    assert np.max(np.abs(s1 / s0 - 1)) < 0.03                # chargement presque inchangé
    cfg = copy.deepcopy(CONFIG)
    cfg["materiau"]["viscosite"].pop("mecanosorption")
    e = next(x for x in A_COURBE if x.t_maintien_min >= 10 and x.H == "H2")
    r2 = dc.simuler_charge(e, cfg, avec_maintien=True)
    assert np.allclose(r0["sigma_maintien_MPa"], r2["sigma_maintien_MPa"], rtol=1e-12)
