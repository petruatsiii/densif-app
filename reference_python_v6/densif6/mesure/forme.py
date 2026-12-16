"""Critères de FORME : les mêmes indicateurs (indicateurs.py) calculés sur la courbe prévue et sur la
courbe mesurée, pour juger un modèle sur sa forme et pas seulement sur l'écart moyen.

  E_app      module apparent (partie élastique)            écart en log10
  σ_y        limite élastique (méthode des tangentes)      écart en log10
  σ_pl       contrainte de plateau (ε 0.10-0.30)           écart en log10
  pente_pl   pente du plateau / σ_pl (courbure du plateau)  écart absolu (sans unité)
  ε_D        début de densification (efficacité max)       écart absolu
  remontee   raideur de la densification (E4f) :           écart en log10
             log10(σ(ε_f)/σ_pl), ε_f = fin commune des deux courbes (≤ 0.55)
Partie élastique (E4g), sur une grille fine ε < 0.15, pente locale sur Δε = 0.005 :
  E_el       pente élastique maximale (ε < 0.08)             écart en log10
  sigma_coude contrainte où la pente retombe à 50 % de E_el  écart en log10
  eps_coude  déformation correspondante, moins la mise en contact (pied de la droite élastique)   écart absolu
  larg_coude largeur du coude : pente de 80 % à 20 % de E_el   écart absolu
"""
from __future__ import annotations

import numpy as np

from . import indicateurs as ind

CRITERES = ("E_app", "sigma_y", "sigma_pl", "pente_rel", "eps_D", "remontee", "E_el", "sigma_coude", "eps_coude", "larg_coude")
EPS_FIN = 0.55


def elastique(eps, sig) -> dict:
    """Indicateurs de la partie élastique (E4g) : pente, coude, mise en contact."""
    eps, sig = np.asarray(eps, float), np.asarray(sig, float)
    fin = min(0.15, float(eps[-1]))
    g = np.linspace(0.0, fin, 601)
    s = np.interp(g, eps, sig)
    k = max(3, int(round(0.005 / (g[1] - g[0]))))
    # pente locale par moindres carrés glissants (fenêtre de k points)
    x = np.lib.stride_tricks.sliding_window_view(g, k)
    y = np.lib.stride_tricks.sliding_window_view(s, k)
    xm, ym = x.mean(1, keepdims=True), y.mean(1, keepdims=True)
    sl = ((x - xm) * (y - ym)).sum(1) / ((x - xm) ** 2).sum(1)
    gc = xm[:, 0]
    nan = {"E_el": float("nan"), "sigma_coude": float("nan"), "eps_coude": float("nan"), "larg_coude": float("nan")}
    zone = gc < 0.08
    if not zone.any():
        return nan
    i0 = int(np.argmax(np.where(zone, sl, -np.inf)))
    E = float(sl[i0])
    pied = float(gc[i0] - ym[i0, 0] / E)

    def premier(fr):
        j = np.nonzero(sl[i0:] < fr * E)[0]
        return float(gc[i0 + j[0]]) if len(j) else float("nan")
    e80, e50, e20 = premier(0.8), premier(0.5), premier(0.2)
    return {"E_el": E, "sigma_coude": float(np.interp(e50, g, s)) if e50 == e50 else float("nan"),
            "eps_coude": e50 - pied, "larg_coude": e20 - e80}


def indicateurs_courbe(eps, sig, cfg) -> dict:
    r = ind.indicateurs_charge(np.asarray(eps), np.asarray(sig), cfg)
    return {"E_app": r["E_app_MPa"], "sigma_y": r["sigma_y_MPa"], "sigma_pl": r["sigma_pl_MPa"],
            "pente_rel": r["pente_pl_MPa"] / r["sigma_pl_MPa"], "eps_D": r["eps_D"], **elastique(eps, sig)}


def ecarts_forme(eps_p, sig_p, eps_m, sig_m, cfg) -> dict:
    p, m = indicateurs_courbe(eps_p, sig_p, cfg), indicateurs_courbe(eps_m, sig_m, cfg)
    ef = min(EPS_FIN, float(np.max(eps_p)) - 0.005, float(np.max(eps_m)) - 0.005)
    for d, e, s in ((p, eps_p, sig_p), (m, eps_m, sig_m)):
        d["remontee"] = float(np.log10(np.interp(ef, e, s) / d["sigma_pl"])) if d["sigma_pl"] > 0 else float("nan")
    out = {}
    for k in CRITERES:
        if k in ("E_app", "sigma_y", "sigma_pl", "E_el", "sigma_coude"):
            out[k] = float(np.log10(p[k] / m[k])) if p[k] > 0 and m[k] > 0 else float("nan")
        else:
            out[k] = float(p[k] - m[k])
    return out


def synthese(lignes: list[dict]) -> dict:
    """RMS et biais de chaque critère sur un ensemble de pièces (clé 'forme' de chaque ligne)."""
    out = {}
    for k in CRITERES:
        v = np.array([l["forme"][k] for l in lignes if np.isfinite(l["forme"][k])])
        out[k] = {"rms": float(np.sqrt(np.mean(v ** 2))) if len(v) else float("nan"),
                  "biais": float(np.mean(v)) if len(v) else float("nan"), "n": int(len(v))}
    return out


def plancher(lignes: list[dict], cfg) -> dict:
    """E4g : plancher de chaque critère = écart RMS d'une pièce à la moyenne des pièces des AUTRES planches de son
    groupe (même définition que le critère, sur les seules mesures). Aucun modèle piloté par les conditions
    initiales ne peut faire mieux : c'est la dispersion naturelle du bois."""
    mes = []
    for o in lignes:
        f = indicateurs_courbe(o["eps_mes"], o["sig_mes"], cfg)
        e, s = np.asarray(o["eps_mes"]), np.asarray(o["sig_mes"])
        ef = min(EPS_FIN, float(e[-1]) - 0.005)
        f["remontee"] = float(np.log10(np.interp(ef, e, s) / f["sigma_pl"])) if f["sigma_pl"] > 0 else float("nan")
        mes.append((o["groupe"], o["code"].split(".")[0], f))
    out = {}
    for k in CRITERES:
        err = []
        for g, ech, f in mes:
            v = [q[k] for gg, ee, q in mes if gg == g and ee != ech and q[k] == q[k] and (q[k] > 0 or k not in _LOG)]
            if f[k] != f[k] or not v or (k in _LOG and f[k] <= 0):
                continue
            err.append(np.log10(f[k]) - np.mean(np.log10(v)) if k in _LOG else f[k] - np.mean(v))
        out[k] = float(np.sqrt(np.mean(np.square(err)))) if err else float("nan")
    return out


_LOG = ("E_app", "sigma_y", "sigma_pl", "E_el", "sigma_coude")
