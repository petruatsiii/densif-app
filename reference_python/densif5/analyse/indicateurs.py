"""Indicateurs mesurés sur chaque courbe, avec des définitions FIGÉES
(les mêmes serviront à comparer modèle et mesure).

Mesure (config/projet.json, bloc « mesure ») :
  contrainte nominale σ = F / (L0 W0) ; option « corrigee » : W(ε) interpolée
  linéairement entre W0 et la largeur mesurée après essai.
  déformation nominale ε = course_bois / e0 ; option « vraie » : -ln(1 - ε).

Indicateurs du chargement :
  E_app      module apparent : plus grande pente de σ(ε) sur une fenêtre glissante
             Δε = 0.01, pour ε < 0.08 (exclut la mise en contact). Dépend de la
             raideur machine supposée.
  σ_pl       contrainte de plateau : moyenne de σ pour ε ∈ [0.10, 0.30] (définition v4).
  pente_pl   pente dσ/dε du plateau sur la même fenêtre (durcissement).
  σ_y, ε_y   seuil par la méthode des tangentes : intersection de la droite
             élastique (fenêtre de E_app) et de la droite du plateau.
  ε_D        début de densification par le maximum d'efficacité énergétique
             η(ε) = W(ε) / σ(ε), W = ∫σ dε (Avalle, Belingardi & Montanini 2001,
             Int. J. Impact Eng. 25:455-472). « non atteint » si le maximum est au
             bout de la courbe.
  σ_max      contrainte en fin de charge ; W_tot énergie de compression (MJ/m3).
Maintien (si maintien > 0) :
  r1, r10, r100   F(t)/F0 à 1, 10, 100 s après la fin de charge.
  t_demi          temps pour F = F0/2 ; chute = 1 - F(ouverture)/F0.
  s_log           pente -d(F/F0)/d(log10 t) entre 1 et 100 s.
  n_puiss, tau    ajustement F/F0 = (1 + t/τ)^(-n) (loi puissance).
Ouverture :
  k_sys      raideur du système (machine + bois) au début de la remontée, depuis
             la course BRUTE : 1/k_sys = 1/k_machine + 1/k_bois, donc
             k_machine >= k_sys (borne inférieure).
  retour     épaisseur au pied à coulisse - épaisseur minimale sous presse.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import curve_fit

from ..donnees.essai import Essai


def courbe_charge(e: Essai, mesure: dict) -> tuple[np.ndarray, np.ndarray]:
    """(ε, σ en MPa) pendant la charge, selon les définitions de mesure."""
    c = e.courbe
    i = c.i_fin_charge + 1
    eps = c.d_bois[:i] / e.e0_mm
    if mesure.get("deformation") == "vraie":
        eps = -np.log(np.clip(1.0 - eps, 1e-6, None))
    W = np.full(i, e.W0_mm)
    if mesure.get("contrainte") == "corrigee" and e.W_apres_mm:
        frac = np.clip(c.d_bois[:i] / max(c.d_bois[:i].max(), 1e-9), 0, 1)
        W = e.W0_mm + (e.W_apres_mm - e.W0_mm) * frac
    sig = c.F[:i] / (e.L0_mm * W)
    if mesure.get("compensation_pied"):
        eps, sig = compenser_pied(eps, sig)
    return eps, sig


def pied_de_courbe(eps, sig, eps_max: float = 0.08, fenetre: float = 0.005) -> float:
    """Mise en contact (« toe ») : abscisse où la droite de plus grande pente coupe σ = 0 (pente locale par
    moindres carrés sur Δε = fenetre, ε < eps_max). 🔵 compensation du pied, ASTM D695 annexe."""
    eps, sig = np.asarray(eps, float), np.asarray(sig, float)
    fin = min(eps_max + fenetre, float(eps[-1]))
    if fin <= fenetre:
        return 0.0
    g = np.linspace(0.0, fin, 401)
    s = np.interp(g, eps, sig)
    k = max(3, int(round(fenetre / (g[1] - g[0]))))
    x = np.lib.stride_tricks.sliding_window_view(g, k)
    y = np.lib.stride_tricks.sliding_window_view(s, k)
    xm, ym = x.mean(1), y.mean(1)
    sl = ((x - xm[:, None]) * (y - ym[:, None])).sum(1) / ((x - xm[:, None]) ** 2).sum(1)
    j = int(np.argmax(sl))
    return float(xm[j] - ym[j] / sl[j]) if sl[j] > 0 else 0.0


def compenser_pied(eps, sig, borne: float = 0.01):
    """E4g : décale le zéro de déformation au pied de la droite élastique (mise en contact : planéité,
    parallélisme, rattrapage de jeu ; ce n'est pas le comportement du bois). Pied borné à [0, borne]."""
    p = min(max(pied_de_courbe(eps, sig), 0.0), borne)
    if p <= 0:
        return eps, sig
    e2 = np.asarray(eps, float) - p
    m = e2 > 0
    return np.concatenate([[0.0], e2[m]]), np.concatenate([[0.0], np.asarray(sig, float)[m]])


def _pente(x, y):
    if len(x) < 3:
        return float("nan"), float("nan")
    A = np.vstack([x, np.ones_like(x)]).T
    (a, b), *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(a), float(b)


def indicateurs_charge(eps, sig, cfg: dict) -> dict:
    out = {}
    dw, emax = cfg["fenetre_module_eps"], cfg["eps_max_module"]
    best = (-1.0, 0.0, 0.0)
    for e_deb in np.arange(0.0, emax - dw, dw / 4):
        m = (eps >= e_deb) & (eps <= e_deb + dw)
        a, b = _pente(eps[m], sig[m])
        if a == a and a > best[0]:
            best = (a, b, e_deb)
    out["E_app_MPa"], b_el = best[0], best[1]
    lo, hi = cfg["plateau_eps"]
    m = (eps >= lo) & (eps <= hi)
    out["sigma_pl_MPa"] = float(np.mean(sig[m])) if m.any() else float("nan")
    a_pl, b_pl = _pente(eps[m], sig[m])
    out["pente_pl_MPa"] = a_pl
    if out["E_app_MPa"] > a_pl:
        ey = (b_pl - b_el) / (out["E_app_MPa"] - a_pl)
        out["eps_y"], out["sigma_y_MPa"] = ey, a_pl * ey + b_pl
    else:
        out["eps_y"] = out["sigma_y_MPa"] = float("nan")
    out["eps_max"], out["sigma_max_MPa"] = float(eps[-1]), float(sig[-1])
    W = np.concatenate([[0.0], np.cumsum(0.5 * (sig[1:] + sig[:-1]) * np.diff(eps))])
    out["W_tot_MJ_m3"] = float(W[-1])
    ok = eps > 0.05
    eta = np.where(ok & (sig > 0), W / np.where(sig > 0, sig, 1), 0.0)
    i = int(np.argmax(eta))
    out["eps_D"] = float(eps[i]) if eps[i] < eps[-1] - 0.01 else float("nan")
    out["eps_D_atteint"] = bool(eps[i] < eps[-1] - 0.01)
    return out


def _loi_puissance(t, n, tau):
    return (1.0 + t / tau) ** (-n)


def indicateurs_maintien(e: Essai, cfg: dict) -> dict:
    c = e.courbe
    out = {}
    if e.t_maintien_min <= 0 or c.duree_maintien_s < 5.0:
        return out
    i0, i1 = c.i_fin_charge, c.i_ouverture
    t = c.t[i0:i1 + 1] - c.t[i0]
    r = c.F[i0:i1 + 1] / c.F[i0]
    for ts in cfg["temps_relaxation_s"]:
        out[f"r{ts:g}"] = float(np.interp(ts, t, r)) if ts <= t[-1] else float("nan")
    j = np.argmax(r <= 0.5)
    out["t_demi_s"] = float(t[j]) if r[j] <= 0.5 else float("nan")
    out["chute"] = float(1.0 - r[-1])
    m = (t >= 1.0) & (t <= 100.0)
    a, _ = _pente(np.log10(t[m]), r[m])
    out["s_log"] = -a
    m = t > 0
    try:
        (n, tau), _ = curve_fit(_loi_puissance, t[m], r[m], p0=(0.3, 1.0), bounds=([1e-3, 1e-3], [5.0, 1e3]))
        out["n_puiss"], out["tau_puiss_s"] = float(n), float(tau)
        out["rms_puiss"] = float(np.sqrt(np.mean((_loi_puissance(t[m], n, tau) - r[m]) ** 2)))
    except (RuntimeError, ValueError):
        out["n_puiss"] = out["tau_puiss_s"] = out["rms_puiss"] = float("nan")
    return out


def indicateurs_ouverture(e: Essai, cfg: dict) -> dict:
    c = e.courbe
    out = {}
    i0 = c.i_ouverture
    F0 = c.F[i0]
    if F0 > 1000.0:
        # début de la remontée : de F0 à 0.5 F0, course BRUTE (machine + bois)
        j = i0 + 1
        while j < len(c.F) and c.F[j] > 0.5 * F0:
            j += 1
        if j - i0 >= 3:
            a, _ = _pente(c.d[i0:j], c.F[i0:j])
            out["k_sys_kN_mm"] = a / 1000.0 if a > 0 else float("nan")
    e_min = e.e0_mm - c.d_bois[i0]
    out["e_min_presse_mm"] = float(e_min)
    if e.e_apres_mm:
        out["retour_mm"] = float(e.e_apres_mm - e_min)
    return out


def tous(e: Essai, projet: dict) -> dict:
    """Tous les indicateurs d'un essai utilisable."""
    eps, sig = courbe_charge(e, projet["mesure"])
    out = indicateurs_charge(eps, sig, projet["indicateurs"])
    out.update(indicateurs_maintien(e, projet["indicateurs"]))
    out.update(indicateurs_ouverture(e, projet["indicateurs"]))
    out["F_max_kN"] = float(e.courbe.F.max() / 1000.0)
    return out
