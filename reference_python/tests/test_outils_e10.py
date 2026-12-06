"""E10 : outils de prédiction (intervalles, aveugle scellé), mesures complémentaires, paramètres figés."""
import copy
import json
from pathlib import Path

import numpy as np

from densif5.analyse import incertitude
from densif5.calibration import courbes, extrapolation, ouverture
from densif5.configuration import charger_tout
from densif5.donnees import mesures_complementaires
from densif5.donnees.chargement import charger_essais
from densif5.resolution import aveugle


def _pieces():
    C = charger_tout()
    return C, [e for e in charger_essais(C, journal=lambda *a: None) if e.phase == "A" and e.courbe is not None]


def test_masses_etuve_remplacent_l_estimation(tmp_path):
    C, E = _pieces()
    e = copy.copy(E[0])
    m0 = e.m0_g * 0.97
    f = tmp_path / "m.csv"
    f.write_text(f"code;masse_anhydre_g\n{e.code};{m0}\n", encoding="utf-8")
    n = mesures_complementaires.appliquer_masses_etuve([e], f, journal=lambda *a: None)
    assert n == 1 and e.m0_etuve and abs(e.m0_g - m0) < 1e-12
    assert abs(e.M0_pct - 100 * (e.m_avant_g / m0 - 1)) < 1e-9
    assert abs(e.rho0 - 1e6 * m0 / (e.L0_mm * e.W0_mm * e.e0_mm)) < 1e-9


def test_parametre_mesure_fige():
    C = charger_tout()
    mat = copy.deepcopy(C["materiau"])
    ch = courbes.CHEMINS["k_lig"]
    assert not courbes._est_fige(mat, ch)
    d = mat
    for p in ch.split("."):
        d = d[p]
    d["etiquette"] = "MES"
    assert courbes._est_fige(mat, ch)


def test_bande_sans_jeux_de_parametres():
    C, E = _pieces()
    inc = dict(incertitude.DEFAUT, parametres_plis=[])
    eps = np.linspace(0.05, 0.5, 10); s = np.linspace(1, 5, 10)
    b = incertitude.bande_courbe(E[0], C, eps, s, inc, None)
    assert np.allclose(b["haut"] / s, 10 ** (1.96 * inc["courbe_log10"]))
    assert np.allclose(s / b["bas"], 10 ** (1.96 * inc["courbe_log10"]))


def test_sceau(tmp_path):
    (tmp_path / "PREDICTIONS.json").write_text(json.dumps({"cas": []}), encoding="utf-8")
    aveugle.sceller(tmp_path, "test")
    assert aveugle.verifier_sceau(tmp_path)[0]
    (tmp_path / "PREDICTIONS.json").write_text(json.dumps({"cas": [1]}), encoding="utf-8")
    assert not aveugle.verifier_sceau(tmp_path)[0]


def test_part_instantanee_loi_de_contact():
    """La part instantanée suit la loi de contact : elle baisse plus vite que r quand la force à l'ouverture baisse."""
    C, E = _pieces()
    e = E[0]
    k = ouverture.constantes(C)
    s1 = {"u_bois_mm": 12.0, "r_ouv": 0.75, "sigma_ouv_MPa": 0.75 * 10, "sigma_max_MPa": 10.0}
    s2 = dict(s1, r_ouv=0.10, sigma_ouv_MPa=1.0)
    i1, d1 = ouverture.parts(e, s1, C, 0.5, k)
    i2, d2 = ouverture.parts(e, s2, C, 0.5, k)
    assert i2 / i1 < 0.10 / 0.75                     # plus vite que r
    q = k.get("q", 1.0)
    assert abs(d2 / d1 - (0.10 / 0.75) ** q) < 1e-9  # part différée ∝ r^q (E13 : q = 0.84)


def test_selection_extrapolation():
    C, E = _pieces()
    t = {"H": ["H2"]}
    assert all(extrapolation._dans(e, t) == (e.H == "H2") for e in E)
