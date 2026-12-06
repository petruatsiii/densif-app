"""Pièces complètes : charge + maintien de chaque pièce de la phase A, moteur C++ (densif_core.simuler_charge)
contre integrateur.simuler_charge. Tolérance « courbe complète » (PLAN.md) : max |Δσ| ≤ 0.1 % de σ max par pièce,
épaisseurs ≤ 1e-3 mm. L'ouverture (remontée, suivi, sortie) suit dans test_croisement_ouverture.py (à venir)."""
import numpy as np
import pytest

import densif_core as dc
from densif5.donnees.chargement import charger_essais
from densif5.resolution import integrateur as ig, protocole

from outils_croisement import config_de_reference, proche

CONFIG = config_de_reference()
ESSAIS = charger_essais(CONFIG, journal=lambda *a: None)
PHASE_A = [e for e in ESSAIS if e.phase == "A" and e.utilisable]
TOL_SIGMA = 1e-3      # fraction de σ max
TOL_EP_MM = 1e-3


def test_phase_a_complete():
    assert len(PHASE_A) == 54


@pytest.mark.parametrize("e", PHASE_A, ids=lambda e: e.code)
def test_piece(e):
    ref = ig.simuler_charge(e, CONFIG, avec_maintien=True)
    res = dc.simuler_charge(e, CONFIG, avec_maintien=True)
    smax = float(np.max(ref.sigma_MPa))
    assert len(res["t_s"]) == len(ref.t_s)
    proche(res["t_s"], ref.t_s)
    assert np.max(np.abs(res["sigma_MPa"] - ref.sigma_MPa)) <= TOL_SIGMA * smax
    if ref.sigma_maintien_MPa is not None:
        assert len(res["sigma_maintien_MPa"]) == len(ref.sigma_maintien_MPa)
        assert np.max(np.abs(res["sigma_maintien_MPa"] - ref.sigma_maintien_MPa)) <= TOL_SIGMA * smax
    ep_ref = e.e0_mm - ref.course_bois_mm
    assert np.max(np.abs((e.e0_mm - res["course_bois_mm"]) - ep_ref)) <= TOL_EP_MM
    h_ref = ref.etat_fin["h0_mm"] * (1 - ref.etat_fin["eps"])
    assert np.max(np.abs(res["etat_fin"]["h0_mm"] * (1 - res["etat_fin"]["eps"]) - h_ref)) <= TOL_EP_MM
    # Écart effectivement obtenu : de l'ordre de l'arrondi (bien en deçà de la tolérance)
    assert np.max(np.abs(res["sigma_MPa"] - ref.sigma_MPa)) <= 1e-9 * smax
    proche(res["T_couches"], ref.T_couches, rtol=1e-9, atol=1e-9)
    proche(res["M_couches"], ref.M_couches, rtol=1e-9, atol=1e-9)


@pytest.mark.parametrize("e", PHASE_A[:3], ids=lambda e: e.code)
@pytest.mark.parametrize("avec_maintien", [False, True])
def test_phases(e, avec_maintien):
    ref = protocole.phases(e, CONFIG["projet"], avec_maintien=avec_maintien, mat=CONFIG["materiau"])
    res = dc.phases(e, CONFIG["projet"], CONFIG["materiau"], avec_maintien)
    assert [f["nom"] for f in res] == [f.nom for f in ref]
    for a, b in zip(res, ref):
        for k in ("t_debut_s", "duree_s", "course_debut_mm", "course_fin_mm"):
            assert a[k] == pytest.approx(getattr(b, k), rel=1e-14, abs=1e-14)
        assert a["bas"].U_W_m2K == b.bas.U_W_m2K and a["haut"].U_W_m2K == b.haut.U_W_m2K
        assert a["bas"].T_ext_C == b.bas.T_ext_C


VARIANTES = {
    "moyenne": ({}, {}, None, "moyenne"),
    "sans_viscosite": ({"viscosite": "aucune", "densification": "gibson_ashby"}, {}, None, "couches"),
    "humidite_constante": ({"hydrique": "constante"}, {}, None, "couches"),
    "deux_branches_fixation": ({"contacts_elastiques": True}, {"solide_cellulaire.temps_fixation_s": 20.0}, None,
                               "couches"),
    "pores_retrait_expansion": ({}, {"hydrique.coefficient_biot": 1.0, "hydrique.retrait_par_pct": 0.002,
                                     "solide_cellulaire.expansion_laterale": 0.15}, None, "couches"),
    "mecanosorption_couche": ({"gonflement_paroi": "initiale"}, {}, {"C_visc": 0.06, "kappa": 0.028}, "couches"),
}


@pytest.mark.parametrize("nom", VARIANTES)
def test_variantes_integrateur(nom):
    from outils_croisement import variante
    modele, materiau, params, mode = VARIANTES[nom]
    c = variante(CONFIG, modele, materiau)
    if nom == "mecanosorption_couche":
        c["materiau"]["viscosite"]["mecanosorption_module"] = "couche"
    e = PHASE_A[5]
    ref = ig.simuler_charge(e, c, params, mode=mode, n=30, avec_maintien=True)
    res = dc.simuler_charge(e, c, params, mode=mode, n=30, avec_maintien=True)
    smax = float(np.max(ref.sigma_MPa))
    assert np.max(np.abs(res["sigma_MPa"] - ref.sigma_MPa)) <= 1e-9 * smax
    if ref.sigma_maintien_MPa is not None:
        assert np.max(np.abs(res["sigma_maintien_MPa"] - ref.sigma_maintien_MPa)) <= 1e-9 * smax
    proche(res["T_couches"], ref.T_couches, rtol=1e-9, atol=1e-9)


def test_simulation_reprenable_identique():
    """pas() répété = simuler() (le suivi en temps réel et le pas à pas utilisent pas())."""
    e = next(x for x in PHASE_A if x.t_maintien_min > 0)
    s = dc.Simulation(e, CONFIG, avec_maintien=True)
    phases_vues = set()
    while not s.termine:
        s.pas()
        phases_vues.add(s.phase)
    d = dc.simuler_charge(e, CONFIG, avec_maintien=True)
    r = s.resultat()
    np.testing.assert_array_equal(r["sigma_MPa"], d["sigma_MPa"])
    np.testing.assert_array_equal(r["etat_fin"]["eps"], d["etat_fin"]["eps"])
    assert {"charge", "maintien"} <= phases_vues
    assert s.chronos()["pas"] == d["chronos"]["pas"] > 0
