"""E11 : recouvrance couche par couche, pondérée par l'eau liée des couches écrasées à l'ouverture."""
import copy

import numpy as np

from densif5.calibration import ouverture
from densif5.configuration import charger_tout
from densif5.donnees.chargement import charger_essais
from densif5.mecanique import recouvrance
from densif5.resolution import integrateur


def _piece(H="H2", tm=0.0):
    C = charger_tout()
    E = [e for e in charger_essais(C, journal=lambda *a: None) if e.phase == "A" and e.courbe is not None]
    return C, next(e for e in E if e.H == H and e.t_maintien_min == tm)


def test_brique_coupee_redonne_E10():
    reg = {"forme": "aucune"}
    assert recouvrance.facteur([1.0, 2.0], [3.0, 20.0], reg) == 1.0
    assert np.allclose(recouvrance.poids_humidite([0.0, 10.0, 30.0], reg), 1.0)


def test_poids_physiques():
    reg = {"forme": "M_plus_Mc", "M_c_pct": 5.0, "M_ref_pct": 10.0}
    w = recouvrance.poids_humidite([0.0, 10.0, 20.0], reg)
    assert abs(w[1] - 1.0) < 1e-12                      # couche à M_ref : recouvrance de référence (λ)
    assert abs(w[0] - 5.0 / 15.0) < 1e-12               # couche anhydre : rend encore M_c/(M_ref + M_c)
    assert w[2] > w[1] > w[0]                           # plus d'eau liée : plus de recouvrance
    # couches non écrasées : sans poids
    assert abs(recouvrance.facteur([0.0, 1.0], [30.0, 10.0], reg) - 1.0) < 1e-12


def test_integrateur_redonne_le_post_traitement():
    """La décharge couche par couche (intégrateur) redonne exactement l'épaisseur après sortie du calcul global."""
    C, e = _piece("H2", 5.0)
    s = ouverture.etat_ouverture_complet(e, C)
    lam = ouverture.valeur(C["materiau"], ouverture.CHEMIN_LAMBDA)
    o = ouverture.ouverture_complete(e, s, C, lam)
    r = integrateur.simuler_charge(e, C, avec_maintien=True, avec_ouverture=True)
    assert r.ouverture is not None
    assert abs(r.ouverture["epaisseur_apres_mm"] - o["epaisseur_apres_mm"]) < 1e-6
    assert np.all(r.ouverture["eps_couches_apres"] <= r.ouverture["eps_couches_ouverture"] + 1e-12)
    assert np.all(r.ouverture["rho_couches_apres_kg_m3"] >= e.rho0 - 1e-9)


def test_piece_plus_humide_rend_plus():
    C, e = _piece("H2", 0.0)
    s = ouverture.etat_ouverture_complet(e, C)
    k = ouverture.constantes(C)
    sec = dict(s, M_couches=np.full_like(s["M_couches"], 2.0))
    hum = dict(s, M_couches=np.full_like(s["M_couches"], 15.0))
    ri_s, rd_s = ouverture.parts(e, sec, C, 0.46, k)
    ri_h, rd_h = ouverture.parts(e, hum, C, 0.46, k)
    assert ri_h > ri_s and rd_h > rd_s


def test_option_aucune_reproduit_E10():
    C, e = _piece("H0", 10.0)
    C2 = copy.deepcopy(C)
    C2["materiau"]["solide_cellulaire"]["recouvrance_humidite"]["forme"] = "aucune"
    C2["materiau"]["solide_cellulaire"]["exposant_recouvrance_differee_r"]["valeur"] = 1.0
    s = ouverture.etat_ouverture_complet(e, C2)
    k = ouverture.constantes(C2)
    ri, rd = ouverture.parts(e, s, C2, 0.489, k)
    g = ouverture._g_contact(e, s, C2)
    assert abs(ri - 0.489 * s["u_bois_mm"] * k["phi"] * s["r_ouv"] * g) < 1e-12
    assert abs(rd - 0.489 * s["u_bois_mm"] * (1 - k["phi"]) * s["r_ouv"]) < 1e-12
