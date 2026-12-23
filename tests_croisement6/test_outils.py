"""Croisement des outils : évaluation (1e-9), planchers, calibration (±0.002 sur le RMS, constantes dans
l'intervalle de confiance du Python)."""
from __future__ import annotations

import math
import os

import numpy as np
import pytest

from commun import CONTENU, REF, config, cpp, essai_complet, essais_json, textes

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
        "remontee_rms_log", "eau_prevue_pts", "eau_mesuree_pts"]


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
@pytest.mark.parametrize("i_etape", [0, 1, 2, 3])
def test_calibration_etape(i_etape):
    """L'étape « ensemble » du modèle (v6.6), puis chaque partie de l'essai seule (calibration par étapes de la v6.3)."""
    import json
    cfg = json.loads(json.dumps(config()))
    cfg["projet"]["calibration"]["etapes"] += [
        {"nom": "charge", "parametres": ["paroi.volume_activation_nm3", "paroi.rapport_caoutchouc_paroi",
                                         "transition_vitreuse.facteur_eau_en_place"]},
        {"nom": "maintien", "parametres": ["memoire.tau_fixation_vapeur_180C_s"]},
        {"nom": "ouverture", "parametres": ["memoire.fraction_contacts_elastiques"]}]
    os.environ["DENSIF6_COEURS"] = str(os.cpu_count() or 1)
    codes = _codes(phase="A", replicat=1.0, v_mm_min=20.0)
    E = [essai_complet(c) for c in codes]
    et = cfg["projet"]["calibration"]["etapes"][i_etape]
    rp = idf.calibrer_etape(E, cfg, et, journal=lambda *a: None)
    rc = cpp.calibrer_etape(*textes(cfg), DONNEES, codes, i_etape)
    tol = 0.002 if et["nom"] != "ouverture" else 0.002 * max(1.0, rp["rms"])
    assert abs(rc["rms"] - rp["rms"]) <= tol
    for n, v in rp["params"].items():
        u = rp["incertitude_rel"][n]
        assert abs(math.log(rc["params"][n] / v)) <= max(u, 1e-3), n


@pytest.mark.lent
@pytest.mark.parametrize("selection, courbe, epaisseur", [("autres phases", 0.197, 0.63), ("autres vitesses", 0.136, 0.48)])
def test_chiffres_publies_v66(selection, courbe, epaisseur):
    """Les constantes livrées sont celles du pli « autres phases » : le C++ redonne les chiffres du journal 6.6.0 (F4)
    sur les pièces qui n'ont pas servi à les calibrer."""
    codes = [c for c, j in essais_json().items() if j["utilisable"] and j.get("rho0") is not None
             and (j["v_mm_min"] != 20.0 if selection == "autres vitesses" else j["v_mm_min"] == 20.0 and j["phase"] != "A")]
    _, s = cpp.evaluer(*textes(), DONNEES, codes, 7)
    assert s["n"] == (7 if selection == "autres vitesses" else 9)
    assert round(s["courbe_rms_log"], 3) == courbe
    assert round(s["e_apres_rms_mm"], 2) == epaisseur


@pytest.mark.lent
def test_ablation_publiee_v67():
    """Les 29 briques retirées une à une : mêmes erreurs que l'étude livrée avec la 6.7.0 (niveau 1, 54 pièces)."""
    import json
    ab = json.loads((CONTENU / "parcours" / "ablation.json").read_text(encoding="utf-8"))
    f = sorted((REF / "resultats").glob("*_ablation"))[-1] / "ablation.json"
    D = json.loads(f.read_text(encoding="utf-8"))
    codes = sorted(D["reference"]["brut0"]["pieces"])
    R = cpp.ablation(*textes(), DONNEES, codes, json.dumps(ab["briques"]), ab["n_couches"])
    assert len(R) == 30 and set(R) <= set(D)
    for cle, s in R.items():
        p = D[cle]["brut0"]
        assert not s["erreur"], cle
        assert sorted(s["instables"]) == sorted(p["instables"]), cle
        for k in ("courbe_rms_log", "maintien_rms", "e_apres_rms_mm", "eau_rms_pts", "instantane_rms_mm"):
            assert abs(s[k] / p[k] - 1.0) <= 1e-6, (cle, k, s[k], p[k])
