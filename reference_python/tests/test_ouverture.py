"""E5–E9 : épaisseur après ouverture et courbes d'ouverture (remontée, suivi à 200 N)."""
import copy

import numpy as np

from densif5.calibration import ouverture
from densif5.configuration import charger_tout
from densif5.donnees.chargement import charger_essais


def _pieces():
    C = charger_tout()
    E = [e for e in charger_essais(C, journal=lambda *a: None) if e.phase == "A" and e.courbe is not None]
    return C, E


def test_lambda_nul_donne_epaisseur_minimale():
    C, E = _pieces()
    e = E[0]
    s = ouverture.etat_ouverture_complet(e, C)
    o = ouverture.ouverture_complete(e, s, C, 0.0)
    assert abs(o["epaisseur_apres_mm"] - (e.e0_mm - s["u_bois_mm"])) < 1e-12
    assert 0.0 < s["r_ouv"] <= 1.0


def test_maintien_reduit_la_recouvrance():
    C, E = _pieces()
    e = next(x for x in E if x.t_maintien_min == 0)
    e10 = copy.copy(e); e10.t_maintien_min = 10.0
    o0 = ouverture.ouverture_complete(e, ouverture.etat_ouverture_complet(e, C), C, 0.45)
    o1 = ouverture.ouverture_complete(e10, ouverture.etat_ouverture_complet(e10, C), C, 0.45)
    assert o1["R_mm"] < 0.5 * o0["R_mm"]
    assert o1["epaisseur_apres_mm"] < o0["epaisseur_apres_mm"]


def test_courbes_coherentes():
    """Remontée : force décroissante de F_ouv à 200 N ; suivi : recouvrance croissante, bornée par R."""
    C, E = _pieces()
    e = next(x for x in E if x.t_maintien_min == 0)
    s = ouverture.etat_ouverture_complet(e, C)
    o = ouverture.ouverture_complete(e, s, C, 0.45)
    F = o["remontee_F_N"]
    assert np.all(np.diff(F) < 0) and abs(F[-1] - 200.0) < 1e-6
    assert abs(F[0] - s["sigma_ouv_MPa"] * e.aire0_mm2) < 1e-6
    D = o["suivi_delta_mm"]
    assert np.all(np.diff(D) >= -1e-12) and D[-1] <= o["R_mm"] + 1e-12
    assert abs(D[0] - o["instantane_mm"]) < 1e-12


def test_calibration_lambda_forme_fermee():
    C, E = _pieces()
    lignes = [{"essai": copy.copy(e)} for e in E[:4]]
    lam = 0.3
    for l in lignes:   # mesures synthétiques exactes
        s = ouverture.etat_ouverture_complet(l["essai"], C)
        l["essai"].e_apres_mm = ouverture.ouverture_complete(l["essai"], s, C, lam)["epaisseur_apres_mm"]
    assert abs(ouverture.calibrer(lignes, C)["lambda"] - lam) < 1e-9


def test_constantes_ouverture_mesurees():
    """φ, τ, β, p mesurés sur les courbes d'ouverture : dans les plages physiques."""
    C, E = _pieces()
    k = ouverture.calibrer_complete([{"essai": e} for e in E])
    assert k["n"] >= 10
    assert 0.4 < k["phi"] < 0.8 and 2.0 < k["tau"] < 20.0 and 0.4 < k["beta"] < 1.2 and 1.0 <= k["p"] < 2.0
