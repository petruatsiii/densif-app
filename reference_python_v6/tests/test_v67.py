"""v6.7 : étude d'ablation (retirer une brique, garder le reste)."""
import copy

import numpy as np
import pytest

from densif6.analyse import ablation as ab
from densif6.configuration import entree
from densif6.physique import parametres as prm
from densif6.resolution import simulation as sim


@pytest.fixture(scope="module")
def piece():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))
    import coherence_v6 as coh
    return coh.piece


@pytest.fixture(scope="module")
def cfg20(config):
    c = copy.deepcopy(config)
    c["projet"]["numerique"]["n_couches"] = 20
    return c


def _essai(e, c):
    r = sim.simuler(e, c)
    x, y = r.charge
    return np.interp([0.02, 0.1, 0.25, 0.4, 0.55], x, y), r.epaisseur_apres_mm, r


def test_toutes_les_briques_en_place_par_defaut(config):
    p = prm.construire(config)
    for n in ("f_latente", "opt_sechage", "opt_fermeture", "opt_migration", "opt_flambement", "opt_charnieres", "f_vitesse", "opt_seuil_chaud"):
        assert p[prm.I[n]] == 1.0


def test_cles_uniques_et_config_intacte(config):
    assert len({b[0] for b in ab.BRIQUES}) == len(ab.BRIQUES)
    avant = copy.deepcopy(config)
    for b in ab.BRIQUES:
        c = ab.retirer(config, b[4])
        assert c != config, b[0]                     # la variante change quelque chose…
        for q in b[4].get("figer", []):
            assert entree(c["materiau"], q)["fige"]
    assert config == avant                           # … sans toucher au modèle complet


def test_chaque_retrait_change_la_reponse_et_reste_calculable(cfg20, piece):
    """Chaque interrupteur agit vraiment sur au moins une pièce (humide et chaude, ou froide et sèche), sans planter."""
    P = [piece(T_plateaux_C=170.0, M0_pct=17.0, rho0=350.0), piece(T_plateaux_C=130.0, M0_pct=9.0, T_initiale_C=20.0, rho0=390.0)]
    P[0].historique_M = [("2026-10-05T14:00:00", 9.0), ("2026-10-06T14:00:00", 13.0), ("2026-10-07T14:00:00", 17.0)]
    P[0].code, P[1].code = "abl_a", "abl_b"
    ref = [_essai(e, cfg20) for e in P]
    for b in ab.BRIQUES:
        c = ab.retirer(cfg20, b[4])
        ecart = 0.0
        for e, r in zip(P, ref):
            s, ep, res = _essai(e, c)
            assert np.all(np.isfinite(s)) and np.isfinite(ep), b[0]
            ecart = max(ecart, np.abs(s / r[0] - 1).max(), abs(ep - r[1]), np.abs(res.fin["M_moyenne"][-1] - r[2].fin["M_moyenne"][-1]).max())
        assert ecart > 1e-6, f"le retrait de « {b[2]} » ne change rien : interrupteur sans effet"


def test_sens_physique_de_quelques_retraits(cfg20, piece):
    e = piece(T_plateaux_C=150.0, M0_pct=15.0, code="abl_c")
    s0, e0, r0 = _essai(e, cfg20)
    f = {b[0]: b[4] for b in ab.BRIQUES}
    r = _essai(e, ab.retirer(cfg20, f["sechage"]))[2]
    assert abs(r.fin["M_moyenne"][-1] @ r.poids_couches - 0.15) < 1e-3                # aucune eau perdue
    assert _essai(e, ab.retirer(cfg20, f["ramollissement"]))[0][2] > 1.5 * s0[2]      # paroi vitreuse : plus dur
    assert _essai(e, ab.retirer(cfg20, f["contact"]))[0][4] < s0[4]                   # pas de remontée finale
    assert _essai(e, ab.retirer(cfg20, f["memoire"]))[1] < e0                         # rien ne revient : plus mince
    T = _essai(e, ab.retirer(cfg20, f["gradient"]))[2].T[-200]
    assert np.ptp(T) < 1.0                                                            # température uniforme


def _faux(codes, v):
    return {"pieces": {c: {m: v[i] for m in ab.MESURES} for i, c in enumerate(codes)}}


def test_verdicts():
    """Mêmes erreurs : sans effet ; +50 % partout : indispensable ; +10 % : utile ; −20 % : gênante."""
    codes = [f"P{i}.{j}" for i in range(18) for j in range(3)]
    planche = {c: c.split(".")[0] for c in codes}
    v = np.random.default_rng(1).uniform(0.05, 0.15, len(codes))
    for k, attendu in ((1.0, "sans effet"), (1.5, "indispensable"), (1.1, "utile"), (0.8, "gênante")):
        assert ab.juger(_faux(codes, k * v), _faux(codes, v), planche)["verdict"] == attendu
    # une seule planche très mauvaise ne suffit pas à conclure
    w = v.copy()
    w[:3] *= 3
    assert ab.juger(_faux(codes, w), _faux(codes, v), planche)["verdict"] == "sans effet"


def test_retrait_groupe(config):
    b = ab.brique("profil+radiale+collage")
    c = ab.retirer(config, b[4])
    assert not c["modele"]["profil_humidite_initial"] and not c["modele"]["diffusion_radiale"]
    assert entree(c["materiau"], ab.KC)["valeur"] == 1.0 and entree(c["materiau"], ab.KC)["fige"]
