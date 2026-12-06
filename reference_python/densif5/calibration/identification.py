"""Identification des paramètres de paroi (E2b) sur les COURBES DE PRESSE uniquement.

Données : pour chaque pièce de la sélection de calibration (config/projet.json → calibration),
les indicateurs mesurés sur sa courbe : module apparent E_app et contrainte de plateau σ_pl.
Prévision : loi d'une couche + thermique d'E1 (couches en série au début de la charge pour E_app,
température du front d'effondrement pour σ_pl), exactement comme au niveau 0.
Critère : moindres carrés sur les écarts en log10 (une erreur de 10 % pèse pareil sur une pièce
dure ou molle). Paramètres bornés par leur plage de littérature (garde-fou).
Sorties : valeurs, incertitudes (écart-type depuis le jacobien), matrice de corrélation
(identifiabilité : |corrélation| > 0.9 = deux paramètres que les données ne séparent pas).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from ..configuration import entree, valeur
from ..mecanique import densification, loi_couche
from ..thermique import simulation as si

# Paramètres calibrés (E2b). Testés puis écartés car non identifiables sur ces données
# (corrélation |ρ| > 0.96 avec Es_v, ou en butée) : r, w, Tg sèche de la lignine. Voir JOURNAL_V5.md.
PARAMS = [  # nom, chemin dans materiau_peuplier.json, transformation (log : paramètre positif)
    ("Es_v_MPa", "paroi_en_place.Es_v_MPa", "log"),
    ("kappa", "solide_cellulaire.kappa", "log"),
]


@dataclass
class PieceThermique:
    """Températures pré-calculées (indépendantes des paramètres mécaniques)."""
    code: str
    conditions: str
    groupe: tuple
    M0: float
    rho_rel: float
    T_debut: np.ndarray      # profil au début de la charge (°C)
    T_front: np.ndarray      # front d'effondrement pour ε ∈ fenêtre du plateau (°C)
    E_mes: float
    s_mes: float


def preparer(lignes: list[dict], config: dict) -> list[PieceThermique]:
    mat, proj = config["materiau"], config["projet"]
    lo, hi = proj["indicateurs"]["plateau_eps"]
    eps = np.linspace(lo, hi, 5)
    out = []
    for l in lignes:
        e = l["essai"]
        rr = e.rho0 / valeur(mat, "rho_paroi")
        hist = si.simuler(e, config, t_fin_s=l["t_charge_s"])
        T0 = hist.a_l_instant(0.0)
        Tf = si.T_front(e, hist, eps, float(densification.eps_D(rr, mat)), len(T0))
        out.append(PieceThermique(e.code, l["conditions"], (e.H, e.T_plateaux_C), e.M0_pct, rr, T0, Tf,
                                  l["E_app_MPa"], l["sigma_pl_MPa"]))
    return out


def predire(p: PieceThermique, params: dict, config: dict) -> tuple[float, float]:
    mat, mod = config["materiau"], config["modele"]
    E = np.array([loi_couche.etat(T, p.M0, p.rho_rel, mat, mod, params).E_MPa for T in p.T_debut])
    s = [loi_couche.etat(T, p.M0, p.rho_rel, mat, mod, params).sigma_c_MPa for T in p.T_front]
    return float(1.0 / np.mean(1.0 / E)), float(np.mean(s))


def _vers_params(x):
    return {nom: float(np.exp(v)) for (nom, _, _), v in zip(PARAMS, x)}


def residus(x, pieces, config):
    params = _vers_params(x)
    r = []
    for p in pieces:
        E, s = predire(p, params, config)
        r += [np.log10(E / p.E_mes), np.log10(s / p.s_mes)]
    return np.array(r)


def calibrer(pieces: list[PieceThermique], config: dict) -> dict:
    mat = config["materiau"]
    x0, lo, hi = [], [], []
    for nom, chemin, _ in PARAMS:
        x0.append(np.log(valeur(mat, chemin)))
        a, b = entree(mat, chemin)["plage_litterature"]
        lo.append(np.log(a))
        hi.append(np.log(b))
    x0 = np.clip(x0, np.array(lo) + 1e-6, np.array(hi) - 1e-6)
    res = least_squares(residus, x0, bounds=(lo, hi), args=(pieces, config), x_scale="jac")
    J = res.jac
    dof = max(len(res.fun) - len(x0), 1)
    s2 = float(res.fun @ res.fun) / dof
    try:
        cov = s2 * np.linalg.inv(J.T @ J)
        sd = np.sqrt(np.diag(cov))
        corr = cov / np.outer(sd, sd)
    except np.linalg.LinAlgError:
        sd = np.full(len(x0), np.nan)
        corr = np.full((len(x0), len(x0)), np.nan)
    params = _vers_params(res.x)
    sur_borne = [nom for (nom, _, _), v, a, b in zip(PARAMS, res.x, lo, hi) if min(v - a, b - v) < 1e-3]
    return {"params": params, "incertitude_rel": {nom: float(sd_i) for (nom, _, _), sd_i in zip(PARAMS, sd)},
            "correlations": corr.tolist(), "noms": [n for n, _, _ in PARAMS], "rms_log10": float(np.sqrt(s2)),
            "n_pieces": len(pieces), "sur_borne": sur_borne, "succes": bool(res.success), "message": res.message}


def pente_libre(pieces: list[PieceThermique], params: dict, config: dict) -> dict:
    """Diagnostic : recalibre en laissant AUSSI libre la pente vitreuse s, pour vérifier que les
    courbes de presse retrouvent la valeur de littérature (aucune modification de la config)."""
    import copy
    cfg = copy.deepcopy(config)
    pe = cfg["materiau"]["paroi_en_place"]["pente_vitreuse_par_C"]
    s_lit = pe["valeur"]

    def res(x):
        pe["valeur"] = x[2]
        return residus(x[:2], pieces, cfg)

    x0 = [np.log(params["Es_v_MPa"]), np.log(params["kappa"]), s_lit]
    o = least_squares(res, x0, x_scale="jac")
    s2 = float(o.fun @ o.fun) / max(len(o.fun) - 3, 1)
    sd = np.sqrt(np.diag(s2 * np.linalg.inv(o.jac.T @ o.jac)))
    return {"s_litterature": s_lit, "s_presses": float(o.x[2]), "u_s_presses": float(sd[2]),
            "ecart_en_sigmas": float(abs(o.x[2] - s_lit) / sd[2])}


def evaluer(pieces: list[PieceThermique], params: dict, config: dict) -> dict:
    lignes = []
    for p in pieces:
        E, s = predire(p, params, config)
        lignes.append({"code": p.code, "conditions": p.conditions, "groupe": p.groupe, "E_mes": p.E_mes, "E_prevu": E,
                       "s_mes": p.s_mes, "s_prevu": s})
    lE = np.log10([l["E_prevu"] / l["E_mes"] for l in lignes])
    ls = np.log10([l["s_prevu"] / l["s_mes"] for l in lignes])
    return {"lignes": lignes, "rms_log_E": float(np.sqrt(np.mean(lE ** 2))), "biais_log_E": float(np.mean(lE)),
            "rms_log_s": float(np.sqrt(np.mean(ls ** 2))), "biais_log_s": float(np.mean(ls))}
