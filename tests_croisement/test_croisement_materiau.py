"""Matériau : Tg, modules de paroi, propriétés thermiques, solide cellulaire — C++ contre Python, 1e-9 relatif,
sur une grille de (T, M, ρ) et pour chaque choix de loi de config/modele.json."""
import numpy as np
import pytest

import densif_core as dc
from densif5.materiau import paroi, proprietes_thermiques as pt, tg
from densif5.mecanique import effondrement, elastique

from outils_croisement import config_de_reference, proche, variante

T = np.linspace(-20.0, 240.0, 53)
M = np.array([0.0, 0.5, 2.0, 5.0, 8.0, 9.0, 12.0, 15.0, 18.0, 20.0, 25.0, 28.0, 30.0, 40.0, 80.0])
TT, MM = np.meshgrid(T, M)
RHO_REL = np.linspace(0.12, 0.45, 12)
CONSTITUANTS = ("lignine", "hemicelluloses")

VARIANTES_TG = [
    {},
    {"tg.lignine": "gordon_taylor_v4"},
    {"tg.hemicelluloses": "gordon_taylor_v4"},
    {"eau_constituants": "partage"},
    {"eau_constituants": "partage", "tg.lignine": "gordon_taylor_v4"},
]
VARIANTES_PAROI = [
    ({}, None),
    ({}, {"r": 0.3}),                                                     # plancher caoutchoutique
    ({}, {"r": 0.05, "w_C": 7.0, "s_v": 0.012, "Tg_sec_C": 220.0, "k_lig": 7.5, "s_r": 0.05, "Es_v_MPa": 8000.0}),
    ({}, {"s_r": 0.0}),
    ({"paroi.loi": "constituants"}, None),
    ({"paroi.loi": "constituants", "paroi.matrice": "voigt"}, None),
    ({"paroi.loi": "constituants", "eau_constituants": "partage"}, None),
]


@pytest.fixture(scope="module")
def config():
    return config_de_reference()


@pytest.mark.parametrize("modele", VARIANTES_TG, ids=lambda v: ",".join(f"{k}={x}" for k, x in v.items()) or "ref")
def test_tg(config, modele):
    c = variante(config, modele)
    p = dc.parametres(c["materiau"], c["modele"])
    for cons in CONSTITUANTS:
        proche(dc.Tg(M, cons, p), tg.Tg(M, cons, c["materiau"], c["modele"]))
        proche(dc.T_reduite(TT, MM, cons, p), tg.T_reduite(TT, MM, cons, c["materiau"], c["modele"]))


def test_kwei_et_gordon_taylor():
    w = np.linspace(-0.1, 0.8, 91)
    for Tg_sec, k, q in [(205.0, 10.0, 585.0), (180.0, 13.0, 355.0), (235.0, 8.959352, 585.0), (200.0, 2.373, 0.0)]:
        proche(dc.kwei(w, Tg_sec, -137.0, k, q), tg.kwei(w, Tg_sec, -137.0, k, q))
        proche(dc.gordon_taylor(w, Tg_sec, -137.0, k), tg.gordon_taylor(w, Tg_sec, -137.0, k))
    proche(dc.fraction_eau(M), tg.fraction_eau(M))


@pytest.mark.parametrize("i", range(len(VARIANTES_PAROI)))
def test_module_paroi(config, i):
    modele, params = VARIANTES_PAROI[i]
    c = variante(config, modele)
    p = dc.parametres(c["materiau"], c["modele"], params)
    ref = paroi.module_paroi(TT, MM, c["materiau"], c["modele"], params)["Es_MPa"]
    proche(dc.module_paroi(TT, MM, p), ref)


def test_module_paroi_constituants_detail(config):
    c = variante(config, {"paroi.loi": "constituants"})
    p = dc.parametres(c["materiau"], c["modele"])
    for cons in CONSTITUANTS:
        proche(dc.module_constituant(TT, MM, cons, p), paroi.module_constituant(TT, MM, cons, c["materiau"], c["modele"]))
    for t, m in [(20.0, 9.0), (120.0, 12.0), (170.0, 20.0), (200.0, 3.0)]:
        r, d = paroi.module_paroi_constituants(t, m, c["materiau"], c["modele"]), dc.module_paroi_constituants(t, m, p)
        for k in r:
            proche(d[k], r[k])
    proche(dc.halpin_tsai(27200.0, np.geomspace(5, 9000, 20), 0.5, 2.0),
           paroi.halpin_tsai(27200.0, np.geomspace(5, 9000, 20), 0.5, 2.0))


def test_module_paroi_en_place_variante_transition_hemicelluloses(config):
    c = variante(config)
    c["materiau"]["paroi_en_place"]["transition"] = "hemicelluloses"
    del c["materiau"]["paroi_en_place"]["Tg_sec_C"], c["materiau"]["paroi_en_place"]["k_lignine_en_place"]
    p = dc.parametres(c["materiau"], c["modele"])
    proche(dc.module_paroi(TT, MM, p), paroi.module_paroi(TT, MM, c["materiau"], c["modele"])["Es_MPa"])


def test_proprietes_thermiques(config):
    mat = config["materiau"]
    p = dc.parametres(mat, config["modele"])
    for rho in (250.0, 300.0, 370.0, 450.0, 700.0, 1100.0):
        proche(dc.conductivite(rho, M, p), pt.conductivite(rho, M, mat))
        for m in (0.0, 5.0, 12.0, 30.0):
            proche(dc.diffusivite(rho, m, T, p), [pt.diffusivite(rho, m, t, mat) for t in T])
    proche(dc.chaleur_massique(TT, MM, p), pt.chaleur_massique(TT, MM, mat))


@pytest.mark.parametrize("mecanisme", ["proportionnel", "flambement", "plastique", "minimum"])
@pytest.mark.parametrize("exposant", [None, 3.0])
def test_solide_cellulaire(config, mecanisme, exposant):
    c = variante(config, {"effondrement": mecanisme},
                 {"solide_cellulaire.exposant_densite": exposant} if exposant else None)
    mat = c["materiau"]
    p = dc.parametres(mat, c["modele"], {"kappa": 0.025} if mecanisme == "proportionnel" else None)
    Es = np.geomspace(20.0, 12000.0, 17)[:, None]
    proche(dc.module_elastique(Es, RHO_REL, p), elastique.module(Es, RHO_REL, mat))
    ref = effondrement.contrainte(Es, RHO_REL, mat, mecanisme, 0.025 if mecanisme == "proportionnel" else None)
    proche(dc.contrainte_effondrement(Es, RHO_REL, p), ref)
    proche(dc.contrainte_effondrement(Es, RHO_REL, p, mecanisme), ref)


def test_choix_inconnu_refuse(config):
    c = variante(config, {"tg.lignine": "inconnue"})
    with pytest.raises(ValueError):
        dc.parametres(c["materiau"], c["modele"])
    p = dc.parametres(config["materiau"], config["modele"])
    with pytest.raises(ValueError):
        dc.Tg(10.0, "cellulose", p)


@pytest.mark.parametrize("modele", [{}, {"paroi.loi": "constituants"}], ids=["en_place", "constituants"])
def test_tg_paroi(modele):
    """Tg de la paroi (animations, Simulation.etat) : Kwei de la lignine en place comme module_paroi_en_place de la
    référence (Tg_sec_C et k_lignine_en_place de paroi_en_place, q et Tg de l'eau) ; lignine isolée sinon."""
    cfg = variante(config_de_reference(), modele=modele)
    mat, mod = cfg["materiau"], cfg["modele"]
    p = dc.parametres(mat, mod)
    if mod["paroi"]["loi"] == "en_place":
        c = mat["paroi_en_place"]
        ref = tg.kwei(tg.fraction_eau(M), c["Tg_sec_C"]["valeur"], mat["eau"]["Tg_C"]["valeur"],
                      c["k_lignine_en_place"]["valeur"], mat["tg_lignine"]["q"]["valeur"])
    else:
        ref = tg.Tg(M, "lignine", mat, mod)
    proche(dc.Tg_paroi(M, p), ref, rtol=1e-12)
