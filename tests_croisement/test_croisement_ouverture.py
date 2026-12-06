"""Ouverture : état à l'ouverture, courbes prévues (remontée, suivi, épaisseur après) et recouvrance couche par
couche (E11), pour les 54 pièces de la phase A ; ouverture simulée du modèle à deux branches (option E5).
Tolérance : épaisseurs ≤ 1e-3 mm (PLAN.md, « courbe complète ») ; écart obtenu de l'ordre de l'arrondi."""
import numpy as np
import pytest

import densif_core as dc
from densif5.calibration import ouverture as ov
from densif5.resolution import integrateur as ig

from outils_croisement import proche, variante
from test_croisement_pieces import CONFIG, PHASE_A

TOL_EP_MM = 1e-3


@pytest.mark.parametrize("e", PHASE_A, ids=lambda e: e.code)
def test_ouverture_piece(e):
    ref = ov.etat_ouverture_complet(e, CONFIG)
    res = dc.etat_ouverture(e, CONFIG)
    for k in ("u_bois_mm", "r_ouv", "sigma_ouv_MPa", "sigma_max_MPa"):
        assert res[k] == pytest.approx(ref[k], rel=1e-9, abs=1e-12), k
    for k in ("h0_eps_mm", "M_couches", "T_couches", "h0_mm", "eps_couches"):
        proche(res[k], ref[k], atol=1e-12)
    lam = ov.valeur(CONFIG["materiau"], ov.CHEMIN_LAMBDA)
    c_ref = ov.ouverture_complete(e, ref, CONFIG, lam)
    c = dc.ouverture_complete(e, res, CONFIG)
    assert abs(c["epaisseur_apres_mm"] - c_ref["epaisseur_apres_mm"]) <= TOL_EP_MM
    for k, v in c_ref.items():
        proche(c[k], v, atol=1e-9)
    # même fonction appliquée à l'état Python : la forme fermée seule, au bit près ou presque
    c2 = dc.ouverture_complete(e, ref, CONFIG, lam)
    for k, v in c_ref.items():
        proche(c2[k], v, rtol=1e-12, atol=1e-12)


@pytest.mark.parametrize("e", PHASE_A[::6], ids=lambda e: e.code)
def test_ouverture_couches(e):
    ref = ig.simuler_charge(e, CONFIG, avec_maintien=True, avec_ouverture=True).ouverture
    res = dc.simuler_charge(e, CONFIG, avec_maintien=True, avec_ouverture=True)["ouverture"]
    assert abs(res["epaisseur_apres_mm"] - ref["epaisseur_apres_mm"]) <= 1e-9
    for k, v in ref.items():
        proche(res[k], v, atol=1e-12)


@pytest.mark.parametrize("forme", ["aucune", "M"])
def test_ouverture_formes_humidite(forme):
    c = variante(CONFIG)
    c["materiau"]["solide_cellulaire"]["recouvrance_humidite"]["forme"] = forme
    e = PHASE_A[4]
    ref = ig.simuler_charge(e, c, avec_maintien=True, avec_ouverture=True).ouverture
    res = dc.simuler_charge(e, c, avec_maintien=True, avec_ouverture=True)["ouverture"]
    for k, v in ref.items():
        proche(res[k], v, atol=1e-12)
    s = ov.etat_ouverture_complet(e, c)
    lam = ov.valeur(c["materiau"], ov.CHEMIN_LAMBDA)
    proche(dc.ouverture_complete(e, s, c)["epaisseur_apres_mm"],
           ov.ouverture_complete(e, s, c, lam)["epaisseur_apres_mm"], rtol=1e-12)


@pytest.mark.parametrize("e", [PHASE_A[1], PHASE_A[3]], ids=lambda e: e.code)
def test_ouverture_deux_branches(e):
    c = variante(CONFIG, {"contacts_elastiques": True}, {"solide_cellulaire.temps_fixation_s": 20.0})
    ref = ig.simuler_charge(e, c, n=30, avec_maintien=True, avec_ouverture=True).ouverture
    res = dc.simuler_charge(e, c, n=30, avec_maintien=True, avec_ouverture=True)["ouverture"]
    assert len(res["force_N"]) == len(ref["force_N"]) > 0
    assert abs(res["epaisseur_finale_mm"] - ref["epaisseur_finale_mm"]) <= TOL_EP_MM
    for k, v in ref.items():
        proche(res[k], v, rtol=1e-9, atol=1e-9)
