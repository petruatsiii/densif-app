"""Lois du matériau : valeurs connues, limites, sens de variation."""
import numpy as np

from densif6.physique import parametres as P
from densif6.physique import eau, mobilite, paroi, transition_vitreuse as tv


def test_kwei_sec_et_plastification(p):
    assert abs(tv.tg_lignine_C(0.0, p) - 205.0) < 1e-9            # Tg sèche de la littérature
    assert abs(tv.tg_hemicelluloses_C(0.0, p) - 180.0) < 1e-9
    tg = [tv.tg_lignine_C(m, p) for m in (0.0, 0.05, 0.10, 0.20)]
    assert all(a > b for a, b in zip(tg, tg[1:]))                    # l'eau abaisse la Tg


def test_halpin_tsai_limites():
    assert abs(paroi.halpin_tsai(27200.0, 5000.0, 0.0, 2.0) - 5000.0) < 1e-6
    assert abs(paroi.halpin_tsai(5000.0, 5000.0, 0.4, 2.0) - 5000.0) < 1e-6
    assert paroi.halpin_tsai(27200.0, 5000.0, 0.4, 2.0) > 5000.0


def test_module_paroi_decroit_avec_T_etoile(p):
    E = [paroi.module_paroi(t, t, 20.0 + t, 60.0, p) for t in (-100, -20, 0, 20, 60)]
    assert all(a >= b for a, b in zip(E, E[1:]))
    # très au-dessus de Tg et temps long : module caoutchoutique en place (sans l'option hémicelluloses en place,
    # où la paroi descend sous le rappel du réseau)
    if p[P.I["rH_ratio"]] < 0:
        assert abs(paroi.module_paroi(80.0, 80.0, 180.0, 60.0, p) / paroi.module_paroi_caoutchouc(p) - 1) < 0.02
    else:
        assert paroi.module_paroi(80.0, 80.0, 180.0, 60.0, p) <= paroi.module_paroi_caoutchouc(p)


def test_module_elastique_plus_raide_que_effondrement(p):
    # près de Tg, la réponse rapide (0.6 s) voit une paroi plus raide que l'effondrement lent (60 s)
    assert paroi.module_paroi(5.0, 30.0, 100.0, 0.6, p) > paroi.module_paroi(5.0, 30.0, 100.0, 60.0, p)


def test_seuil_vitreux_lineaire_puis_nul(p):
    s1, s2, s3 = (paroi.seuil_paroi(t, t, p) for t in (-100.0, -50.0, 40.0))
    assert abs(s1 / s2 - 2.0) < 0.05 and s3 < 0.01 * s1


def test_wlf_tg_et_arrhenius(p):
    assert abs(mobilite.tau_mobilite_s(100.0, 0.0, p) - 100.0) < 1e-9      # τ(Tg) = 100 s
    assert mobilite.tau_mobilite_s(120.0, 20.0, p) < 1.0                    # caoutchoutique : rapide
    assert mobilite.tau_mobilite_s(80.0, -20.0, p) > 1e3                    # vitreux : gelé


def test_fixation_plus_rapide_avec_eau_et_chaleur(p):
    assert mobilite.tau_fixation_s(170.0, 0.9, p) < mobilite.tau_fixation_s(130.0, 0.9, p)
    assert mobilite.tau_fixation_s(150.0, 0.9, p) < mobilite.tau_fixation_s(150.0, 0.1, p)


def test_isotherme_inverse():
    for T in (20.0, 60.0, 100.0):
        for h in (0.2, 0.5, 0.8):
            M = float(eau.M_isotherme(h, T))
            assert abs(eau.activite(M, T, eau.TABLE_AW, 100.0) - h) < 2e-3
