"""Comportement d'une pièce simulée : cohérence physique des sorties."""
import numpy as np

from densif6.resolution import simulation as sim
from densif6.resolution.simulation import config_avec


def _piece(essais, code="C7a.1"):
    return [x for x in essais if x.code == code][0]


def test_charge_monotone_et_bornes(config, essais):
    e = _piece(essais)
    r = sim.simuler(e, config)
    eps, s = r.charge
    assert np.all(np.diff(s[eps > 0.01]) > -1e-3)            # la contrainte croît pendant la charge
    assert 0.5 < eps[-1] < 0.62                              # course visée 60 % moins la presse
    o = r.ouverture(e.aire0_mm2)
    assert o["e_min_mm"] < o["e_apres_mm"] <= e.e0_mm + 1e-6  # la pièce reprend, sans dépasser e0
    assert 0 <= o["r_ouv"] <= 1


def test_eau_ne_fait_que_sortir_et_coeur_garde_son_eau(config, essais):
    e = _piece(essais, "D8a.2")
    r = sim.simuler(e, config)
    M = r.M
    M_init = M[0]                                             # profil reconstruit depuis les pesées (v6.1)
    assert M.max() <= M_init.max() + 1e-6                     # l'eau ne fait que sortir (ou se redistribuer)
    jc = [j for j, s_ in enumerate(r.segments) if s_["type"] == "charge"][-1]
    mid = len(r.z0_mm) // 2
    assert r.fin["M"][jc][mid] > 0.6 * M_init[mid]           # cœur encore humide en fin de charge


def test_fixation_reduit_la_recouvrance(config, essais):
    e = _piece(essais)
    lent = sim.simuler(e, config_avec(config, {"memoire.tau_fixation_vapeur_180C_s": 5000.0}))
    rapide = sim.simuler(e, config_avec(config, {"memoire.tau_fixation_vapeur_180C_s": 5.0}))
    assert rapide.epaisseur_apres_mm < lent.epaisseur_apres_mm


def test_plateaux_chauds_ramollissent(config, essais):
    e = _piece(essais)
    import copy
    e2 = copy.copy(e)
    e2.T_plateaux_C = e.T_plateaux_C + 40.0
    s1 = sim.simuler(e, config, segments=sim.protocole_standard(e, config["projet"])[:2]).charge
    s2 = sim.simuler(e2, config, segments=sim.protocole_standard(e2, config["projet"])[:2]).charge
    assert np.interp(0.3, *s2) < np.interp(0.3, *s1)
