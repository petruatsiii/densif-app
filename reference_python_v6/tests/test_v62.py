"""v6.2 : options de la mécanique des cellules (densification, dispersion de ε_D, transition large, hémicelluloses)."""
import copy

import numpy as np

from densif6.physique import cellules as ce
from densif6.physique import paroi as pw
from densif6.physique import parametres as P
from densif6.physique import transition_vitreuse as tv


def _p(config, **mod):
    c = copy.deepcopy(config)
    c["modele"].update(mod)
    return P.construire(c)


def test_densification_gibson_ashby_plateau_plat_puis_contact(config):
    p = _p(config, densification="gibson_ashby", dispersion_densification=False)
    s_c, eD = 2.0, 0.7
    # plateau : contact négligeable avant ε_D (1 − 1/D)
    assert ce.contact(0.1, s_c, eD, p)[0] < 0.02 * s_c
    # au-delà : σ_c + σ_d = (σ_c/D) ε_D/(ε_D − x) (Gibson & Ashby)
    x = 0.6
    assert abs(s_c + ce.contact(x, s_c, eD, p)[0] - s_c / p[P.I["D_dens"]] * eD / (eD - x)) < 0.02 * s_c
    # dérivée cohérente
    h = 1e-6
    d_num = (ce.contact(x + h, s_c, eD, p)[0] - ce.contact(x - h, s_c, eD, p)[0]) / (2 * h)
    assert abs(d_num - ce.contact(x, s_c, eD, p)[1]) < 1e-3 * abs(d_num)


def test_dispersion_densite_locale_avance_le_blocage(config):
    p0 = _p(config, densification="additive", dispersion_densification=False)
    p1 = _p(config, densification="additive", dispersion_densification=True)
    assert ce.contact(0.5, 1.0, 0.7, p1)[0] > ce.contact(0.5, 1.0, 0.7, p0)[0]


def test_transition_large_beta_1_identique_a_debye(config):
    p0 = _p(config, transition_large=False)
    c = copy.deepcopy(config)
    c["modele"]["transition_large"] = True
    c["materiau"]["mobilite"]["exposant_spectre_relaxation"]["valeur"] = 1.0
    p1 = P.construire(c)
    for M, T in ((0.09, 20.0), (0.18, 95.0), (0.09, 130.0)):
        TL, TH = tv.tg_lignine_C(M, p0), tv.tg_hemicelluloses_C(M, p0)
        assert abs(pw.module_paroi(T - TL, T - TH, T, 0.6, p0) - pw.module_paroi(T - TL, T - TH, T, 0.6, p1)) < 1e-6


def test_hemicelluloses_en_place_ramollissent_plus(config):
    """Avec leur propre rapport (0.01), la paroi chaude et humide est plus souple ; la paroi froide et sèche ne change pas."""
    p0 = _p(config, hemicelluloses_ancrees=False)
    p1 = _p(config, hemicelluloses_ancrees=True)
    M, T = 0.18, 95.0
    TL, TH = tv.tg_lignine_C(M, p0), tv.tg_hemicelluloses_C(M, p0)
    assert pw.module_paroi(T - TL, T - TH, T, 60.0, p1) < pw.module_paroi(T - TL, T - TH, T, 60.0, p0)
    M, T = 0.0, 20.0
    TL, TH = tv.tg_lignine_C(M, p0), tv.tg_hemicelluloses_C(M, p0)
    assert np.isclose(pw.module_paroi(T - TL, T - TH, T, 0.6, p1), pw.module_paroi(T - TL, T - TH, T, 0.6, p0), rtol=1e-3)


def test_isotherme_prolongee_leve_la_borne(config):
    assert _p(config, isotherme_prolongee=True)[P.I["T_iso_max"]] >= 200.0
    assert _p(config, isotherme_prolongee=False)[P.I["T_iso_max"]] == 100.0


def test_plage_epaisseur():
    """Épaisseur prévue ± 0.25 mm (variation ventre/côtés d'une pièce)."""
    from densif6.analyse import intervalles as iv
    lo, hi = iv.plage_epaisseur({"epaisseur_mm": {"demi_largeur": 0.25}}, 10.0)
    assert abs(lo - 9.75) < 1e-9 and abs(hi - 10.25) < 1e-9
