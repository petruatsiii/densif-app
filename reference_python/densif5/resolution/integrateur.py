"""Intégrateur couplé thermique + mécanique (E3), pas à pas, d'après les seules CONDITIONS INITIALES.

À chaque pas de temps :
  1. course de la traverse u(t) imposée par le protocole (mise en place : 0 ; charge : v t) ;
  2. mécanique : contrainte commune σ et déformation ε_i de chaque couche, à la température actuelle
     de chaque couche, presse en série (raideur de config/projet.json) ;
  3. thermique : un pas implicite avec les épaisseurs h_i = h0_i (1 − ε_i) données par la mécanique
     (une couche densifiée conduit mieux et se réchauffe plus vite).
Viscosité (E4, config/modele.json → viscosite = "eyring_log") : chaque couche est élasto-viscoplastique
(mecanique/viscosite.py) : dσ = E_u (dε − dε_p), σ = σ_y(ε_p)(1 + C ln(ε̇_p/ε̇_ref)). Avec avec_maintien=True, le maintien
à course fixée est simulé (relaxation), pas de temps croissant jusqu'à dt_maintien_max.
Mode « couches » : chaque couche a sa température. Mode « moyenne » (test du modèle minimal) : la
thermique est la même, mais toutes les couches prennent la température MOYENNE de la pièce.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..configuration import valeur
from ..donnees.essai import Essai
from ..mecanique import couches_serie, loi_couche, viscosite
from ..hydrique.sechage import facteur_porosite, pression_pores_MPa, secher, temps_echappement_s
from ..thermique import conduction_1d as cd
from ..thermique import conditions_limites as cl
from . import protocole


@dataclass
class Resultat:
    t_s: np.ndarray
    course_mm: np.ndarray          # traverse
    course_bois_mm: np.ndarray
    sigma_MPa: np.ndarray
    eps_couches: np.ndarray        # (n_t, N)
    T_couches: np.ndarray          # (n_t, N), température au début du pas
    M_couches: np.ndarray          # (n_t, N), humidité au début du pas
    z0_mm: np.ndarray
    e0_mm: float
    t_maintien_s: np.ndarray | None = None       # temps depuis la fin de la charge
    sigma_maintien_MPa: np.ndarray | None = None
    ouverture: dict | None = None                # E5 : remontée, suivi, sortie (voir simuler_ouverture)
    etat_fin: dict | None = None                 # E11 : état des couches en fin de simulation (T, M, ε, εp, σ)

    @property
    def eps_bois(self) -> np.ndarray:
        return self.course_bois_mm / self.e0_mm


def simuler_charge(e: Essai, config: dict, params: dict | None = None, mode: str = "couches",
                   n: int | None = None, dt: float | None = None, avec_maintien: bool = False,
                   avec_ouverture: bool = False) -> Resultat:
    proj, mat, mod = config["projet"], config["materiau"], config["modele"]
    n = n or proj["numerique"]["n_couches"]
    dt = dt or proj["numerique"]["dt_s"]
    dt_m = proj["numerique"].get("dt_maintien_max_s", 2.0)
    k = proj["machine"]["raideur_kN_mm"]
    k_N_mm = k * 1000.0 if k else None
    rr = e.rho0 / valeur(mat, "rho_paroi")
    p = cd.Plaque.uniforme(e.e0_mm, e.rho0, e.M0_pct, e.T_initiale_C, n)
    D_hist = mat.get("hydrique", {}).get("diffusion_transverse_m2_s", {}).get("valeur", 0.0)
    if config["modele"].get("profil_humidite_initial", False) and D_hist > 0 and e.historique_M:
        p.M = profil_initial(e, D_hist, n)          # E7 : profil d'humidité depuis les pesées
    ph = [f for f in protocole.phases(e, proj, avec_maintien=avec_maintien, mat=mat)]
    A = e.aire0_mm2
    # E4f 🟤 la pièce s'élargit en se comprimant (largeur +8 % en fin de charge, longueur 0, phase A) : les couches
    # portent F / A(ε), la presse mesure F / A0. A(ε) = A0 (1 + ν_A ε_bois), ν_A mesuré (W_après / W0).
    nu_A = mat["solide_cellulaire"].get("expansion_laterale", {}).get("valeur", 0.0)
    fA = 1.0
    out_t, out_u, out_ub, out_s, out_eps, out_T, out_M = [], [], [], [], [], [], []
    m_t, m_s = [], []
    sechage = mod.get("hydrique", "constante") == "sechage_surface"
    if sechage:   # temps d'échappement de la vapeur de CETTE pièce, depuis ses dimensions et D_v (intrinsèque)
        tau_v = temps_echappement_s(e.W0_mm, e.L0_mm, valeur(mat, "hydrique.diffusivite_vapeur_m2_s"))
    visqueux = mod.get("viscosite", "aucune") == "eyring_log"
    if visqueux:
        Cv = (params or {}).get("C_visc", valeur(mat, "viscosite.C"))
        ps, q, s_prec = np.zeros(n), None, 0.0
        biot = mat["hydrique"].get("coefficient_biot", {}).get("valeur", 0.0)
        eD_pores = 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rr
        pp_prec = np.zeros(n)
        deux_branches = mod.get("contacts_elastiques", False)      # E4h : parois visqueuses + contacts élastiques
        sw = np.zeros(n)
        s_fix = np.zeros(n)
        m_ms = mat["viscosite"].get("mecanosorption", {}).get("valeur", 0.0)   # E6
        E_ms = None
        if mat["viscosite"].get("mecanosorption_module", "couche") == "vitreux":
            # E13 (option) : complaisance mécanosorptive de la paroi constante (indépendante de T et M), amplifiée
            # par la seule géométrie : E* calculé avec la paroi vitreuse de référence Es_v.
            from ..mecanique import elastique as _el
            E_ms = float(_el.module((params or {}).get("Es_v_MPa", valeur(mat, "paroi_en_place.Es_v_MPa")), rr, mat))
        dM_prec = np.zeros(n)
        dM_signe = np.zeros(n)
        b_sh = mat["hydrique"].get("retrait_par_pct", {}).get("valeur", 0.0)          # E6
        tau_f = mat["solide_cellulaire"].get("temps_fixation_s", {}).get("valeur", 0.0)
        tau_f = (params or {}).get("tau_f", tau_f)
    eps = np.zeros(n)
    M_gonfl = p.M.copy() if mod.get("gonflement_paroi") == "initiale" else None
    t = ph[0].t_debut_s
    for f in ph:
        while t < f.t_fin_s - 1e-9:
            pas = dt if f.nom != "maintien" else min(dt * (1.0 + (t - f.t_debut_s) / 2.0), dt_m)
            pas = min(pas, f.t_fin_s - t)
            t += pas
            u = f.course(t)
            if f.nom in ("charge", "maintien"):
                T_meca = p.T_C if mode == "couches" else np.full(n, float(np.average(p.T_C, weights=p.h0_mm)))
                M_meca = p.M if mode == "couches" else np.full(n, float(np.average(p.M, weights=p.h0_mm)))
                et = loi_couche.etats_couches(T_meca, M_meca, rr, mat, mod, params, h_mm=p.h0_mm, M_gonflement=M_gonfl)
                if visqueux:
                    if biot > 0:
                        et.p_pores = pression_pores_MPa(T_meca, M_meca, eps, eD_pores, biot)
                        et.p_pores_prec = pp_prec
                        pp_prec = et.p_pores
                    if b_sh > 0:
                        et.d_libre = b_sh * dM_signe
                    if m_ms > 0 and s_prec > 0:
                        et.d_ms = m_ms * s_prec / (E_ms if E_ms else np.maximum(et.E, 1e-6)) * dM_prec / 100.0
                    if deux_branches:
                        s, ps, eps, q, sw = viscosite.pas_deux_branches(u, p.h0_mm, eps, ps, sw, et, A * fA, k_N_mm,
                                                                         pas, Cv, q, s_fix=s_fix)
                        if tau_f > 0:
                            s_fix = viscosite.fixation(eps, s_fix, et, pas, tau_f)
                    else:
                        s, ps, eps, q = viscosite.pas(u, p.h0_mm, eps, ps, s_prec, et, A * fA, k_N_mm, pas, Cv, q)
                    s_prec = s
                else:
                    s, eps = couches_serie.contrainte_pour_course(u, p.h0_mm, et, A * fA, k_N_mm)
                if f.nom == "charge":
                    out_t.append(t); out_u.append(u); out_ub.append(float(np.dot(p.h0_mm, eps)))
                    out_s.append(s * fA); out_eps.append(eps.copy()); out_T.append(p.T_C.copy()); out_M.append(p.M.copy())
                else:
                    m_t.append(t - f.t_debut_s); m_s.append(s * fA)
            p.h_mm = p.h0_mm * (1.0 - eps)
            if nu_A and f.nom == "charge":
                fA = 1.0 + nu_A * float(np.dot(p.h0_mm, eps)) / e.e0_mm
            cd.pas_implicite(p, f.bas, f.haut, pas, mat)
            if sechage:   # la vapeur s'échappe par les lumens encore ouverts de chaque couche
                M_av = p.M.copy()
                secher(p, mat, pas, tau_v / facteur_porosite(eps, 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rr))
                if visqueux:
                    dM_prec = np.abs(p.M - M_av)
                    dM_signe = M_av - p.M          # > 0 au séchage (la couche s'amincit)
    ouv = None
    if avec_ouverture and visqueux:
        if deux_branches:   # E5 essai rejeté (option) : ouverture mécanique du modèle à deux branches
            ouv = _ouverture_deux(e, config, p, eps, ps, sw, s_fix, tau_f, s_prec, rr, mat, mod, params, A, k_N_mm, Cv,
                                  M_gonfl, tau_v if sechage else None, sechage)
        elif out_s:         # E11 : décharge couche par couche, depuis l'état des couches à l'ouverture
            ouv = ouverture_couches(e, config, p.h0_mm, eps, p.M, out_s[-1], m_s[-1] if m_s else out_s[-1])
    z0 = np.cumsum(p.h0_mm) - 0.5 * p.h0_mm
    return Resultat(np.array(out_t), np.array(out_u), np.array(out_ub), np.array(out_s), np.array(out_eps),
                    np.array(out_T), np.array(out_M), z0, e.e0_mm,
                    np.array(m_t) if m_t else None, np.array(m_s) if m_s else None, ouv,
                    {"T_C": p.T_C.copy(), "M": p.M.copy(), "eps": eps.copy(),
                     "eps_p": ps.copy() if visqueux else eps.copy(), "sigma_MPa": float(s_prec) if visqueux else None,
                     "h0_mm": p.h0_mm.copy()})


def _ouverture_deux(e, config, p, eps, ps, sw, s_fix, tau_f, s_prec, rr, mat, mod, params, A, k_N_mm, Cv, M_gonfl,
                    tau_v, sechage):
    """E5, modèle à deux branches avec fixation : même protocole que _ouverture. Remontée à course imposée :
    σ commun trouvé par dichotomie sur Σ h0 ε_i(σ) + σ A/k = u (ε_i(σ) croissante)."""
    pr = config["projet"]["protocole"]
    F_suivi = pr.get("force_suivi_N", 200.0)
    t_suivi = pr.get("duree_suivi_s", 60.0)
    t_sortie = pr.get("delai_mesure_epaisseur_s", 10.0)
    contact = cl.Contact(e.T_plateaux_C, mat.get("contact", {}).get("resistance_m2K_W", {}).get("valeur", 0.0))
    air = cl.Convection(pr.get("T_ambiante_C", 20.0), pr.get("h_air_ambiant_W_m2K", 10.0))
    v = e.v_mm_min / 60.0
    dt = config["projet"]["numerique"]["dt_s"]
    souple = A / k_N_mm if k_N_mm else 0.0
    u = float(np.dot(p.h0_mm, eps)) + s_prec * souple
    o_d, o_F, s_t, s_e = [], [], [], []

    def etat():
        return loi_couche.etats_couches(p.T_C, p.M, rr, mat, mod, params, h_mm=p.h0_mm, M_gonflement=M_gonfl)

    def thermique(pas, bas, haut):
        p.h_mm = p.h0_mm * (1.0 - eps)
        cd.pas_implicite(p, bas, haut, pas, mat)
        if sechage:
            secher(p, mat, pas, tau_v / facteur_porosite(eps, 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rr))

    def fix(et, pas):
        return viscosite.fixation(eps, s_fix, et, pas, tau_f) if tau_f > 0 else s_fix

    s = s_prec
    while s * A > F_suivi and u > 0:                        # 1. remontée à course imposée
        u -= v * dt
        et = etat()
        lo, hi = 0.0, s
        for _ in range(40):
            m = 0.5 * (lo + hi)
            _, e_m, _ = viscosite.pas_force_deux(m, eps, ps, sw, s_fix, et, dt, Cv)
            if float(np.dot(p.h0_mm, e_m)) + m * souple > u:
                hi = m
            else:
                lo = m
        s = 0.5 * (lo + hi)
        ps, eps, sw = viscosite.pas_force_deux(s, eps, ps, sw, s_fix, et, dt, Cv)
        s_fix = fix(et, dt)
        o_d.append(float(np.dot(p.h0_mm, eps))); o_F.append(s * A)
        thermique(dt, contact, contact)
    s = F_suivi / A
    tt, pas = 0.0, dt
    while tt < t_suivi - 1e-9:                              # 2. suivi à faible force
        pas = min(pas * 1.2, 1.0, t_suivi - tt)
        tt += pas
        et = etat()
        ps, eps, sw = viscosite.pas_force_deux(s, eps, ps, sw, s_fix, et, pas, Cv)
        s_fix = fix(et, pas)
        s_t.append(tt); s_e.append(float(np.dot(p.h0_mm, 1.0 - eps)))
        thermique(pas, contact, contact)
    tt = 0.0
    while tt < t_sortie - 1e-9:                             # 3. sortie libre à l'air ambiant
        pas = min(0.5, t_sortie - tt)
        tt += pas
        et = etat()
        ps, eps, sw = viscosite.pas_force_deux(0.0, eps, ps, sw, s_fix, et, pas, Cv)
        s_fix = fix(et, pas)
        thermique(pas, air, air)
    return {"course_bois_mm": np.array(o_d), "force_N": np.array(o_F), "t_suivi_s": np.array(s_t),
            "epaisseur_suivi_mm": np.array(s_e), "epaisseur_finale_mm": float(np.dot(p.h0_mm, 1.0 - eps)),
            "eps_p_final": ps.copy()}


_CACHE_PROFIL: dict = {}


def ouverture_couches(e, config: dict, h0_mm, eps, M_couches, s_max: float, s_ouv: float) -> dict:
    """E11 : recouvrance de chaque couche à l'ouverture (mêmes lois et constantes que calibration/ouverture.py, dont
    elle redonne exactement les totaux) ; épaisseurs et masses volumiques des couches après la sortie."""
    from ..calibration import ouverture as ov
    from ..mecanique import recouvrance
    k = ov.constantes(config)
    lam = valeur(config["materiau"], ov.CHEMIN_LAMBDA)
    etat = {"u_bois_mm": float(np.dot(h0_mm, eps)), "r_ouv": s_ouv / max(s_max, 1e-9), "sigma_ouv_MPa": s_ouv,
            "sigma_max_MPa": s_max}
    g = ov._g_contact(e, etat, config) if k.get("contact_log", 0.0) else 1.0
    pr = config["projet"]["protocole"]
    t_s, t_o = pr.get("duree_suivi_s", 60.0), pr.get("delai_mesure_epaisseur_s", 10.0)
    c = recouvrance.couches(h0_mm, eps, M_couches, etat["r_ouv"], g, lam, k, k["humidite"], t_s, t_s + t_o)
    h_apres = np.asarray(h0_mm) * (1.0 - c["eps_apres"])
    return {"recouvrance_couches_mm": c["R_mesure_mm"], "recouvrance_instantanee_couches_mm": c["R_instantane_mm"],
            "eps_couches_apres": c["eps_apres"], "h_couches_apres_mm": h_apres,
            "rho_couches_apres_kg_m3": e.rho0 / np.maximum(1.0 - c["eps_apres"], 1e-6),
            "epaisseur_apres_mm": float(np.sum(h_apres)), "M_couches_ouverture": np.asarray(M_couches).copy(),
            "eps_couches_ouverture": np.asarray(eps).copy()}


def profil_initial(e, D_m2_s: float, n: int) -> np.ndarray:
    """E7 : humidité de chaque couche au début de l'essai, reconstruite depuis les pesées datées (Fick)."""
    from ..hydrique import historique as hh
    cle = (e.code, round(D_m2_s, 15), round(e.M0_pct, 6), n, e.e0_mm)
    if cle not in _CACHE_PROFIL:
        demi = hh.profil(e.historique_M, e.M0_pct, e.e0_mm, D_m2_s)
        z = (np.arange(n) + 0.5) / n
        _CACHE_PROFIL[cle] = np.full(n, e.M0_pct) if demi is None else np.clip(hh.sur_couches(demi, z), 0.0, None)
    return _CACHE_PROFIL[cle].copy()
