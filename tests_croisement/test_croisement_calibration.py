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
