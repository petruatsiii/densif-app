"""Calibration (J3, partie 1) : résidus des courbes (courbes.ecarts_piece) calculés en C++ (densif_core.Calibration),
paramètres appliqués par leur nom (même effet que courbes._cfg_params), pièces en parallèle.
Tolérance : bloc isolé 1e-9 sur les résidus (log10) ; série = parallèle au bit près."""
import numpy as np
import pytest

import densif_core as dc
from densif5.calibration import courbes, maintien as mt
from densif5.configuration import valeur

from test_croisement_pieces import CONFIG, PHASE_A

NOMS = CONFIG["projet"]["calibration_courbes"]["parametres"]


def _donnees(pieces_py):
    w = courbes.poids_maintiens(CONFIG)
    out = []
    for p in pieces_py:
        e = p.essai
        d = {"essai": e, "u": p.u, "eps_mes": p.eps_mes, "sig_mes": p.sig_mes,
             "maintien": bool(w > 0 and courbes.a_un_maintien(e))}
        if d["maintien"]:
            g = mt.grille_temps(e, mt.t_max_s(CONFIG))
            d["grille_maintien"], d["r_mes"] = g, mt.relaxation_mesuree(e, g)
        out.append(d)
    return out


@pytest.fixture(scope="module")
def pieces():
    params = {k: valeur(CONFIG["materiau"], courbes.CHEMINS[k]) for k in NOMS}
    py = courbes.preparer([{"essai": e, "conditions": ""} for e in PHASE_A], CONFIG, params)
    return py, params, dc.Calibration(CONFIG, _donnees(py))


def test_residus_54_pieces(pieces):
    py, params, cal = pieces
    ref = np.concatenate([courbes.ecarts_piece(p, CONFIG, params) for p in py])
    x = np.log([params[k] for k in NOMS])
    res = cal.residus(NOMS, x)
    assert res.shape == ref.shape
    assert np.max(np.abs(res - ref)) < 1e-9
    assert any(d["maintien"] for d in _donnees(py))     # maintiens présents (calibration conjointe)
    serie = cal.residus(NOMS, x, 1)
    np.testing.assert_array_equal(res, serie)


VALEURS = {  # nom → valeur d'essai (proche de la calibration, ou petite valeur pour une brique coupée)
    "Es_v_MPa": 8000.0, "kappa": 0.028, "delta": 0.03, "alpha": 1.0, "r": 0.3, "w_C": 8.0, "Tg_sec_C": 225.0,
    "dispersion": 0.0, "D_v": 2e-5, "m": 1.0, "C_visc": 0.08, "s_r": 0.035, "k_lig": 8.0, "D_vt": 1e-6,
    "n_rho": 1.2, "beta": 0.2, "eps_t": 0.03, "R_c": 1e-4, "R_pose": 5e-4, "D_dens": 2.0, "l_bande": 1.5,
    "chi": 0.7, "pic": 0.1, "biot": 0.5, "nu_A": 0.1, "s_v": 0.01, "psi": 0.8, "theta_cl": 0.3, "tau_f": 30.0,
    "mu_ms": 5.0, "beta_sh": 0.001, "psi_r": 0.7, "chi_D": 0.2, "s_E": 0.002, "s_rE": 0.05,
}


@pytest.mark.parametrize("nom", sorted(VALEURS))
def test_appliquer_par_nom(pieces, nom):
    """Chaque paramètre appliqué en C++ = configuration modifiée puis relue (courbes._cfg_params)."""
    py, _, cal = pieces
    assert set(VALEURS) == set(dc.noms_parametres_calibration())
    i = next(j for j, p in enumerate(py) if courbes.a_un_maintien(p.essai))
    pr = {nom: VALEURS[nom]}
    ref = courbes.ecarts_piece(py[i], CONFIG, pr)
    res = cal.ecarts_piece(i, pr)
    assert np.max(np.abs(res - ref)) < 1e-9


def test_parametre_inconnu(pieces):
    with pytest.raises(ValueError):
        pieces[2].ecarts_piece(0, {"inconnu": 1.0})


def test_calibrer_comme_least_squares():
    """Levenberg-Marquardt maison (C++) contre scipy.optimize.least_squares (options de courbes.calibrer) sur les
    MÊMES résidus C++ : 8 pièces, 3 paramètres, départ décalé de 20 %. Tolérance « calibration » (PLAN.md) :
    RMS à ± 0.002 en log10, chaque constante dans l'intervalle à 95 % de scipy."""
    from scipy.optimize import least_squares
    from densif5.analyse import indicateurs as ind
    from densif5.configuration import entree
    mat = CONFIG["materiau"]
    w = courbes.poids_maintiens(CONFIG)
    donnees = []
    for e in PHASE_A[:8]:
        em, sm = ind.courbe_charge(e, CONFIG["projet"]["mesure"])
        d = {"essai": e, "eps_mes": em, "sig_mes": sm, "maintien": bool(w > 0 and courbes.a_un_maintien(e))}
        if d["maintien"]:
            g = mt.grille_temps(e, mt.t_max_s(CONFIG))
            d["grille_maintien"], d["r_mes"] = g, mt.relaxation_mesuree(e, g)
        donnees.append(d)
    cal = dc.Calibration(CONFIG, donnees)
    # instants préparés en C++ = courbes.preparer (simulation Python)
    py = courbes.preparer([{"essai": e, "conditions": ""} for e in PHASE_A[:2]], CONFIG, {})
    for i, p in enumerate(py):
        np.testing.assert_allclose(cal.u(i), p.u, rtol=1e-12)
    noms = ["Es_v_MPa", "kappa", "C_visc"]
    x0 = {k: 1.2 * valeur(mat, courbes.CHEMINS[k]) for k in noms}
    lo = np.log([entree(mat, courbes.CHEMINS[k])["plage_litterature"][0] for k in noms])
    hi = np.log([entree(mat, courbes.CHEMINS[k])["plage_litterature"][1] for k in noms])
    xs = np.clip(np.log([x0[k] for k in noms]), lo + 1e-6, hi - 1e-6)
    o = least_squares(lambda x: cal.residus(noms, x), xs, bounds=(lo, hi), x_scale="jac")
    s2 = o.fun @ o.fun / (len(o.fun) - len(noms))
    sd = np.sqrt(np.diag(s2 * np.linalg.inv(o.jac.T @ o.jac)))
    vus = []
    r = cal.calibrer(noms, journal=lambda ev, rms: vus.append(rms), x0=x0)
    assert abs(r["rms_log10"] - np.sqrt(s2)) < 0.002
    for k, x, s in zip(noms, o.x, sd):
        assert abs(np.log(r["params"][k]) - x) < 1.96 * s
        assert r["incertitude_rel"][k] == pytest.approx(s, rel=0.2)
    assert vus and vus[-1] <= vus[0]                         # avancement transmis, coût décroissant
    serie = cal.calibrer(noms, x0=x0, n_fils=1)
    assert serie["params"] == r["params"]                     # série = parallèle (au bit près)


def test_evaluer_comme_reference(pieces):
    """courbes.evaluer (validation, calcul couplé complet) : RMS et biais par pièce, 1e-9."""
    py, params, cal = pieces
    sous = [{"essai": p.essai, "conditions": ""} for p in py[::5]]
    ref = courbes.evaluer(sous, CONFIG, params)
    eps = CONFIG["projet"]["calibration_courbes"]["eps"]
    res = cal.evaluer(params, eps)[::5]
    assert len(res) == len(ref["lignes"])
    for a, b in zip(res, ref["lignes"]):
        assert a["rms_log"] == pytest.approx(b["rms_log"], rel=1e-9, abs=1e-12)
        assert a["biais_log"] == pytest.approx(b["biais_log"], rel=1e-9, abs=1e-12)
    v = np.array([a["rms_log"] for a in cal.evaluer(params, eps)[::5]])
    assert float(np.sqrt(np.mean(v ** 2))) == pytest.approx(ref["rms_log_moyen"], rel=1e-9)


def _cal_mesures(essais, cfg=CONFIG):
    from densif5.analyse import indicateurs as ind
    out = []
    for e in essais:
        em, sm = ind.courbe_charge(e, cfg["projet"]["mesure"])
        d = {"essai": e, "eps_mes": em, "sig_mes": sm}
        if mt.avec_maintien([{"essai": e}]):
            g = mt.grille_temps(e, mt.t_max_s(cfg))
            d["grille_maintien"], d["r_mes"] = g, mt.relaxation_mesuree(e, g)
        out.append(d)
    return dc.Calibration(cfg, out)


def test_relaxations_comme_maintien_evaluer():
    essais = PHASE_A[::4]
    cal = _cal_mesures(essais)
    ref = mt.evaluer([{"essai": e, "conditions": ""} for e in essais], CONFIG)
    rel = cal.relaxations({})
    par_code = {o["code"]: o for o in ref["lignes"]}
    assert par_code
    for e, r in zip(essais, rel):
        if e.code in par_code:
            np.testing.assert_allclose(r, par_code[e.code]["r_prevu"], rtol=1e-9, atol=1e-12)
        else:
            assert r is None


@pytest.mark.parametrize("forme", ["M_plus_Mc", "aucune"])
def test_calibrer_ouverture_comme_reference(forme):
    import copy
    from densif5.calibration import ouverture as ov
    from densif5.configuration import entree
    cfg0 = copy.deepcopy(CONFIG)
    cfg0["materiau"]["solide_cellulaire"]["recouvrance_humidite"]["forme"] = forme
    cfg = copy.deepcopy(cfg0)
    k_pli = {"phi": 0.58, "tau": 7.5, "beta": 0.7, "p": 1.35}       # constantes d'un pli (calibrer_complete)
    for nm, ch in ov.CHEMINS_E9.items():
        if nm in k_pli:
            entree(cfg["materiau"], ch)["valeur"] = k_pli[nm]
    essais = PHASE_A[::3]
    ref = ov.calibrer([{"essai": e} for e in essais], cfg)
    cal = _cal_mesures(essais, cfg)
    res = cal.calibrer_ouverture({}, cfg, [e.e_apres_mm if e.courbe is not None else None for e in essais])
    assert res["n_pieces"] == ref["n_pieces"] > 0
    assert res["lambda"] == pytest.approx(ref["lambda"], rel=1e-9)
    assert res["M_c_pct"] == ref["M_c_pct"]
    # mêmes constantes passées explicitement, sur la configuration sans les constantes du pli
    cal0 = _cal_mesures(essais, cfg0)
    res2 = cal0.calibrer_ouverture({}, cfg0, [e.e_apres_mm if e.courbe is not None else None for e in essais],
                                   constantes=k_pli)
    assert res2["lambda"] == pytest.approx(ref["lambda"], rel=1e-9)
    et = cal.etats_ouverture({}, cfg)
    for e, s in zip(essais[:3], et[:3]):
        r = ov.etat_ouverture_complet(e, cfg)
        for k in ("u_bois_mm", "r_ouv", "sigma_ouv_MPa", "sigma_max_MPa"):
            assert s[k] == pytest.approx(r[k], rel=1e-9)
