"""E2 : prédiction de NIVEAU 0 (aucun paramètre ajusté) des indicateurs du chargement,
avec la loi d'une couche et la thermique d'E1.

Pour chaque pièce à 20 mm/min :
  E_app prévu   : couches en série au début de la charge (profil thermique d'E1 à t = 0,
                  après la mise en place) : 1/E = moyenne des 1/E_i(T_i, M) ;
  σ_pl prévu    : moyenne, sur ε ∈ [0.10, 0.30], de σ_c à la température du front
                  d'effondrement (🟠, E1) — les couches chaudes cèdent d'abord ;
  ε_D prévu     : maximum d'efficacité de la loi de densification (indépendant de T) ;
  σ_c/E* prévu  : indépendant de Es (test du mécanisme).
Variantes testées (sans ajustement) : matrice Reuss / Voigt, effondrement flambement / plastique.
"""
from __future__ import annotations

import collections
import copy

import numpy as np

from ..configuration import valeur
from ..mecanique import densification, effondrement, loi_couche
from ..thermique import simulation as si

VARIANTES = [("reuss", "flambement"), ("reuss", "plastique"), ("voigt", "flambement"), ("voigt", "plastique")]


def _mat_litterature(mat: dict) -> dict:
    """Niveau 0 = zéro calibration : α de Gibson–Ashby (littérature), pas la valeur calibrée."""
    m = copy.deepcopy(mat)
    a = m["solide_cellulaire"]["alpha_densification"]
    a["valeur"] = a.get("valeur_litterature", 1.4)
    return m


def _modele_variante(modele: dict, matrice: str, meca: str) -> dict:
    m = copy.deepcopy(modele)
    m.setdefault("paroi", {})["matrice"] = matrice
    m["paroi"]["loi"] = "constituants"   # le niveau 0 reste « zéro calibration »
    m["effondrement"] = meca
    return m


def predire_piece(l: dict, config: dict, modele: dict, hist=None) -> dict:
    mat, proj = config["materiau"], config["projet"]
    e = l["essai"]
    rr = e.rho0 / valeur(mat, "rho_paroi")
    hist = hist or si.simuler(e, config, t_fin_s=l["t_charge_s"])
    T0 = hist.a_l_instant(0.0)
    E_i = np.array([loi_couche.etat(T, e.M0_pct, rr, mat, modele).E_MPa for T in T0])
    lo, hi = proj["indicateurs"]["plateau_eps"]
    eps = np.linspace(lo, hi, 5)
    Tf = si.T_front(e, hist, eps, float(densification.eps_D(rr, mat)), len(T0))
    s_c = [loi_couche.etat(T, e.M0_pct, rr, mat, modele).sigma_c_MPa for T in Tf]
    return {"E_app_prevu": float(1.0 / np.mean(1.0 / E_i)), "sigma_pl_prevu": float(np.mean(s_c)),
            "eps_D_prevu": densification.eps_efficacite_max(rr, _mat_litterature(mat)),
            "rapport_prevu": float(effondrement.rapport_contrainte_module(rr, mat, modele.get("effondrement", "flambement")))}


def niveau0(R: dict, config: dict, journal=print) -> dict:
    A = R["lignes_v20"]
    hist = {l["code"]: si.simuler(l["essai"], config, t_fin_s=l["t_charge_s"]) for l in A}
    out = {"variantes": {}}
    for mat_, meca in VARIANTES:
        mod = _modele_variante(config["modele"], mat_, meca)
        lignes = []
        for l in A:
            p = predire_piece(l, config, mod, hist[l["code"]])
            lignes.append({**{k: l[k] for k in ("code", "conditions", "H", "T_plateaux_C", "M0_pct", "E_app_MPa",
                                                "sigma_pl_MPa", "eps_D", "sigma_y_MPa")}, **p})
        G = collections.defaultdict(list)
        for x in lignes:
            G[(x["H"], x["T_plateaux_C"])].append(x)
        grp = {k: {c: float(np.nanmean([x[c] for x in v])) for c in
                   ("E_app_MPa", "E_app_prevu", "sigma_pl_MPa", "sigma_pl_prevu", "eps_D", "eps_D_prevu", "M0_pct")}
               | {"rapport_mesure": float(np.mean([x["sigma_pl_MPa"] / x["E_app_MPa"] for x in v])),
                  "rapport_prevu": v[0]["rapport_prevu"], "n": len(v)}
               for k, v in sorted(G.items())}
        err = lambda a, b: float(np.sqrt(np.mean(np.log10([x[a] / x[b] for x in lignes]) ** 2)))
        out["variantes"][f"{mat_} / {meca}"] = {"lignes": lignes, "groupes": grp,
                                                 "rms_log_E": err("E_app_prevu", "E_app_MPa"),
                                                 "rms_log_sigma": err("sigma_pl_prevu", "sigma_pl_MPa")}
        journal(f"  niveau 0, matrice {mat_}, {meca} : écart RMS log10 E {out['variantes'][f'{mat_} / {meca}']['rms_log_E']:.2f}, "
                f"σ_pl {out['variantes'][f'{mat_} / {meca}']['rms_log_sigma']:.2f}")
    # Es « mesuré » : ce que la paroi devrait valoir pour que le nid d'abeille donne E_app (🟣, aucun ajustement)
    mat = config["materiau"]
    CE = valeur(mat, "solide_cellulaire.C_module")
    rs = valeur(mat, "rho_paroi")
    G = collections.defaultdict(list)
    for l in A:
        G[(l["H"], l["T_plateaux_C"])].append(l["E_app_MPa"] / (CE * (l["rho0"] / rs) ** 3))
    out["Es_implique"] = {k: float(np.mean(v)) for k, v in sorted(G.items())}
    return out
