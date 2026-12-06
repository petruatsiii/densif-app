"""Calibration de la viscosité sur les MAINTIENS (E4) et validation sur l'effet de VITESSE (phase B).

Maintien : relaxation r(t) = σ(t)/σ(fin de charge), mesurée et prévue, sur une grille logarithmique de
1 s à min(250 s, durée du maintien). L'écart est linéaire en r (les fins de relaxation, 0.1–0.3, comptent
autant que le début). Seul C est calibré ; le squelette (Es_v, κ, α) reste celui calibré sur les courbes.

Vitesse : pour chaque échantillon de la phase B (même planche, 2 / 20 / 200 mm/min), log10(σ200/σ2) à
ε = 0.10, 0.20, 0.30, mesuré et prévu. Jamais utilisé en calibration.
"""
from __future__ import annotations

import copy
from collections import defaultdict

import numpy as np
from scipy.optimize import least_squares

from ..analyse import indicateurs as ind
from ..configuration import entree, valeur
from ..resolution import integrateur

CHEMIN_C = "viscosite.C"
T_MAX_S = 250.0
EPS_VITESSE = (0.10, 0.20, 0.30)


def _cfg(config: dict, C: float) -> dict:
    cfg = copy.deepcopy(config)
    entree(cfg["materiau"], CHEMIN_C)["valeur"] = float(C)
    return cfg


def avec_maintien(lignes: list[dict]) -> list[dict]:
    out = []
    for l in lignes:
        e = l["essai"]
        if e.t_maintien_min > 0 and e.courbe is not None and e.courbe.duree_maintien_s > 30.0:
            out.append(l)
    return out


def relaxation_mesuree(e, grille: np.ndarray) -> np.ndarray:
    c = e.courbe
    i0, i1 = c.i_fin_charge, c.i_ouverture
    t = c.t[i0:i1 + 1] - c.t[i0]
    return np.interp(grille, t, c.F[i0:i1 + 1] / c.F[i0])


def t_max_s(config: dict | None) -> float:
    """Fin de la fenêtre des maintiens (projet.calibration_courbes.t_max_maintien_s). E6 : 600 s (toute la durée
    des maintiens de 10 min) ; avant E6 : 250 s."""
    if config is None:
        return T_MAX_S
    return float(config["projet"]["calibration_courbes"].get("t_max_maintien_s", T_MAX_S))


def grille_temps(e, t_max: float | None = None) -> np.ndarray:
    return np.logspace(0.0, np.log10(min(t_max or T_MAX_S, e.courbe.duree_maintien_s - 1.0)), 15)


def relaxation_prevue(e, cfg: dict) -> tuple[np.ndarray, np.ndarray, object]:
    r = integrateur.simuler_charge(e, cfg, avec_maintien=True)
    return r.t_maintien_s, r.sigma_maintien_MPa / r.sigma_MPa[-1], r


def ecarts(lignes: list[dict], cfg: dict) -> np.ndarray:
    out = []
    for l in lignes:
        e = l["essai"]
        g = grille_temps(e, t_max_s(cfg))
        t, r, _ = relaxation_prevue(e, cfg)
        out.append(np.interp(g, t, r) - relaxation_mesuree(e, g))
    return np.concatenate(out)


def calibrer(lignes: list[dict], config: dict, journal=print) -> dict:
    lm = avec_maintien(lignes)
    lo, hi = (np.log(v) for v in entree(config["materiau"], CHEMIN_C)["plage_litterature"])
    x0 = np.clip(np.log(valeur(config["materiau"], CHEMIN_C)), lo + 1e-6, hi - 1e-6)
    from ..avancement import Avancement
    journal(f"    calibration de C : {len(lm)} maintiens par évaluation, en général 10 à 20 évaluations")
    av = Avancement(None, "calibration C", journal)

    def res(x):
        r = ecarts(lm, _cfg(config, float(np.exp(x[0]))))
        av.pas(f"C = {np.exp(x[0]):.4g}, RMS {np.sqrt(np.mean(r ** 2)):.4f}")
        return r
    o = least_squares(res, [x0], bounds=([lo], [hi]), x_scale="jac", diff_step=1e-3)
    C = float(np.exp(o.x[0]))
    s2 = float(o.fun @ o.fun) / max(len(o.fun) - 1, 1)
    try:
        sd = float(np.sqrt(s2 / float(o.jac[:, 0] @ o.jac[:, 0])))
    except (ZeroDivisionError, FloatingPointError):
        sd = float("nan")
    journal(f"    C = {C:.4g} ± {100 * sd:.0f} % ; RMS sur r(t) {np.sqrt(s2):.3f} ({len(lm)} maintiens)")
    return {"C": C, "incertitude_rel": sd, "rms_r": float(np.sqrt(s2)), "n_pieces": len(lm),
            "sur_borne": min(o.x[0] - lo, hi - o.x[0]) < 1e-3}


def evaluer(lignes: list[dict], config: dict, C: float | None = None) -> dict:
    cfg = config if C is None else _cfg(config, C)
    out = []
    for l in avec_maintien(lignes):
        e = l["essai"]
        g = grille_temps(e, t_max_s(cfg))
        t, r, _ = relaxation_prevue(e, cfg)
        rp, rm = np.interp(g, t, r), relaxation_mesuree(e, g)
        out.append({"code": e.code, "conditions": l["conditions"], "groupe": (e.H, e.T_plateaux_C), "t": g,
                    "r_prevu": rp, "r_mesure": rm, "rms": float(np.sqrt(np.mean((rp - rm) ** 2))),
                    "biais": float(np.mean(rp - rm))})
    return {"lignes": out, "rms_moyen": float(np.mean([o["rms"] for o in out])) if out else float("nan"),
            "biais_moyen": float(np.mean([o["biais"] for o in out])) if out else float("nan")}


def series_vitesse(essais) -> dict:
    """{échantillon : {v : essai}} pour les échantillons testés à plusieurs vitesses, sans maintien."""
    S = defaultdict(dict)
    for e in essais:
        if e.utilisable and e.courbe is not None and e.t_maintien_min == 0:
            S[e.echantillon][e.v_mm_min] = e
    return {k: v for k, v in S.items() if len(v) >= 3 and min(v) < 5 and max(v) > 100}


def evaluer_vitesse(essais, config: dict, C: float | None = None) -> list[dict]:
    cfg = config if C is None else _cfg(config, C)
    out = []
    for ech, par_v in sorted(series_vitesse(essais).items()):
        lent, rapide = par_v[min(par_v)], par_v[max(par_v)]
        mes, prev = {}, {}
        for nom, e in (("lent", lent), ("rapide", rapide)):
            em, sm = ind.courbe_charge(e, config["projet"]["mesure"])
            dt = 0.01 if e.v_mm_min > 100 else None
            r = integrateur.simuler_charge(e, cfg, dt=dt)
            mes[nom] = np.interp(EPS_VITESSE, em, sm)
            prev[nom] = np.interp(EPS_VITESSE, r.eps_bois, r.sigma_MPa)
        out.append({"echantillon": ech, "H": lent.H, "T": lent.T_plateaux_C, "v": (min(par_v), max(par_v)),
                    "mesure": np.log10(mes["rapide"] / mes["lent"]), "prevu": np.log10(prev["rapide"] / prev["lent"])})
    return out
