"""Croisement des outils : évaluation (1e-9), planchers, calibration (±0.002 sur le RMS, constantes dans
l'intervalle de confiance du Python)."""
from __future__ import annotations

import math
import os

import numpy as np
import pytest

from commun import CONTENU, config, cpp, essai_complet, essais_json, textes

from densif6.analyse import evaluation as ev
from densif6.analyse import plancher as pc
from densif6.calibration import identification as idf

TOL = 1e-9
DONNEES = str(CONTENU / "donnees")


def _codes(**f):
    return [c for c, j in essais_json().items() if j["utilisable"] and j.get("rho0") is not None
            and all(j.get(k) == v for k, v in f.items())]


def _proche(a, b):
    if a is None or b is None:
        return a is None and b is None
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape or np.any(np.isnan(a) != np.isnan(b)):
        return False
    m = ~np.isnan(a)
    return bool(np.all(np.abs(a[m] - b[m]) <= TOL * np.maximum(np.abs(b[m]), 1e-12)))


CLES = ["ecarts_courbe", "rms_log", "biais_log", "r_prevu", "r_mesure", "maintien_rms", "e_apres_prevu_mm", "ecart_mm",
        "instantane_prevu_mm", "differe_prevu_mm", "instantane_mesure_mm", "differe_mesure_mm", "suivi_rms_mm",
        "remontee_rms_log"]


@pytest.mark.lent
def test_evaluation_tous_les_essais():
    os.environ["DENSIF6_COEURS"] = "1"
    codes = _codes()
    E = [essai_complet(c) for c in codes]
    Lp = ev.evaluer(E, config())
    Lc, sc = cpp.evaluer(*textes(), DONNEES, codes, 7)
    for p, c in zip(Lp, Lc):
        for k in CLES:
            assert (k in p) == (k in c), (p["code"], k)
            if k in p:
                assert _proche(c[k], p[k]), (p["code"], k)
        for k, v in p.get("forme", {}).items():
            assert _proche(c["forme"][k], v), (p["code"], k)
    sp = ev.synthese(Lp)
    for k, v in sp.items():
        if k != "forme":
            assert _proche(sc[k], v), k


def test_evaluation_quelques_essais():
    codes = ["D8a.2", "C1a.2", "B5a.2", "D3a.3"]
    E = [essai_complet(c) for c in codes]
    Lp = [ev.evaluer_piece(e, config()) for e in E]
    Lc, _ = cpp.evaluer(*textes(), DONNEES, codes, 7)
    for p, c in zip(Lp, Lc):
        for k in CLES:
            if k in p:
                assert _proche(c[k], p[k]), (p["code"], k)


def test_planchers():
    E = [essai_complet(c) for c in essais_json()]
    pp = pc.planchers(E, config()["projet"])
    pcc = cpp.planchers(textes()[0], DONNEES)
    for k, v in pp.items():
        assert _proche(pcc[k], v), k


@pytest.mark.lent
@pytest.mark.parametrize("i_etape", [0, 1, 2])
def test_calibration_etape(i_etape):
    os.environ["DENSIF6_COEURS"] = str(os.cpu_count() or 1)
    codes = _codes(phase="A", replicat=1.0, v_mm_min=20.0)
    E = [essai_complet(c) for c in codes]
    et = config()["projet"]["calibration"]["etapes"][i_etape]
    rp = idf.calibrer_etape(E, config(), et, journal=lambda *a: None)
    rc = cpp.calibrer_etape(*textes(), DONNEES, codes, i_etape)
    tol = 0.002 if et["nom"] != "ouverture" else 0.002 * max(1.0, rp["rms"])
    assert abs(rc["rms"] - rp["rms"]) <= tol
    for n, v in rp["params"].items():
        u = rp["incertitude_rel"][n]
        assert abs(math.log(rc["params"][n] / v)) <= max(u, 1e-3), n
