"""Validation croisée par réplicat (J3, partie 6) : densif_core.validation (simulations en C++) contre cmd_valider de
la référence (reference_python/main.py).
- Un pli à paramètres fixés (pièces réduites) : courbes, critères de forme, maintiens, λ et M_c, épaisseur après sortie
  et courbes d'ouverture contre courbes.evaluer, maintien.evaluer, ouverture.calibrer et ouverture.evaluer : 1e-9.
- Validation croisée complète (test lent : DENSIF_TESTS_LENTS=1, posé par « python outils/tests.py » sans --rapide) :
  tolérance « calibration » (PLAN.md) contre la validation croisée E14 de la référence
  (references_app/validation_E14/validation_croisee_courbes_E14.json et documentation/JOURNAL_V5.md, E14) :
  RMS log10 de chaque pli à ± 0.002, chaque constante dans l'intervalle à 95 % du pli."""
import json
import os

import numpy as np
import pytest

import densif_core as dc
from densif_core import validation as va
from densif5.calibration import courbes, maintien as mt, ouverture as ov
from densif5.configuration import RACINE, valeur

from test_croisement_pieces import CONFIG

LIGNES = va.lignes_essais(CONFIG)
A = [l for l in LIGNES if l["phase"] == "A" and l["v_mm_min"] == 20.0]
NOMS = CONFIG["projet"]["calibration_courbes"]["parametres"]


def test_paquet():
    """densif_core est un paquet : extension _noyau réexportée, sous-module validation."""
    assert dc.Calibration is dc._noyau.Calibration
    assert callable(dc.simuler_charge) and callable(va.valider)


def test_plis_comme_decoupage():
    from densif5.calibration import decoupage
    ref = decoupage.plis_replicats(LIGNES, CONFIG["projet"])
    assert [n for n, _, _ in ref][:3] == ["réplicat 1", "réplicat 2", "réplicat 3"]
    for _, cal_l, test_l in ref[:3]:
        assert len(cal_l) == 36 and len(test_l) == 18


@pytest.fixture(scope="module")
def pli():
    cal_l, test_l = A[0:54:5], A[2:54:7]
    params = {k: 1.03 * valeur(CONFIG["materiau"], courbes.CHEMINS[k]) for k in NOMS
              if not courbes._est_fige(CONFIG["materiau"], courbes.CHEMINS[k])}
    ev = va.evaluer_pli(CONFIG, cal_l, test_l, params, "essai", toutes_lignes=LIGNES)
    return cal_l, test_l, params, ev


def test_pli_courbes(pli):
    _, test_l, params, ev = pli
    ref = courbes.evaluer(test_l, CONFIG, params)
    assert [o["code"] for o in ev["lignes"]] == [o["code"] for o in ref["lignes"]]
    for a, b in zip(ev["lignes"], ref["lignes"]):
        assert a["rms_log"] == pytest.approx(b["rms_log"], rel=1e-9, abs=1e-12)
        assert a["biais_log"] == pytest.approx(b["biais_log"], rel=1e-9, abs=1e-12)
        for k, v in b["forme"].items():
            assert a["forme"][k] == pytest.approx(v, rel=1e-9, abs=1e-12, nan_ok=True)
    assert ev["rms_log_moyen"] == pytest.approx(ref["rms_log_moyen"], rel=1e-9)
    for k, v in ref["forme"].items():
        assert ev["forme"][k]["rms"] == pytest.approx(v["rms"], rel=1e-9, abs=1e-12)
        assert ev["forme"][k]["n"] == v["n"]


def test_pli_maintiens(pli):
    _, test_l, params, ev = pli
    ref = mt.evaluer(test_l, courbes._cfg_params(CONFIG, params))
    assert len(ev["maintiens"]["lignes"]) == len(ref["lignes"]) > 0
    for a, b in zip(ev["maintiens"]["lignes"], ref["lignes"]):
        assert a["code"] == b["code"]
        np.testing.assert_allclose(a["r_prevu"], b["r_prevu"], rtol=1e-9, atol=1e-12)
        np.testing.assert_array_equal(a["r_mesure"], b["r_mesure"])
    assert ev["maintiens"]["rms_moyen"] == pytest.approx(ref["rms_moyen"], rel=1e-9)


def test_pli_ouverture(pli):
    cal_l, test_l, params, ev = pli
    k_o = ov.calibrer_complete(cal_l)
    cfg = va.config_du_pli(CONFIG, params, k_o)
    o = ov.calibrer(cal_l, cfg)
    if ov.reglage_humidite(cfg)["forme"] == "M_plus_Mc":
        cfg = va.config_du_pli(CONFIG, params, k_o, M_c=o["M_c_pct"])
    ref = ov.evaluer(test_l, cfg, o["lambda"])
    eo = ev["ouverture"]
    assert eo["lambda"] == pytest.approx(o["lambda"], rel=1e-9)
    assert eo["M_c_pct"] == o["M_c_pct"]
    assert eo["constantes"] == k_o
    assert len(eo["lignes"]) == len(ref["lignes"]) > 0
    for a, b in zip(eo["lignes"], ref["lignes"]):
        assert a.keys() - {"lambda"} == b.keys()
        for k, v in b.items():
            if isinstance(v, float):
                assert a[k] == pytest.approx(v, rel=1e-9, abs=1e-9), k
            else:
                assert a[k] == v
    for k in ("rms_mm", "biais_mm", "rms_sans_recouvrance_mm", "instantane_rms_mm", "differe_rms_mm", "suivi_rms_mm",
              "remontee_rms_log"):
        assert eo[k] == pytest.approx(ref[k], rel=1e-9, abs=1e-12), k
    assert eo["plancher_mm"] == ov.plancher_mm(LIGNES)


def test_pli_essais_complets(pli):
    """Essais complets (protocole standard, C++) : épaisseur après sortie = celle de ouverture à 1e-2 mm près
    (JOURNAL_V5.md, E14b : « cycles redonne exactement les épaisseurs de ouverture », 0.401 mm dans les deux cas)."""
    _, _, _, ev = pli
    par_code = {o["code"]: o["e_apres_prevu_mm"] for o in ev["ouverture"]["lignes"]}
    assert len(ev["essais_complets"]) == len(par_code)
    for code, r in ev["essais_complets"]:
        assert abs(r["epaisseur_finale_mm"] - par_code[code]) < 1e-2


LENT = pytest.mark.skipif(os.environ.get("DENSIF_TESTS_LENTS") != "1",
                          reason="validation croisée complète (≈ 10 min) : python outils/tests.py sans --rapide")


@LENT
def test_validation_croisee_complete_E14():
    ref = json.loads((RACINE / "references_app" / "validation_E14" / "validation_croisee_courbes_E14.json")
                     .read_text(encoding="utf-8"))
    plis = [p["pli"] for p in ref["plis"]]
    r = va.valider(CONFIG, LIGNES, journal=None, essais_complets=False, plis=plis)
    assert [n for n, _, _ in r["plis"]] == plis
    for (nom, cal, ev), p in zip(r["plis"], ref["plis"]):
        assert abs(ev["rms_log_moyen"] - p["test"]) <= 0.002, nom
        assert abs(ev["maintiens"]["rms_moyen"] - p["maintiens"][0]) <= 0.002, nom
        for k, v in p["params"].items():
            s = cal["incertitude_rel"].get(k)
            if s is None:          # paramètre figé (MES) : valeur de la configuration
                continue
            assert abs(np.log(cal["params"][k] / v)) <= 1.96 * s, (nom, k, cal["params"][k], v, s)
    inc = r["incertitudes"]
    assert abs(inc["courbe_log10_moyenne"] - ref["cv"]) <= 0.002
    # JOURNAL_V5.md, E14, validation croisée : maintiens 0.0240, épaisseur après sortie 0.401 mm
    assert abs(inc["maintien_r"] - 0.0240) <= 0.002
    assert abs(inc["e_apres_mm"] - 0.401) <= 0.01
