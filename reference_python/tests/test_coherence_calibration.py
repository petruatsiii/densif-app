"""Loi de paroi en place et calibration : cas limites, et identification sur des données synthétiques."""
import copy

import numpy as np
import pytest

from densif5.calibration import identification as idf
from densif5.materiau import paroi


def test_loi_en_place_exponentielle_quand_r_vaut_1(config):
    """r = 1 (valeur retenue) : Es = Es_v exp(s (T* - T*_ref)), à T* = T*_ref on retrouve Es_v."""
    m, mod = config["materiau"], config["modele"]
    from densif5.configuration import valeur
    from densif5.materiau import tg
    Tg = float(tg.kwei(tg.fraction_eau(9.0), valeur(m, "paroi_en_place.Tg_sec_C"), valeur(m, "eau.Tg_C"),
                       valeur(m, "paroi_en_place.k_lignine_en_place"), valeur(m, "tg_lignine.q")))
    T = Tg + valeur(m, "paroi_en_place.T_star_ref_C")
    assert paroi.module_paroi_en_place(T, 9.0, m, mod) == pytest.approx(valeur(m, "paroi_en_place.Es_v_MPa"), rel=1e-6)
    a, b = paroi.module_paroi_en_place([40.0, 50.0], 9.0, m, mod)
    assert b / a == pytest.approx(np.exp(10 * paroi.pente_vitreuse_en_place(m)), rel=1e-4)   # queue de la transition (s_r) : < 1e-5


def test_plancher_caoutchoutique(config):
    """r < 1 : très au-dessus de Tg, Es tend vers r Es_g (rigidité résiduelle)."""
    m = copy.deepcopy(config["materiau"])
    m["paroi_en_place"]["r"]["valeur"] = 0.3
    m["paroi_en_place"]["pente_vitreuse_par_C"]["valeur"] = 0.0
    if "ramollissement_vitreux_par_C" in m["paroi_en_place"]:      # E4f : pente vitreuse calibrée
        m["paroi_en_place"]["ramollissement_vitreux_par_C"]["valeur"] = 0.0
    E_haut = paroi.module_paroi_en_place(400.0, 15.0, m, config["modele"])
    assert E_haut == pytest.approx(0.3 * m["paroi_en_place"]["Es_v_MPa"]["valeur"], rel=1e-3)


def _pieces_synthetiques(config, params):
    """Pièces fictives couvrant le domaine (états froids, chauds, secs, humides), mesures = modèle exact."""
    out = []
    for i, (M, T0, Tf) in enumerate([(9, 20, 50), (9, 30, 70), (10, 95, 105), (11, 98, 118), (17, 95, 105), (18, 99, 117)]):
        p = idf.PieceThermique(f"S{i}", "synthétique", ("S", 0), M, 0.245, np.full(20, float(T0)),
                               np.full(5, float(Tf)), 1.0, 1.0)
        p.E_mes, p.s_mes = idf.predire(p, params, config)
        out.append(p)
    return out


def test_identification_retrouve_les_parametres(config):
    """Sur des données synthétiques sans bruit, la calibration retrouve Es_v et κ à 0.1 % près."""
    vrais = {"Es_v_MPa": 18000.0, "kappa": 0.031}
    cfg = copy.deepcopy(config)
    pieces = _pieces_synthetiques(cfg, vrais)
    cfg["materiau"]["paroi_en_place"]["Es_v_MPa"]["valeur"] = 9000.0
    cfg["materiau"]["solide_cellulaire"]["kappa"]["valeur"] = 0.02
    res = idf.calibrer(pieces, cfg)
    for k, v in vrais.items():
        assert res["params"][k] == pytest.approx(v, rel=1e-3)
    assert res["rms_log10"] < 1e-6


@pytest.mark.lent
def test_validation_pieces_jamais_vues(exploration, config):
    """Méthode E2b (indicateurs E_app et σ_pl, prédicteur simplifié) : calibrée sur les 18 pièces de
    calibration, elle prévoit les 45 autres avec RMS log10 σ_pl ≤ 0.15, E_app ≤ 0.25, biais ≤ 0.08.
    Depuis E4, le test calibre lui-même (Es_v, κ) : la configuration contient les valeurs du modèle complet
    (viscosité, séchage), qui ne sont pas celles de ce prédicteur simplifié."""
    from densif5.calibration import decoupage
    cal_l, val_l = decoupage.reference(exploration["lignes"], config["projet"])
    assert len(cal_l) == 18 and len(val_l) == 45
    params = idf.calibrer(idf.preparer(cal_l, config), config)["params"]
    ev = idf.evaluer(idf.preparer(val_l, config), params, config)
    assert ev["rms_log_s"] <= 0.15 and ev["rms_log_E"] <= 0.25
    assert abs(ev["biais_log_s"]) <= 0.08 and abs(ev["biais_log_E"]) <= 0.08