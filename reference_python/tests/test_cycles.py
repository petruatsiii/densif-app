"""E12 : protocoles libres (paliers, décharge, recharge)."""
import numpy as np
import pytest

from densif5.calibration import ouverture
from densif5.configuration import charger_tout
from densif5.donnees.chargement import charger_essais
from densif5.resolution import cycles, integrateur

FIN = [{"type": "decharge", "force_N": 200}, {"type": "maintien_force", "duree_s": 60}, {"type": "sortie", "delai_s": 10}]


def _piece(H="H0", tm=0.0, T=170.0):
    C = charger_tout()
    E = [e for e in charger_essais(C, journal=lambda *a: None) if e.phase == "A" and e.courbe is not None]
    return C, next(e for e in E if e.H == H and e.t_maintien_min == tm and e.T_plateaux_C == T)


def test_protocole_standard_redonne_l_essai():
    """Charge + maintien + ouverture standard = intégrateur (au bit près) + ouverture E11."""
    C, e = _piece("H2", 5.0, 130.0)
    r = integrateur.simuler_charge(e, C, avec_maintien=True)
    R = cycles.simuler(e, C, cycles.protocole_standard(e))
    s, seg = np.array(R.sigma_MPa), np.array(R.segment)
    assert np.max(np.abs(s[seg == 0] - r.sigma_MPa)) < 1e-9
    assert np.max(np.abs(s[seg == 1] - r.sigma_maintien_MPa)) < 1e-9
    st = ouverture.etat_ouverture_complet(e, C)
    o = ouverture.ouverture_complete(e, st, C, ouverture.valeur(C["materiau"], ouverture.CHEMIN_LAMBDA))
    # seul écart : le fluage des couches pendant le suivi à 200 N (négligeable), absent du calcul E11
    assert abs(R.epaisseur_finale_mm - o["epaisseur_apres_mm"]) < 0.01


def test_paliers_courts_tendent_vers_le_continu():
    C, e = _piece()
    cont = cycles.simuler(e, C, [{"type": "charge", "taux": 0.6}, {"type": "maintien", "duree_s": 60}] + FIN)
    pal = cycles.simuler(e, C, [{"type": "charge", "taux": 0.3}, {"type": "maintien", "duree_s": 0.2},
                                {"type": "charge", "taux": 0.6}, {"type": "maintien", "duree_s": 59.8}] + FIN)
    assert abs(max(pal.sigma_MPa) / max(cont.sigma_MPa) - 1.0) < 0.02
    assert abs(pal.epaisseur_finale_mm - cont.epaisseur_finale_mm) < 0.05


def test_un_palier_long_relaxe_et_rechauffe():
    C, e = _piece()
    cont = cycles.simuler(e, C, [{"type": "charge", "taux": 0.6}] + FIN)
    pal = cycles.simuler(e, C, [{"type": "charge", "taux": 0.3}, {"type": "maintien", "duree_s": 120},
                                {"type": "charge", "taux": 0.6}] + FIN)
    assert max(pal.sigma_MPa) < max(cont.sigma_MPa)            # pièce plus chaude : plus molle


def test_recharge_referme_la_recouvrance():
    C, e = _piece()
    seg = [{"type": "charge", "taux": 0.6}, {"type": "decharge", "force_N": 200},
           {"type": "maintien_force", "duree_s": 20}, {"type": "charge", "taux": 0.62}]
    R = cycles.simuler(e, C, seg)
    s, seg_i, ec = np.array(R.sigma_MPa), np.array(R.segment), np.array(R.ecrasement_mm)
    i_dech = np.where(seg_i == 1)[0]
    assert ec[i_dech[-1]] < ec[i_dech[0] - 1] - 1.0           # la pièce a repris de l'épaisseur
    i_rech = np.where(seg_i == 3)[0]
    assert ec[i_rech[-1]] > ec[i_dech[0] - 1]                  # recharge : de nouveau plus écrasée qu'avant
    assert np.all(np.diff(s[i_rech]) > -1e-6) or s[i_rech[-1]] > s[i_dech[0] - 1] * 0.9


def test_decharge_partielle_rend_moins():
    C, e = _piece()
    base = [{"type": "charge", "taux": 0.6}]
    R0 = cycles.simuler(e, C, base)
    F = 0.5 * R0.sigma_MPa[-1] * e.aire0_mm2
    part = cycles.simuler(e, C, base + [{"type": "decharge", "force_N": F}, {"type": "maintien_force", "duree_s": 30}])
    tot = cycles.simuler(e, C, base + [{"type": "decharge", "force_N": 200}, {"type": "maintien_force", "duree_s": 30}])
    assert part.ecrasement_mm[-1] > tot.ecrasement_mm[-1]


def test_segments_invalides():
    with pytest.raises(ValueError):
        cycles.lire_segments([{"type": "charge"}])
    with pytest.raises(ValueError):
        cycles.lire_segments([{"type": "sortie"}, {"type": "charge", "taux": 0.5}])


def test_protocole_standard_reconnu():
    C, e = _piece("H2", 5.0, 130.0)
    assert cycles.est_standard(cycles.protocole_standard(e))
    assert not cycles.est_standard([{"type": "charge", "taux": 0.3}, {"type": "maintien", "duree_s": 60},
                                    {"type": "charge", "taux": 0.6}] + FIN)


def test_maintien_zero_dure_une_seconde():
    """E14b : un maintien « 0 min » est une ouverture après ≈ 1 s (comme calibration/ouverture.py), pas immédiate."""
    from types import SimpleNamespace
    e = SimpleNamespace(taux_compression=0.6, v_mm_min=20.0, t_maintien_min=0.0)
    seg = cycles.protocole_standard(e)
    assert [s["type"] for s in seg] == ["charge", "maintien", "decharge", "maintien_force", "sortie"]
    assert seg[1]["duree_s"] == 1.0 and cycles.est_standard(seg)
    e.t_maintien_min = 5.0
    assert cycles.protocole_standard(e)[1]["duree_s"] == 300.0
