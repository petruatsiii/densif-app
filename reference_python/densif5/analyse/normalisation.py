"""Tests de normalisation (E0) : les indicateurs se regroupent-ils sur une courbe
maîtresse quand on les exprime en fonction de T* = T - Tg(M) ?

Pour chaque essai à 20 mm/min on calcule plusieurs « candidats » :
  température : T_init (température initiale de la pièce, le cœur s'écrase à
                peu près à cette température si la chaleur n'a pas le temps de
                pénétrer) ou T_front (🟠 température du front d'effondrement,
                voir thermique/estimation_analytique.py) ;
  Tg          : lignine ou hémicelluloses (Kwei), eau « bois » ou « partage » ;
                lignine Gordon-Taylor v4 pour comparaison ;
  densité     : σ / (ρ0/ρs)^n, n = 0 (aucune), 2 (rotules plastiques), 3
                (flambement élastique) — 🔵 Gibson & Ashby 1997.
Qualité du regroupement : on ajuste log10(σ normalisée) = polynôme de degré 2
en T* et on mesure l'écart-type des résidus (en log10 : 0.05 ≈ ±12 %).
Plus il est petit, mieux T* « explique » les différences entre pièces.
"""
from __future__ import annotations

import itertools

import numpy as np

from ..configuration import valeur
from ..materiau import proprietes_thermiques as pt
from ..materiau import tg
from ..thermique import estimation_analytique as th

ALPHA_GA = 1.4   # 🔵 Gibson & Ashby 1997 : ε_D = 1 - 1.4 ρ*/ρs (page à relever)


def variables_essai(e, ind: dict, config: dict) -> dict:
    """Variables physiques d'un essai pour la normalisation."""
    mat, modele, proj = config["materiau"], config["modele"], config["projet"]
    rho_s = valeur(mat, "rho_paroi")
    rr = e.rho0 / rho_s
    a = pt.diffusivite(e.rho0, e.M0_pct, 0.5 * (e.T_initiale_C + e.T_plateaux_C), mat)
    eps_D = 1.0 - ALPHA_GA * rr
    lo, hi = proj["indicateurs"]["plateau_eps"]
    eps_pl = np.linspace(lo, hi, 9)
    T_front = float(np.mean(th.T_front_effondrement(eps_pl, e.e0_mm, e.v_mm_min, a, eps_D,
                                                    e.T_initiale_C, e.T_plateaux_C)))
    t_fin = 0.6 * e.e0_mm / (e.v_mm_min / 60.0)
    out = {"rho_rel": rr, "a_m2_s": a, "eps_D_GA": eps_D, "t_charge_s": t_fin, "T_front_analytique_C": T_front}
    if modele.get("thermique", "analytique_plaque") == "volumes_finis":
        from ..thermique import simulation as si
        n = proj["numerique"]["n_couches"]
        hist = si.simuler(e, config, t_fin_s=t_fin)
        T_fin = hist.T_C[-1]
        out["T_front_C"] = float(np.mean(si.T_front(e, hist, eps_pl, eps_D, n)))
        out["T_coeur_fin_charge_C"] = float(T_fin[n // 2])
        out["T_moy_fin_charge_C"] = float(np.mean(T_fin))
        out["T_bas_debut_charge_C"] = float(hist.a_l_instant(0.0)[0])
        out["T_haut_debut_charge_C"] = float(hist.a_l_instant(0.0)[-1])
        out["_T_fin_charge"] = T_fin
    else:
        out["T_front_C"] = T_front
        out["T_coeur_fin_charge_C"] = float(th.temperature(np.array([0.5]), t_fin, e.e0_mm, e.v_mm_min, a, 0.6,
                                                           e.T_initiale_C, e.T_plateaux_C)[0])
        out["T_moy_fin_charge_C"] = th.T_moyenne(t_fin, e.e0_mm, e.v_mm_min, a, 0.6, e.T_initiale_C, e.T_plateaux_C)
    for nom, (cons, eau, loi) in candidats_tg().items():
        mod = {"tg": {**modele["tg"], cons: loi}, "eau_constituants": eau}
        out[f"Tg_{nom}"] = float(tg.Tg(e.M0_pct, cons, mat, mod))
    for nom, (cons, eau, loi) in candidats_tg().items():
        if nom.startswith("lig"):
            if "_T_fin_charge" in out:
                frac = float(np.mean(out["_T_fin_charge"] > out[f"Tg_{nom}"]))
            else:
                frac = th.fraction_au_dessus(out[f"Tg_{nom}"], t_fin, e.e0_mm, e.v_mm_min, a, 0.6,
                                             e.T_initiale_C, e.T_plateaux_C)
            out[f"frac_ramollie_fin_charge_{nom}"] = frac
    out.pop("_T_fin_charge", None)
    return out


def candidats_tg() -> dict:
    return {
        "lig_kwei": ("lignine", "bois", "kwei"),
        "hemi_kwei": ("hemicelluloses", "bois", "kwei"),
        "lig_kwei_partage": ("lignine", "partage", "kwei"),
        "hemi_kwei_partage": ("hemicelluloses", "partage", "kwei"),
        "lig_GT_v4": ("lignine", "bois", "gordon_taylor_v4"),
    }


def qualite_regroupement(x, y, degre: int = 2) -> float:
    """Écart-type des résidus de log10(y) autour d'un polynôme en x."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y) & (y > 0)
    if m.sum() < degre + 3:
        return float("nan")
    ly = np.log10(y[m])
    degre = min(degre, len(np.unique(np.round(x[m], 3))) - 1)   # T_init n'a que 2 valeurs
    c = np.polyfit(x[m], ly, degre)
    return float(np.std(ly - np.polyval(c, x[m]), ddof=degre + 1))


def tableau_candidats(lignes: list[dict], cle_y: str = "sigma_pl_MPa") -> list[dict]:
    """Classe tous les candidats (température x Tg x exposant de densité)."""
    res = []
    y0 = np.array([l[cle_y] for l in lignes])
    res.append({"temperature": "-", "Tg": "aucune (référence)", "n_densite": 0,
                "ecart_log10": float(np.std(np.log10(y0), ddof=1))})
    for Tnom, tgn, n in itertools.product(("T_init_C", "T_front_C"), candidats_tg(), (0, 2, 3)):
        x = [l[Tnom] - l[f"Tg_{tgn}"] for l in lignes]
        y = [l[cle_y] / l["rho_rel"] ** n for l in lignes]
        res.append({"temperature": Tnom.replace("_C", ""), "Tg": tgn, "n_densite": n,
                    "ecart_log10": qualite_regroupement(x, y)})
    # références sans Tg : humidité seule, température seule
    for nom, f in (("humidité seule (M0)", lambda l: l["M0_pct"]),
                   ("température initiale seule", lambda l: l["T_init_C"])):
        for n in (0, 3):
            res.append({"temperature": "-", "Tg": nom, "n_densite": n,
                        "ecart_log10": qualite_regroupement([f(l) for l in lignes],
                                                            [l[cle_y] / l["rho_rel"] ** n for l in lignes])})
    return sorted(res, key=lambda r: (np.inf if r["ecart_log10"] != r["ecart_log10"] else r["ecart_log10"]))


def dispersion_formes(courbes: list[tuple[np.ndarray, np.ndarray, float]], grille=None) -> dict:
    """Test d'Uhmeier : dispersion (coefficient de variation) de σ(ε) brute et de
    σ(ε)/σ_pl entre pièces, sur une grille de ε."""
    grille = np.linspace(0.05, 0.55, 11) if grille is None else grille
    brut, norm = [], []
    for eps, sig, spl in courbes:
        if eps[-1] < grille[-1]:
            continue
        s = np.interp(grille, eps, sig)
        brut.append(s)
        norm.append(s / spl)
    brut, norm = np.array(brut), np.array(norm)
    return {"eps": grille, "cv_brut": brut.std(0) / brut.mean(0), "cv_norm": norm.std(0) / norm.mean(0),
            "n": len(brut), "moy_norm": norm.mean(0)}
