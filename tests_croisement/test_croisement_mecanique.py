"""Mécanique : état des couches (loi_couche.etats_couches), densification, couches en série, viscosité à une et deux
branches (squelette, limite, contact, fixation, pas implicites, pas à force imposée) — C++ contre Python,
1e-9 relatif sur des pas isolés."""
import copy

import numpy as np
import pytest

import densif_core as dc
from densif5.mecanique import couches_serie as cs, densification, loi_couche, viscosite as vi

from outils_croisement import comparer_etats, config_de_reference, etats_cpp, proche, variante

N = 21
T = np.linspace(40.0, 172.0, N)
M = np.linspace(4.0, 22.0, N)
H = np.full(N, 20.0 / N)
RHO_REL = 0.245


@pytest.fixture(scope="module")
def config():
    return config_de_reference()


VARIANTES = {
    "ref": ({}, {}, None),
    "psi": ({}, {"paroi_en_place.fraction_ramollissement_instantane": 0.7}, None),
    "psi_r": ({}, {"paroi_en_place.fraction_transition_instantanee": 0.6}, {"psi_r": 0.5}),
    "s_E_s_rE": ({}, {}, {"s_E": 0.004, "s_rE": 0.05, "kappa": 0.028}),
    "module_effondre_elastique": ({}, {}, None),
    "chi_contact": ({}, {"solide_cellulaire.exposant_contact_paroi": 0.5}, None),
    "bande": ({}, {"solide_cellulaire.longueur_bande_mm": 2.0}, None),
    "sans_gonflement": ({"gonflement_paroi": False}, {}, None),
    "chi_D": ({}, {"solide_cellulaire.ramollissement_densification": 0.3}, None),
    "gibson": ({"densification": "gibson_ashby"}, {}, None),
    "constituants": ({"paroi.loi": "constituants", "effondrement": "flambement"}, {}, None),
}


def _config_variante(config, nom):
    modele, materiau, params = VARIANTES[nom]
    c = variante(config, modele, materiau)
    if nom == "module_effondre_elastique":
        c["materiau"]["paroi_en_place"]["module_effondre"] = "elastique"
    return c, params


@pytest.mark.parametrize("nom", VARIANTES)
def test_etats_couches(config, nom):
    c, params = _config_variante(config, nom)
    mat, mod = c["materiau"], c["modele"]
    p = dc.parametres(mat, mod, params)
    for Mg in (None, 15.0, M[::-1]):
        ref = loi_couche.etats_couches(T, M, RHO_REL, mat, mod, params, H, Mg)
        comparer_etats(dc.etats_couches(T, M, RHO_REL, p, H, Mg), ref)
    ref = loi_couche.etats_couches(T, 12.0, RHO_REL, mat, mod, params, H)
    comparer_etats(dc.etats_couches(T, 12.0, RHO_REL, p, H), ref)


def test_moyenne_non_locale():
    rng = np.random.default_rng(1)
    x, h = rng.uniform(1, 3, 30), rng.uniform(0.3, 0.9, 30)
    for l in (0.0, 0.5, 2.0, 50.0):
        proche(dc.moyenne_non_locale(x, h, l), cs.moyenne_non_locale(x, h, l))


def test_densification(config):
    mat = config["materiau"]
    p = dc.parametres(mat, config["modele"])
    rr = np.linspace(0.15, 0.4, 11)
    proche(dc.eps_D(rr, p), densification.eps_D(rr, mat))
    proche(dc.eps_1(rr, p), densification.eps_1(rr, mat))
    eps = np.linspace(-0.1, 0.9, 101)
    for r in rr:
        proche(dc.facteur_densification(eps, r, p), densification.facteur(eps, r, mat))


def _etats_variantes(config):
    """États Python de référence avec chaque option de couches_serie / viscosite activée."""
    mat, mod = config["materiau"], config["modele"]
    base = loi_couche.etats_couches(T, M, RHO_REL, mat, mod, None, H)
    rng = np.random.default_rng(7)
    out = {"ref": base}
    g = copy.copy(base); g.loi = "gibson_ashby"; g.E_r = None; out["gibson"] = g
    g = copy.copy(base); g.loi = "gibson_ashby"; g.dispersion = 0.15; g.E_r = None; out["gibson_dispersion"] = g
    g = copy.copy(base); g.m = 1.4; out["additive_m"] = g
    g = copy.copy(base); g.b_dens = base.sc / base.D * rng.uniform(0.5, 2.0, N); out["b_dens"] = g
    g = copy.copy(base); g.beta = 0.3; g.eps_t = 0.03; out["beta"] = g
    g = copy.copy(base); g.pic = 0.2; g.l_bande_mm = 2.0; out["pic"] = g
    g = copy.copy(base); g.fermeture_lumens = 0.4; out["fermeture_lumens"] = g
    g = copy.copy(base); g.E_r = None; out["sans_E_r"] = g
    g = copy.copy(base); g.p_pores = rng.uniform(0, 0.05, N); g.p_pores_prec = rng.uniform(0, 0.05, N)
    out["pores"] = g
    g = copy.copy(base); g.d_ms = rng.uniform(0, 1e-3, N); g.d_libre = rng.uniform(-2e-4, 0, N); out["ms_libre"] = g
    return out


@pytest.fixture(scope="module")
def etats(config):
    return _etats_variantes(config)


@pytest.mark.parametrize("nom", ["ref", "gibson", "gibson_dispersion", "b_dens"])
def test_couches_serie(etats, nom):
    et = etats[nom]
    if nom == "ref":
        et = copy.copy(et); et.m = 1.0
    c = etats_cpp(et)
    for s in (-1.0, 0.0, 0.05, 0.3, 0.8, 1.5, 3.0, 8.0, 25.0, 80.0):
        proche(dc.deformations(s, c), cs.deformations(s, et))
    h0 = H
    for u in (0.0, 0.5, 3.0, 8.0, 11.0, 12.5):
        for k in (None, 2.0e5):
            s_ref, e_ref = cs.contrainte_pour_course(u, h0, et, 2500.0, k)
            s, e = dc.contrainte_pour_course(u, h0, c, 2500.0, k)
            assert s == pytest.approx(s_ref, rel=1e-9, abs=1e-12)
            proche(e, e_ref)


@pytest.mark.parametrize("nom", ["ref", "gibson", "additive_m", "b_dens", "beta", "pic", "fermeture_lumens", "sans_E_r"])
def test_lois_viscosite(etats, nom):
    et = copy.copy(etats[nom])
    if nom == "pic":
        et.ep_voisin = np.linspace(0, 0.3, N)
    c = etats_cpp(et)
    for p in (np.linspace(-0.05, 0.75, N), np.full(N, 0.0), np.linspace(0.3, 0.7, N)):
        for f_ref, f_cpp in ((vi.squelette, dc.squelette), (vi.limite, dc.limite), (vi.seuil_parois, dc.seuil_parois)):
            a, b = f_ref(p, et), f_cpp(p, c)
            proche(b[0], a[0]); proche(b[1], a[1])
        proche(dc.module_decharge(p, c), vi.module_decharge(p, et))
        for s_fix in (0.0, np.linspace(0, 0.1, N)):
            a, b = vi.contact(p, et, s_fix), dc.contact(p, c, s_fix)
            proche(b[0], a[0]); proche(b[1], a[1])
            proche(dc.fixation(p, s_fix, c, 0.05, 3.0), vi.fixation(p, s_fix, et, 0.05, 3.0))


def _histoire_pas(et, mat, n_pas=40, dt=0.05, v_mm_s=20.0 / 60.0, C=0.08, k=2.0e5):
    """Suite de pas Python (une branche) : renvoie les entrées de chaque pas pour le croisement isolé."""
    eps, ep, s, q = np.zeros(N), np.zeros(N), 0.0, None
    entrees = []
    for i in range(n_pas):
        u = v_mm_s * dt * (i + 1) * 15.0
        entrees.append((u, eps.copy(), ep.copy(), s, None if q is None else q.copy()))
        s, ep, eps, q = vi.pas(u, H, eps, ep, s, et, 2500.0, k, dt, C, q)
    return entrees


@pytest.mark.parametrize("nom", ["ref", "gibson", "additive_m", "b_dens", "beta", "pic", "fermeture_lumens", "pores",
                                 "ms_libre", "sans_E_r"])
def test_pas_une_branche(config, etats, nom):
    et = etats[nom]
    for (u, eps, ep, s, q) in _histoire_pas(copy.copy(et), config["materiau"]):
        e_ref, e_c = copy.copy(et), etats_cpp(et)
        ref = vi.pas(u, H, eps, ep, s, e_ref, 2500.0, 2.0e5, 0.05, 0.08, q)
        res = dc.pas_viscosite(u, H, eps, ep, s, e_c, 2500.0, 2.0e5, 0.05, 0.08, q)
        assert res[0] == pytest.approx(ref[0], rel=1e-9, abs=1e-12)
        for a, b in zip(res[1:], ref[1:]):
            proche(a, b)


def _histoire_deux(et, n_pas=40, dt=0.05, C=0.08, k=2.0e5, s_fix=0.0):
    eps, ep, sw, q = np.zeros(N), np.zeros(N), np.zeros(N), None
    entrees = []
    for i in range(n_pas):
        u = 20.0 / 60.0 * dt * (i + 1) * 15.0
        entrees.append((u, eps.copy(), ep.copy(), sw.copy(), None if q is None else q.copy()))
        _, ep, eps, q, sw = vi.pas_deux_branches(u, H, eps, ep, sw, et, 2500.0, k, dt, C, q, s_fix=s_fix)
    return entrees


@pytest.mark.parametrize("nom", ["ref", "b_dens", "fermeture_lumens", "sans_E_r", "additive_m"])
@pytest.mark.parametrize("s_fix", [0.0, "tableau"])
def test_pas_deux_branches_et_force(etats, nom, s_fix):
    et = etats[nom]
    sf = np.linspace(0.0, 0.05, N) if s_fix == "tableau" else 0.0
    c = etats_cpp(et)
    for (u, eps, ep, sw, q) in _histoire_deux(et, s_fix=sf):
        ref = vi.pas_deux_branches(u, H, eps, ep, sw, et, 2500.0, 2.0e5, 0.05, 0.08, q, s_fix=sf)
        res = dc.pas_deux_branches(u, H, eps, ep, sw, c, 2500.0, 2.0e5, 0.05, 0.08, q, s_fix=sf)
        assert res[0] == pytest.approx(ref[0], rel=1e-9, abs=1e-12)
        for a, b in zip(res[1:], ref[1:]):
            proche(a, b)
        # décharge à force imposée depuis cet état (ouverture, E5)
        for sig in (ref[0], 0.5 * ref[0], 0.08):
            a = vi.pas_force_deux(sig, ref[2], ref[1], ref[4], sf, et, 0.05, 0.08)
            b = dc.pas_force_deux(sig, ref[2], ref[1], ref[4], sf, c, 0.05, 0.08)
            for x, y in zip(b, a):
                proche(x, y)


@pytest.mark.parametrize("nom", ["ref", "gibson", "additive_m", "b_dens"])
def test_reperes_squelette(etats, nom):
    """J8 (animation des cellules) : repères du squelette = expressions de viscosite.squelette de la référence
    (ε_y = σ_c (1 − δ) / E, ε_1 = ε_D (1 − D^(−1/m))) ; le squelette est linéaire (E ε) jusqu'à ε_y."""
    et = etats[nom]
    r = dc.reperes_squelette(etats_cpp(et))
    proche(r["ey"], et.sc * (1 - et.delta) / et.E)
    proche(r["e1"], et.eD * (1.0 - et.D ** (-1.0 / et.m)))
    proche(r["eD"], et.eD * np.ones(N))
    s, _ = vi.squelette(0.999 * r["ey"], et)
    proche(s, et.E * 0.999 * r["ey"])
