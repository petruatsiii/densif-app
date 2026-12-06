"""Loi contrainte-déformation d'UNE couche en chargement monotone (E2).

Élastique : σ = E* ε, jusqu'à σ_c (1 − δ) ;
Plateau   : σ croît linéairement de σ_c (1 − δ) à σ_c (1 + δ) entre ε_y et ε1 (🟠 seuils d'effondrement
            dispersés de ±δ dans la couche : les cellules à paroi fine cèdent d'abord) ;
Densification : σ = σ_c (1 + δ) · (1/D)(ε_D/(ε_D − ε))^m au-delà de ε1 (🔵 Gibson & Ashby).
Loi « additive » (🟠 E3b, retenue, config/modele.json → densification) : au-delà de ε_y,
σ = σ_c(1 − δ) + a(ε − ε_y) + (σ_c/D)(ε − ε_y)/(ε_D − ε) : contact progressif des parois, sans coude en ε1.
E*, σ_c fonctions de Es(T, M) et de ρr. Loi continue et strictement croissante (δ > 0), donc inversible. La température T et l'humidité M sont celles de la
couche (fournies par la thermique en E3 ; uniformes en E2). La viscosité (E4) et la décharge
(E5) viendront compléter cette loi.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import densification, effondrement, elastique
from ..materiau import paroi


@dataclass
class EtatCouche:
    Es_MPa: float
    E_MPa: float
    sigma_c_MPa: float
    eps_D: float
    rho_rel: float


def etat(T_C: float, M_pct: float, rho_rel: float, mat: dict, modele: dict, params: dict | None = None) -> EtatCouche:
    """params : surcharge des paramètres calibrés {Es_v_MPa, r, w_C, kappa} (calibration)."""
    p = params or {}
    Es = float(paroi.module_paroi(T_C, M_pct, mat, modele, p)["Es_MPa"])
    return EtatCouche(Es_MPa=Es, E_MPa=float(elastique.module(Es, rho_rel, mat)),
                      sigma_c_MPa=float(effondrement.contrainte(Es, rho_rel, mat, modele.get("effondrement", "flambement"),
                                                                p.get("kappa"))),
                      eps_D=float(densification.eps_D(rho_rel, mat)), rho_rel=rho_rel)



def contrainte(eps, e: EtatCouche, mat: dict, loi: str = "gibson_ashby"):
    """σ(ε) d'une couche. Avec dispersion de densité : inversion numérique de ε(σ) (couches_serie)."""
    from ..configuration import valeur
    if loi == "additive":
        d = valeur(mat, "solide_cellulaire.dispersion_effondrement")
        D = valeur(mat, "solide_cellulaire.D_densification")
        eps = np.asarray(eps, float)
        lo = e.sigma_c_MPa * (1 - d)
        ey = lo / e.E_MPa
        e1 = float(densification.eps_1(e.rho_rel, mat))
        a = 2 * d * e.sigma_c_MPa / max(e1 - ey, 1e-9)
        x = np.clip(eps - ey, 0, None)
        post = lo + a * x + e.sigma_c_MPa / D * x / np.maximum(e.eps_D - eps, 1e-9)
        return np.where(eps < ey, e.E_MPa * eps, np.where(eps < e.eps_D, post, np.inf))
    if valeur(mat, "solide_cellulaire.dispersion_densite") > 0:
        from .couches_serie import EtatsCouches, deformations
        et = EtatsCouches(E=np.array([e.E_MPa]), sc=np.array([e.sigma_c_MPa]), eD=np.array([e.eps_D]),
                          m=valeur(mat, "solide_cellulaire.exposant_densification"),
                          D=valeur(mat, "solide_cellulaire.D_densification"),
                          delta=valeur(mat, "solide_cellulaire.dispersion_effondrement"), rho_rel=e.rho_rel,
                          alpha=valeur(mat, "solide_cellulaire.alpha_densification"),
                          dispersion=valeur(mat, "solide_cellulaire.dispersion_densite"),
                        loi=modele.get("densification", "gibson_ashby"),
                        beta=mat["solide_cellulaire"].get("effondrement_progressif_beta", {}).get("valeur", 0.0),
                        eps_t=mat["solide_cellulaire"].get("effondrement_progressif_eps", {}).get("valeur", 0.02))
        s_grille = e.sigma_c_MPa * np.logspace(-4, 3, 4000)
        e_grille = np.array([deformations(sg, et)[0] for sg in s_grille])
        return np.interp(np.asarray(eps, float), e_grille, s_grille)
    d = valeur(mat, "solide_cellulaire.dispersion_effondrement")
    eps = np.asarray(eps, float)
    s_lo, s_hi = e.sigma_c_MPa * (1 - d), e.sigma_c_MPa * (1 + d)
    ey = s_lo / e.E_MPa
    e1 = float(densification.eps_1(e.rho_rel, mat))
    plateau = s_lo + (s_hi - s_lo) * np.clip((eps - ey) / max(e1 - ey, 1e-9), 0, 1)
    return np.where(eps < ey, e.E_MPa * eps, np.where(eps <= e1, plateau, s_hi * densification.facteur(eps, e.rho_rel, mat)))


def _sc(mat, cle, defaut):
    return mat["solide_cellulaire"].get(cle, {}).get("valeur", defaut)


def seuil_non_local(sc: np.ndarray, h_mm: np.ndarray, l_mm: float) -> np.ndarray:
    """E4f 🟠 seuil d'effondrement NON LOCAL : une bande d'effondrement a une épaisseur minimale ℓ (plusieurs
    rangées de cellules flambent ensemble, comme une bande de Lüders dans l'acier). Le seuil d'une couche est la
    moyenne des seuils locaux sur ℓ. ℓ est une longueur du MATÉRIAU (pas de la pièce)."""
    from .couches_serie import moyenne_non_locale
    return moyenne_non_locale(sc, h_mm, l_mm)


def etats_couches(T_C: np.ndarray, M_pct, rho_rel: float, mat: dict, modele: dict, params: dict | None = None,
                  h_mm: np.ndarray | None = None, M_gonflement=None):
    """Version vectorisée de etat() pour toutes les couches (E3). h_mm : épaisseurs (seuil non local, E4f)."""
    from ..configuration import valeur
    from .couches_serie import EtatsCouches
    p = params or {}
    Es = np.asarray(paroi.module_paroi(np.asarray(T_C, float), M_pct, mat, modele, p)["Es_MPa"], float)
    E = elastique.module(Es, rho_rel, mat)
    sc = np.asarray(effondrement.contrainte(Es, rho_rel, mat, modele.get("effondrement", "flambement"), p.get("kappa")), float)
    psi = mat["paroi_en_place"].get("fraction_ramollissement_instantane", {}).get("valeur", 1.0)
    if psi != 1.0:
        # E4g 🟠 module instantané (élastique, court terme) : la paroi ne voit qu'une fraction ψ du ramollissement
        # thermique et hydrique (comme le module non relaxé d'un polymère) ; σ_c reste piloté par le module relaxé.
        Es_v = p.get("Es_v_MPa", valeur(mat, "paroi_en_place.Es_v_MPa"))
        E = elastique.module(Es_v * (Es / Es_v) ** psi, rho_rel, mat)
    psi_r = mat["paroi_en_place"].get("fraction_transition_instantanee", {}).get("valeur", 1.0)
    psi_r = p.get("psi_r", psi_r)
    if psi_r != 1.0:
        # E6 🔵/🟠 module INSTANTANÉ dans la zone de transition (équivalence temps-température, Ferry) : sur la
        # durée de la partie élastique (≈ 1 s), la paroi au-dessus de Tg n'a pas encore relaxé ; elle ne voit
        # qu'une fraction ψ_r de la chute de transition (terme s_r). La branche vitreuse (s) est inchangée.
        # σ_c (effondrement, plus lent) reste piloté par le module relaxé Es.
        q = dict(p); q["s_r"] = 0.0
        Es_g = np.asarray(paroi.module_paroi(np.asarray(T_C, float), M_pct, mat, modele, q)["Es_MPa"], float)
        E = elastique.module(Es_g ** (1.0 - psi_r) * Es ** psi_r, rho_rel, mat)
    s_E = p.get("s_E", mat["paroi_en_place"].get("ramollissement_vitreux_elastique_par_C", {}).get("valeur"))
    s_rE = p.get("s_rE", mat["paroi_en_place"].get("pente_transition_elastique_par_C", {}).get("valeur"))
    E_r = None
    if s_E is not None or s_rE is not None:
        E_r = None if mat["paroi_en_place"].get("module_effondre", "elastique") == "elastique" else E
        # E14 🔵/🟠 pente vitreuse propre au module ÉLASTIQUE : sous Tg, le module d'un polymère vitreux baisse moins
        # vite avec la température que sa contrainte d'écoulement. Es_el = Es calculé avec s_E au lieu de s
        # (même transition au-dessus de Tg, même effet de l'eau via T* = T − Tg(M)) ; σ_c reste piloté par Es.
        q = dict(p)
        if s_E is not None:
            q["s_v"] = s_E
        if s_rE is not None:
            q["s_r"] = s_rE
        E = elastique.module(np.asarray(paroi.module_paroi(np.asarray(T_C, float), M_pct, mat, modele, q)["Es_MPa"], float),
                             rho_rel, mat)
    D = valeur(mat, "solide_cellulaire.D_densification")
    chi = _sc(mat, "exposant_contact_paroi", 1.0)
    b = None
    if chi != 1.0:
        # E4f 🔵/🟠 contact des parois : en fin de course on comprime la paroi PLEINE (module de compression
        # volumique), bien moins sensible à la transition vitreuse que la flexion des parois qui pilote
        # l'effondrement (polymères : K varie peu à Tg, G de plusieurs décades). b = (σc/D)(Es_v/Es)^(1 − χ) :
        # χ = 1 redonne E3b (même sensibilité), χ = 0 : contact insensible à T et M.
        Es_v = p.get("Es_v_MPa", valeur(mat, "paroi_en_place.Es_v_MPa"))
        b = sc / D * (Es_v / Es) ** (1.0 - chi)
    sc_loc = sc
    sc = seuil_non_local(sc, h_mm, _sc(mat, "longueur_bande_mm", 0.0))
    if b is None and sc is not sc_loc:
        b = sc_loc / D
    eD = np.full_like(E, float(densification.eps_D(rho_rel, mat)))
    if modele.get("gonflement_paroi", False):
        # E4b 🟠/🔵 : l'eau liée gonfle la paroi (volume ≈ celui de l'eau, Stamm) : fraction de paroi
        # ρr (1 + M ρs/ρw), donc les lumens se ferment plus tôt dans le bois humide. Aucun paramètre.
        # E4h : M_gonflement = humidité qui fixe le volume de paroi (option « initiale » : humidité avant l'essai ;
        # le séchage des surfaces pendant la charge ne rouvre pas les lumens). Par défaut : humidité actuelle.
        Mg = M_pct if M_gonflement is None else M_gonflement
        Mc = np.minimum(np.broadcast_to(np.asarray(Mg, float), E.shape), valeur(mat, "solide_cellulaire.M_saturation_parois_pct"))
        eD = 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rho_rel * (1.0 + Mc / 100.0 * valeur(mat, "rho_paroi") / 1000.0)
    chi_D = p.get("chi_D", _sc(mat, "ramollissement_densification", 0.0))
    if chi_D:
        # E13 (option 🟠) : une paroi ramollie (chaude, humide) se replie de façon plus compacte ; les lumens se
        # ferment plus tôt : α_eff = α (Es_v/Es)^χ_D.
        Es_v = p.get("Es_v_MPa", valeur(mat, "paroi_en_place.Es_v_MPa"))
        eD = 1.0 - (1.0 - eD) * (Es_v / np.maximum(Es, 1e-6)) ** chi_D
    return EtatsCouches(E=E, sc=np.asarray(sc, float), eD=eD, m=valeur(mat, "solide_cellulaire.exposant_densification"),
                        D=D, b_dens=b, E_r=E_r,
                        delta=valeur(mat, "solide_cellulaire.dispersion_effondrement"),
                        rho_rel=rho_rel, alpha=valeur(mat, "solide_cellulaire.alpha_densification"),
                        dispersion=valeur(mat, "solide_cellulaire.dispersion_densite"),
                        loi=modele.get("densification", "gibson_ashby"),
                        beta=_sc(mat, "effondrement_progressif_beta", 0.0),
                        pic=_sc(mat, "pic_effondrement", 0.0), l_bande_mm=_sc(mat, "longueur_bande_mm", 0.0),
                        fermeture_lumens=_sc(mat, "fermeture_lumens", 0.0),
                        eps_t=_sc(mat, "effondrement_progressif_eps", 0.02))
