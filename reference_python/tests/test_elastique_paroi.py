"""E14 : module élastique de la paroi distinct du module qui pilote l'effondrement.

Es_el = Es_v exp(−s_E (T* − T*_ref) − s_rE w ln(1 + e^(T*/w)))   (s_E : pente sous Tg, s_rE : au-dessus)
σ_c = κ E*(Es) inchangé ; après l'effondrement, le module de décharge passe de E*(Es_el) à E*(Es) (parois effondrées).
"""
import copy

import numpy as np

from densif5.configuration import charger_tout
from densif5.mecanique import loi_couche, viscosite


def _etats(C, T, M, **p):
    return loi_couche.etats_couches(np.asarray(T, float), np.asarray(M, float), 0.27, C["materiau"], C["modele"], p)


def _sans_e14(C):
    cfg = copy.deepcopy(C)
    pp = cfg["materiau"]["paroi_en_place"]
    pp["ramollissement_vitreux_elastique_par_C"]["valeur"] = None
    pp["pente_transition_elastique_par_C"]["valeur"] = None
    pp["module_effondre"] = "elastique"
    return cfg


def test_option_desactivee_redonne_un_seul_module():
    C = _sans_e14(charger_tout())
    e = _etats(C, [20, 95, 95], [9, 9, 18])
    e2 = _etats(C, [20, 95, 95], [9, 9, 18], s_E=float(C["materiau"]["paroi_en_place"]["ramollissement_vitreux_par_C"]["valeur"]))
    assert e.E_r is None
    assert np.allclose(e.E, e2.E, rtol=1e-12)


def test_seuil_inchange_par_le_module_elastique():
    C = _sans_e14(charger_tout())
    e0 = _etats(C, [20, 95, 150], [9, 9, 9])
    e1 = _etats(C, [20, 95, 150], [9, 9, 9], s_E=0.0, s_rE=0.07)
    assert np.allclose(e0.sc, e1.sc, rtol=1e-12)          # l'effondrement reste piloté par Es


def test_elastique_peu_sensible_a_T_sous_Tg_sensible_a_l_eau():
    C = charger_tout()
    e = _etats(C, [20, 95, 95], [9, 9, 18])
    assert e.E[1] / e.E[0] > 0.8          # H0 → H1 (sous Tg, même humidité) : mesuré 0.88
    assert e.E[2] / e.E[1] < 0.6          # H1 → H2 (l'eau fait passer Tg) : mesuré 0.43


def test_module_de_decharge_passe_au_module_relaxe():
    C = charger_tout()
    e = _etats(C, [95], [9])
    assert e.E_r is not None and e.E_r[0] < e.E[0]
    assert np.isclose(viscosite.module_decharge(np.zeros(1), e)[0], e.E[0])
    p = np.array([0.4])
    assert np.isclose(viscosite.module_decharge(p, e)[0], e.E_r[0] / 0.6 ** 3, rtol=1e-6)
