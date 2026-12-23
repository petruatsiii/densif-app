"""Calibration du v6 par mécanisme : chaque constante est ajustée sur la partie de l'essai qu'elle gouverne.

Étapes (config/projet.json → calibration.etapes), sur les seules presses de la phase A (pièces du pli) :
  charge    seuil de la paroi σ_y,−100 et rapport caoutchouc/vitreux de la paroi : courbes de chargement ;
  maintien  volume d'activation V*, mécanosorption μ, temps de fixation : relaxation des maintiens r(t) ;
  (l'ouverture n'a AUCUNE constante propre : elle est prévue avec la fixation calibrée sur les maintiens).
Les étapes sont enchaînées en « tours » (2 par défaut) car elles interagissent peu mais pas zéro.
Toutes les constantes sont ajustées en échelle logarithmique, entre les bornes « plage » de materiau_v6.json.
Une constante marquée « fige » ou MES n'est jamais ajustée.
"""
from __future__ import annotations

import copy

import numpy as np
from scipy.optimize import least_squares

from ..avancement import Avancement
from ..configuration import entree, est_fige, valeur
from ..analyse import evaluation as ev
from ..resolution.simulation import config_avec


ECHELLES = {"charge": 0.07, "maintien": 0.04, "ouverture": 0.30}


def residus(lignes: list[dict], partie: str, echelles: dict | None = None) -> np.ndarray:
    if partie == "ensemble":
        # essai entier : chaque bloc est divisé par son échelle (dispersion entre planches pour la courbe, log10, et
        # l'épaisseur, mm ; erreur typique des maintiens) et par √n : les trois blocs pèsent autant, quel que soit
        # leur nombre de points
        ech = {**ECHELLES, **(echelles or {})}
        B = [residus(lignes, k) / ech[k] for k in ("charge", "maintien", "ouverture")]
        return np.concatenate([b / np.sqrt(len(b)) for b in B if len(b)])
    if partie == "charge":
        return np.concatenate([o["ecarts_courbe"] for o in lignes])
    if partie == "maintien":
        r = [o["r_prevu"] - o["r_mesure"] for o in lignes if "r_prevu" in o]
        return np.concatenate(r) if r else np.zeros(0)
    if partie == "ouverture":
        return np.array([o["ecart_mm"] for o in lignes if o.get("ecart_mm") is not None])
    raise ValueError(partie)


PARTIES = {"charge": ("courbe",), "maintien": ("courbe", "maintien"), "ouverture": ("courbe", "maintien", "ouverture"),
           "ensemble": ("courbe", "maintien", "ouverture")}


def calibrer_etape(essais, config: dict, etape: dict, journal=print) -> dict:
    noms = [n for n in etape["parametres"] if not est_fige(config["materiau"], n)]
    if not noms:
        return {"params": {}, "rms": float("nan")}
    partie = etape["nom"]
    E = [e for e in essais if partie != "maintien" or ev.a_maintien(e)]
    lo = np.log([entree(config["materiau"], n)["plage"][0] for n in noms])
    hi = np.log([entree(config["materiau"], n)["plage"][1] for n in noms])
    x0 = np.clip(np.log([valeur(config["materiau"], n) for n in noms]), lo + 1e-6, hi - 1e-6)
    av = Avancement(None, f"calibration « {partie} » ({', '.join(n.split('.')[-1] for n in noms)}, {len(E)} pièces)",
                    journal)
    meilleur = {"rms": np.inf}

    def f(x):
        cfg = config_avec(config, dict(zip(noms, np.exp(x))))
        L = ev.evaluer(E, cfg, PARTIES[partie])
        r = residus(L, partie, config["projet"]["calibration"].get("echelles"))
        q = float(np.sqrt(np.sum(r ** 2) / 3)) if partie == "ensemble" else float(np.sqrt(np.mean(r ** 2)))
        if q < meilleur["rms"]:
            meilleur.update(rms=q, x=x.copy())
        av.pas(", ".join(f"{n.split('.')[-1]} = {v:.4g}" for n, v in zip(noms, np.exp(x))) + f" ; RMS {q:.4f}")
        return r

    o = least_squares(f, x0, bounds=(lo, hi), x_scale="jac", diff_step=2e-3, max_nfev=40, xtol=1e-4, ftol=1e-5)
    x = meilleur.get("x", o.x)
    # incertitude relative de chaque constante (linéarisation)
    try:
        s2 = float(o.fun @ o.fun) / max(len(o.fun) - len(x), 1)
        cov = np.linalg.inv(o.jac.T @ o.jac) * s2
        u = np.sqrt(np.diag(cov))
        cor = cov / np.outer(u, u)
    except np.linalg.LinAlgError:
        u, cor = np.full(len(x), np.nan), None
    bute = [n for n, xi, l, h in zip(noms, x, lo, hi) if min(xi - l, h - xi) < 1e-3]
    return {"params": dict(zip(noms, np.exp(x).tolist())), "incertitude_rel": dict(zip(noms, u.tolist())),
            "correlation": cor.tolist() if cor is not None else None, "rms": meilleur["rms"], "en_butee": bute,
            "n_pieces": len(E), "jacobien": o.jac.tolist()}


def calibrer(essais, config: dict, journal=print) -> dict:
    """Toutes les étapes, en tours. Renvoie les constantes et le détail de chaque étape."""
    cal = config["projet"]["calibration"]
    cfg = copy.deepcopy(config)
    hist = []
    for tour in range(cal.get("tours", 2)):
        for et in cal["etapes"]:
            journal(f"  tour {tour + 1}, étape « {et['nom']} »")
            r = calibrer_etape(essais, cfg, et, journal)
            cfg = config_avec(cfg, r["params"])
            hist.append({"tour": tour + 1, "etape": et["nom"], **{k: v for k, v in r.items() if k != "jacobien"}})
            journal("    " + ", ".join(f"{n.split('.')[-1]} = {v:.4g}" for n, v in r["params"].items())
                    + f" ; RMS {r['rms']:.4f}" + (f" ; EN BUTÉE : {r['en_butee']}" if r.get("en_butee") else ""))
    params = {}
    for h in hist:
        params.update(h["params"])
    return {"params": params, "etapes": hist}
