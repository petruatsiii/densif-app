"""Calibration et validation sur les COURBES DE CHARGEMENT complètes (E3), courbes de presse uniquement.

Écart d'une pièce : log10(σ_modèle / σ_mesuré) aux instants où la déformation du bois balaie
[ε_min, ε_max] (config/projet.json → calibration_courbes), puis RMS.
Accélération : la thermique dépend peu de la mécanique (seulement par l'épaisseur des couches).
  1. calcul couplé complet avec les paramètres courants → champs de température figés ;
  2. calibration de la mécanique seule (rapide, la loi E3 n'a pas de mémoire) ;
  3. nouveau calcul couplé avec les paramètres obtenus, nouvelle calibration (2 tours suffisent).
L'évaluation finale (validation) est toujours faite avec le calcul couplé complet.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from ..analyse import forme
from ..avancement import Avancement
from ..analyse import indicateurs as ind
from ..configuration import entree, valeur
from ..mecanique import couches_serie, loi_couche
from ..resolution import integrateur

CHEMINS = {"Es_v_MPa": "paroi_en_place.Es_v_MPa", "kappa": "solide_cellulaire.kappa",
           "delta": "solide_cellulaire.dispersion_effondrement",
           "alpha": "solide_cellulaire.alpha_densification", "r": "paroi_en_place.r", "w_C": "paroi_en_place.w_C",
           "Tg_sec_C": "paroi_en_place.Tg_sec_C", "dispersion": "solide_cellulaire.dispersion_densite",
           "D_v": "hydrique.diffusivite_vapeur_m2_s", "m": "solide_cellulaire.exposant_densification",
           "C_visc": "viscosite.C", "s_r": "paroi_en_place.pente_transition_par_C",
           "k_lig": "paroi_en_place.k_lignine_en_place", "D_vt": "hydrique.diffusivite_vapeur_transverse_m2_s",
           "n_rho": "solide_cellulaire.exposant_densite",
           "beta": "solide_cellulaire.effondrement_progressif_beta", "eps_t": "solide_cellulaire.effondrement_progressif_eps",
           "R_c": "contact.resistance_m2K_W", "R_pose": "contact.resistance_pose_m2K_W", "D_dens": "solide_cellulaire.D_densification",
           "l_bande": "solide_cellulaire.longueur_bande_mm", "chi": "solide_cellulaire.exposant_contact_paroi",
           "pic": "solide_cellulaire.pic_effondrement",
           "biot": "hydrique.coefficient_biot", "nu_A": "solide_cellulaire.expansion_laterale",
           "s_v": "paroi_en_place.ramollissement_vitreux_par_C",
           "psi": "paroi_en_place.fraction_ramollissement_instantane",
           "theta_cl": "solide_cellulaire.fermeture_lumens",
           "tau_f": "solide_cellulaire.temps_fixation_s",
           "mu_ms": "viscosite.mecanosorption",
           "beta_sh": "hydrique.retrait_par_pct",
           "psi_r": "paroi_en_place.fraction_transition_instantanee",
           "D_hum": "hydrique.diffusion_transverse_m2_s",
           "chi_D": "solide_cellulaire.ramollissement_densification",
           "s_E": "paroi_en_place.ramollissement_vitreux_elastique_par_C",
           "s_rE": "paroi_en_place.pente_transition_elastique_par_C"}


@dataclass
class PieceCourbe:
    code: str
    conditions: str
    groupe: tuple
    essai: object
    eps_mes: np.ndarray
    sig_mes: np.ndarray
    u: np.ndarray = None          # courses de traverse aux instants retenus
    T: np.ndarray = None          # (n_instants, N) températures figées
    h0: np.ndarray = None
    M_init: np.ndarray = None     # (n_instants, N) humidités figées


def grille(lo: float, hi: float, n: int) -> np.ndarray:
    """Grille en ε : un tiers des points entre lo et 0.05 (élastique + seuil), le reste jusqu'à hi."""
    k = n // 3
    return np.concatenate([np.linspace(lo, 0.05, k, endpoint=False), np.linspace(0.05, hi, n - k)])


def _cfg_params(config: dict, params: dict) -> dict:
    """Copie de la configuration avec les paramètres donnés (δ n'est pas un paramètre de loi_couche)."""
    cfg = copy.deepcopy(config)
    for k, v in params.items():
        entree(cfg["materiau"], CHEMINS[k])["valeur"] = float(v)
    return cfg


def preparer(lignes: list[dict], config: dict, params: dict, n_instants: int = 28) -> list[PieceCourbe]:
    cfg = _cfg_params(config, params)
    lo, hi = config["projet"]["calibration_courbes"]["eps"]
    out = []
    for l in lignes:
        e = l["essai"]
        eps_m, sig_m = ind.courbe_charge(e, config["projet"]["mesure"])
        r = integrateur.simuler_charge(e, cfg)
        i = np.searchsorted(r.eps_bois, grille(lo, min(hi, r.eps_bois[-1] - 1e-3), n_instants))
        i = np.clip(i, 0, len(r.t_s) - 1)
        N = r.T_couches.shape[1]
        out.append(PieceCourbe(e.code, l["conditions"], (e.H, e.T_plateaux_C), e, eps_m, sig_m,
                               u=r.course_mm[i], T=r.T_couches[i], h0=np.full(N, e.e0_mm / N), M_init=r.M_couches[i]))
    return out


def courbe_rapide(p: PieceCourbe, config: dict, params: dict, mode: str = "couches"):
    """(ε_bois, σ) aux instants figés, températures figées."""
    cfg = _cfg_params(config, params)
    mat, mod = cfg["materiau"], cfg["modele"]
    e = p.essai
    if mod.get("viscosite", "aucune") != "aucune":
        # la viscosité a une mémoire (déformation de structure) : calcul couplé complet, rapide (Newton)
        r = integrateur.simuler_charge(e, cfg, mode=mode)
        return np.interp(p.u, r.course_mm, r.eps_bois), np.interp(p.u, r.course_mm, r.sigma_MPa)
    rr = e.rho0 / valeur(mat, "rho_paroi")
    k = cfg["projet"]["machine"]["raideur_kN_mm"]
    eps_b, sig = [], []
    for u, T, M in zip(p.u, p.T, p.M_init):
        Tm = T if mode == "couches" else np.full_like(T, T.mean())
        Mm = M if mode == "couches" else np.full_like(M, M.mean())
        et = loi_couche.etats_couches(Tm, Mm, rr, mat, mod, h_mm=p.h0)
        s, eps = couches_serie.contrainte_pour_course(u, p.h0, et, e.aire0_mm2, k * 1000 if k else None)
        eps_b.append(float(np.dot(p.h0, eps)) / e.e0_mm)
        sig.append(s)
    return np.array(eps_b), np.array(sig)


def ecarts(eps_b, sig, p: PieceCourbe) -> np.ndarray:
    return np.log10(np.maximum(sig, 1e-6) / np.interp(eps_b, p.eps_mes, p.sig_mes))


def poids_maintiens(config: dict) -> float:
    """E4g : calibration CONJOINTE chargements + maintiens (projet.json → calibration_courbes.poids_maintiens ;
    0 = chargements seuls). Les écarts de maintien sont en log10 de r(t) = σ(t)/σ(fin de charge), 15 instants de 1 à
    250 s, comme les écarts de chargement (28 points en log10 σ)."""
    return float(config["projet"]["calibration_courbes"].get("poids_maintiens", 0.0))


def a_un_maintien(e) -> bool:
    return e.t_maintien_min > 0 and e.courbe is not None and e.courbe.duree_maintien_s > 30.0


def ecarts_piece(p: PieceCourbe, config: dict, params: dict, mode: str = "couches") -> np.ndarray:
    """Écarts d'une pièce : chargement (log10 σ), et maintien (log10 r) si la calibration est conjointe."""
    w = poids_maintiens(config)
    visc = config["modele"].get("viscosite", "aucune") != "aucune"
    if not (w > 0 and visc and a_un_maintien(p.essai)):
        return ecarts(*courbe_rapide(p, config, params, mode), p)
    from . import maintien as mt
    cfg = _cfg_params(config, params)
    e = p.essai
    r = integrateur.simuler_charge(e, cfg, mode=mode, avec_maintien=True)
    d_c = ecarts(np.interp(p.u, r.course_mm, r.eps_bois), np.interp(p.u, r.course_mm, r.sigma_MPa), p)
    g = mt.grille_temps(e, mt.t_max_s(cfg))
    rp = np.interp(g, r.t_maintien_s, r.sigma_maintien_MPa / r.sigma_MPa[-1])
    d_m = np.log10(np.maximum(rp, 1e-6) / np.maximum(mt.relaxation_mesuree(e, g), 1e-6))
    return np.concatenate([d_c, w * d_m])


_PAR: dict = {}


def _init_par(pieces, config, noms, mode):
    """Initialisation d'un processus de calcul (Windows / macOS : démarrage « spawn », données copiées une fois)."""
    _PAR.update(pieces=pieces, config=config, noms=noms, mode=mode)


def _pool(n: int, pieces, config, noms, mode):
    """Processus de calcul parallèles : « fork » sous Linux (données partagées), « spawn » ailleurs (Windows)."""
    import multiprocessing as mp
    if "fork" in mp.get_all_start_methods():
        _init_par(pieces, config, noms, mode)
        return mp.get_context("fork").Pool(n)
    return mp.get_context("spawn").Pool(n, initializer=_init_par, initargs=(pieces, config, noms, mode))


def _res_piece(args):
    """Écart d'une pièce (processus de calcul parallèle)."""
    i, x = args
    d = _PAR
    pr = {k: float(np.exp(v)) for k, v in zip(d["noms"], x)}
    return ecarts_piece(d["pieces"][i], d["config"], pr, d["mode"])


def _est_fige(mat: dict, chemin: str) -> bool:
    d = mat
    for p in chemin.split("."):
        d = d.get(p, {}) if isinstance(d, dict) else {}
    return isinstance(d, dict) and (d.get("etiquette") == "MES" or bool(d.get("fige", False)))


def calibrer(lignes: list[dict], config: dict, noms: list[str], mode: str = "couches", tours: int = 2,
             journal=print, processus: int | None = None, point_de_reprise=None, reprendre: bool = False,
             max_evaluations: int | None = None) -> dict:
    """Moindres carrés sur log10 σ. Avec la viscosité, chaque évaluation est une simulation complète : un seul
    tour suffit (les instants de comparaison ne dépendent que de la course) et les pièces sont réparties sur les
    cœurs disponibles (E4e)."""
    import multiprocessing as mp
    import os
    mat = config["materiau"]
    # E10 : un paramètre MESURÉ indépendamment (étiquette « MES » ou « fige »: true dans la configuration) n'est
    # jamais recalibré : il garde sa valeur mesurée et sort de la calibration.
    figes = [k for k in noms if _est_fige(mat, CHEMINS[k])]
    if figes:
        journal("    paramètres mesurés, figés (non calibrés) : " + ", ".join(f"{k} = {valeur(mat, CHEMINS[k]):.4g}" for k in figes))
        noms = [k for k in noms if k not in figes]
    params = {k: valeur(mat, CHEMINS[k]) for k in noms}
    # E6 : point de reprise (une calibration complète dure 20 à 40 min) : les meilleurs paramètres trouvés sont
    # écrits après chaque évaluation ; reprendre=True repart de là (mêmes paramètres, mêmes pièces).
    import json as _json
    from pathlib import Path as _Path
    pr_fich = _Path(point_de_reprise) if point_de_reprise else None
    if reprendre and pr_fich is not None and pr_fich.exists():
        d = _json.loads(pr_fich.read_text(encoding="utf-8"))
        if d.get("noms") == list(noms) and d.get("n_pieces") == len(lignes):
            params.update(d["params"])
            journal(f"    reprise depuis {pr_fich.name} (RMS {d['rms']:.4f}) : " + ", ".join(f"{k} = {v:.4g}" for k, v in d["params"].items()))
        else:
            journal(f"    {pr_fich.name} ne correspond pas à cette calibration (paramètres ou pièces différents) : départ normal")
    meilleur = {"rms": np.inf}
    lo = [np.log(entree(mat, CHEMINS[k])["plage_litterature"][0]) for k in noms]
    hi = [np.log(entree(mat, CHEMINS[k])["plage_litterature"][1]) for k in noms]
    visqueux = config["modele"].get("viscosite", "aucune") != "aucune"
    if visqueux:
        tours = 1
    n_proc = processus or (os.cpu_count() or 1)
    for tour in range(tours):
        pieces = preparer(lignes, config, params)
        pool = None
        if visqueux and n_proc > 1 and len(pieces) > 1:
            pool = _pool(min(n_proc, len(pieces)), pieces, config, noms, mode)
        journal(f"    calibration : {len(pieces)} pièces, {len(noms)} paramètres, "
                f"{n_proc if pool is not None else 1} processus ; chaque itération ≈ {len(noms) + 1} évaluations "
                f"(une évaluation = toutes les pièces), en général 5 à 15 itérations")
        av = Avancement(None, "calibration", journal)

        def res(x):
            if pool is not None:
                r = np.concatenate(pool.map(_res_piece, [(i, x) for i in range(len(pieces))]))
            else:
                pr = {k: float(np.exp(v)) for k, v in zip(noms, x)}
                r = np.concatenate([ecarts_piece(p, config, pr, mode) for p in pieces])
            rms = float(np.sqrt(np.mean(r ** 2)))
            av.pas(f"RMS log10 {rms:.4f}")
            if pr_fich is not None and rms < meilleur["rms"]:
                meilleur["rms"] = rms
                pr_fich.parent.mkdir(parents=True, exist_ok=True)
                pr_fich.write_text(_json.dumps({"noms": list(noms), "n_pieces": len(lignes), "rms": rms,
                                                "params": {k: float(np.exp(v)) for k, v in zip(noms, x)}}, indent=1),
                                   encoding="utf-8")
            return r

        x0 = np.clip([np.log(params[k]) for k in noms], np.array(lo) + 1e-6, np.array(hi) - 1e-6)
        try:
            o = least_squares(res, x0, bounds=(lo, hi), x_scale="jac", max_nfev=max_evaluations)
        finally:
            if pool is not None:
                pool.close()
                pool.join()
        params = {k: float(np.exp(v)) for k, v in zip(noms, o.x)}
        s2 = float(o.fun @ o.fun) / max(len(o.fun) - len(noms), 1)
        journal(f"    tour {tour + 1} ({mode}) : " + ", ".join(f"{k} = {v:.4g}" for k, v in params.items())
                + f" ; RMS log10 {np.sqrt(s2):.3f}")
    try:
        cov = s2 * np.linalg.inv(o.jac.T @ o.jac)
        sd = np.sqrt(np.diag(cov))
        corr = (cov / np.outer(sd, sd)).tolist()
    except np.linalg.LinAlgError:
        sd, corr = np.full(len(noms), np.nan), None
    sur_borne = [k for k, v, a, b in zip(noms, o.x, lo, hi) if min(v - a, b - v) < 1e-3]
    return {"params": params, "incertitude_rel": dict(zip(noms, map(float, sd))), "correlations": corr,
            "rms_log10": float(np.sqrt(s2)), "sur_borne": sur_borne, "mode": mode, "n_pieces": len(lignes)}


def evaluer(lignes: list[dict], config: dict, params: dict, mode: str = "couches", journal=None,
            libelle: str = "simulation des pièces") -> dict:
    """Validation avec le calcul couplé COMPLET (pas de température figée)."""
    cfg = _cfg_params(config, params)
    lo, hi = config["projet"]["calibration_courbes"]["eps"]
    out = []
    av = Avancement(len(lignes), libelle, journal, tous=max(1, len(lignes) // 10))
    for l in lignes:
        e = l["essai"]
        eps_m, sig_m = ind.courbe_charge(e, config["projet"]["mesure"])
        r = integrateur.simuler_charge(e, cfg, mode=mode, dt=0.01 if e.v_mm_min > 100 else None)
        g = grille(lo, min(hi, r.eps_bois[-1] - 1e-3, eps_m[-1]), 28)
        d = np.log10(np.interp(g, r.eps_bois, r.sigma_MPa) / np.interp(g, eps_m, sig_m))
        out.append({"code": e.code, "conditions": l["conditions"], "groupe": (e.H, e.T_plateaux_C),
                    "rms_log": float(np.sqrt(np.mean(d ** 2))), "biais_log": float(np.mean(d)), "resultat": r,
                    "eps_mes": eps_m, "sig_mes": sig_m,
                    "forme": forme.ecarts_forme(r.eps_bois, r.sigma_MPa, eps_m, sig_m, config["projet"]["indicateurs"]),
                    "perte_eau_prevue_pct": float(e.M0_pct - np.average(r.M_couches[-1], weights=r.T_couches[-1] * 0 + 1))})
        av.pas(e.code)
    v = np.array([o["rms_log"] for o in out])
    return {"lignes": out, "rms_log_moyen": float(np.sqrt(np.mean(v ** 2))),
            "biais_log_moyen": float(np.mean([o["biais_log"] for o in out])), "forme": forme.synthese(out)}
