"""Viscosité des couches (E4) : élasto-viscoplasticité de type Johnson–Cook / Eyring, comme pour les aciers.

Chaque couche a une déformation inélastique ε_p (cellules effondrées, densifiées) et une partie élastique :

    dσ = E_u (dε − dε_p)                               hypoélastique : un changement de module (chauffage,
                                                        séchage) ne crée pas de contrainte à déformation fixée
    E_u = E*(T, M) / (1 − ε_p)³                         🟣 Gibson–Ashby à la densité actuelle (décharge raide
                                                        d'un bois densifié ; sert aussi à l'ouverture, E5)
    ε̇_p = ε̇_ref · exp((σ / σ_y(ε_p) − 1) / C)            🟠/🔵 écoulement d'Eyring
    σ_y(ε_p) = σ_b(ε_p + ε_y)                           limite d'écoulement = loi de couche d'E3b (squelette),
                                                        décalée de la déformation élastique au seuil ε_y

Pendant l'écoulement σ = σ_y (1 + C ln(ε̇_p / ε̇_ref)) : terme de vitesse de Johnson–Cook 🔵.
  - Limite C → 0 : plasticité indépendante du temps, squelette d'E3b (au décalage élastique près).
  - Maintien (course fixée) : relaxation logarithmique ; le ramollissement (chauffage) accélère
    l'écoulement, le séchage le freine sans créer de contrainte.
  - Sous le seuil : fluage d'Eyring très lent (σ = σ_y/2 : ε̇_p ≈ 3·10⁻³ ε̇_ref pour C = 0.09).
⚪ [HYP] C indépendant de T* (les maintiens mesurés ont la même forme pour tous les groupes, E4).
ε̇_ref = 1/60 s⁻¹ : vitesse nominale de la phase A (20 mm/min sur 20 mm), convention.

Un pas (couches en série, presse en série), Newton sur (σ, q_i = ln Δε_p,i) :
    r_i = C (q_i − ln(ε̇_ref dt)) − σ / σ_y,i(ε_p,i) + 1 = 0
    ε_i = ε_i,prec + (σ − σ_prec) / E_u,i + Δε_p,i
    R   = Σ h0_i ε_i + σ A / k − u = 0
"""
from __future__ import annotations

import numpy as np

from .couches_serie import EtatsCouches

EPS_REF_PAR_S = 1.0 / 60.0


def amorce_contact(x: np.ndarray, delta_cl) -> tuple[np.ndarray, np.ndarray]:
    """E4h 🟠 fermeture PROGRESSIVE des lumens : les lumens (fibres, vaisseaux) ne se ferment pas tous à
    l'effondrement ; leurs déformations de fermeture sont réparties uniformément sur Δ_cl après le seuil.
    Chaque lumen fermé ajoute son contact : g(x) = ∫ (x − e)⁺ de / Δ_cl, soit x²/(2Δ_cl) puis x − Δ_cl/2.
    Δ_cl = 0 redonne g = x (contact dès l'effondrement, E3b). Renvoie g et g'."""
    d = np.asarray(delta_cl, float)
    if not np.any(d > 0):
        return x, np.ones_like(x)
    d = np.maximum(d, 1e-12)
    g = np.where(x < d, x * x / (2 * d), x - d / 2)
    dg = np.where(x < d, x / d, 1.0)
    return g, dg


def _delta_cl(et: EtatsCouches, ey):
    th = getattr(et, "fermeture_lumens", 0.0) or 0.0
    return th * np.maximum(et.eD - ey, 0.0)


def squelette(p: np.ndarray, et: EtatsCouches) -> tuple[np.ndarray, np.ndarray]:
    """σ_b(p) et dσ_b/dp, loi de couche d'E3b (additive ou Gibson-Ashby), vectorisé."""
    lo = et.sc * (1 - et.delta)
    ey = lo / et.E
    eD = et.eD
    e1 = eD * (1.0 - et.D ** (-1.0 / et.m))
    x = np.maximum(p - ey, 0.0)
    if et.loi == "additive":
        a = 2 * et.delta * et.sc / np.maximum(e1 - ey, 1e-9)
        b = et.sc / et.D if et.b_dens is None else et.b_dens
        L = np.maximum(eD - p, 1e-9)
        if et.m == 1.0:
            g, dg = amorce_contact(x, _delta_cl(et, ey))
            post = lo + a * x + b * g / L
            dpost = a + b * (dg * L + g) / L ** 2
        else:   # contact des parois (σc/D)[((ε_D − ε_y)/(ε_D − ε))^m − 1] : m = 1 redonne la forme ci-dessus
            Ly = np.maximum(eD - ey, 1e-9)
            r = np.where(p > ey, Ly / L, 1.0)
            post = lo + a * x + b * (r ** et.m - 1.0)
            dpost = a + np.where(p > ey, b * et.m * r ** et.m / L, 0.0)
    else:
        hi = et.sc * (1 + et.delta)
        pl = lo + (hi - lo) * x / np.maximum(e1 - ey, 1e-9)
        dpl = (hi - lo) / np.maximum(e1 - ey, 1e-9) * np.ones_like(p)
        L = np.maximum(eD - p, 1e-9)
        de = hi / et.D * (eD / L) ** et.m
        dde = de * et.m / L
        post = np.where(p <= e1, pl, de)
        dpost = np.where(p <= e1, dpl, dde)
    s = np.where(p < ey, et.E * p, post)
    ds = np.where(p < ey, et.E, dpost)
    return s, ds


def module_decharge(p: np.ndarray, et: EtatsCouches) -> np.ndarray:
    E = et.E
    Er = getattr(et, "E_r", None)
    if Er is not None and _E_R_ACTIF:
        # E14 🟠 : cellules intactes → module élastique E ; parois effondrées → module relaxé E_r (celui qui pilote
        # l'effondrement). Passage progressif sur la déformation élastique au seuil ε_y. Aucun paramètre.
        ey = np.maximum(et.sc * (1 - et.delta) / et.E, 1e-6)
        E = Er + (et.E - Er) * np.exp(-np.abs(p) / ey)
    return E / np.clip(1.0 - p, 0.05, 1.0) ** 3


_E_R_ACTIF = True


def limite(ep: np.ndarray, et: EtatsCouches) -> tuple[np.ndarray, np.ndarray]:
    """σ_y(ε_p) et dσ_y/dε_p : squelette décalé de la déformation élastique au seuil.
    E4e, effondrement progressif (écrouissage de Voce, comme pour les aciers) 🟠 : les cellules les plus faibles
    (vaisseaux, parois fines) cèdent d'abord, à (1 − β) σ_c, puis le seuil sature vers le plateau sur une
    déformation ε_t : σ_y = σ_b · (1 − β exp(−ε_p/ε_t)). β = 0 : seuil net (E4d)."""
    ey = et.sc * (1 - et.delta) / et.E
    sb, dsb = squelette(ep + ey, et)
    if et.beta > 0:
        g = 1.0 - et.beta * np.exp(-ep / et.eps_t)
        dg = et.beta / et.eps_t * np.exp(-ep / et.eps_t)
        sb, dsb = sb * g, dsb * g + sb * dg
    if et.pic > 0:
        # E4f : amorçage d'une bande (crochet de Lüders) : seuil (1 + pic) σ_y tant que ni la couche ni son
        # voisinage (ε_p moyennée sur la bande, pas précédent) n'a commencé à s'effondrer ; une fois une bande
        # amorcée, le front se propage au seuil σ_y (sans pic) dans les couches voisines.
        local = ep >= (et.ep_voisin if et.ep_voisin is not None else 0.0)
        x = np.maximum(ep, et.ep_voisin) if et.ep_voisin is not None else ep
        g = 1.0 + et.pic * np.exp(-x / et.eps_t)
        dg = np.where(local, -et.pic / et.eps_t * np.exp(-x / et.eps_t), 0.0)
        sb, dsb = sb * g, dsb * g + sb * dg
    return sb, dsb


def pas(u_mm: float, h0_mm: np.ndarray, eps_prec: np.ndarray, ep_prec: np.ndarray, s_prec: float,
        et: EtatsCouches, aire_mm2: float, k_N_mm: float | None, dt_s: float, C: float,
        q0: np.ndarray | None = None, eps_ref: float = EPS_REF_PAR_S, it_max: int = 60, tol: float = 1e-10):
    """Un pas implicite. Renvoie (σ, ε_p, ε, q)."""
    n = len(h0_mm)
    souple = aire_mm2 / k_N_mm if k_N_mm else 0.0
    ln_ref = np.log(eps_ref * dt_s)
    q = np.full(n, ln_ref - 8.0) if q0 is None else q0.copy()
    sig = max(float(s_prec), 0.0)
    eD_lim = et.eD - 1e-6
    pp = et.p_pores if et.p_pores is not None else 0.0          # E4f : contrainte effective σ' = σ − p
    pp0 = et.p_pores_prec if et.p_pores_prec is not None else pp
    # E6 🔵 fluage mécanosorptif (Armstrong & Kingston 1960, Grossman 1976) : une variation d'humidité sous
    # contrainte ajoute une déformation irréversible dε_ms = μ (σ/E*) |dM| (explicite : σ et dM du pas précédent).
    # Forme sans dimension : la complaisance mécanosorptive de la paroi (m_p ≈ 0.12–0.17 GPa⁻¹, Salinas et al. 2022)
    # est amplifiée dans le solide cellulaire comme la complaisance élastique (E_s/E*) : μ = m_p E_s ≈ 2.
    dms = et.d_ms if et.d_ms is not None else 0.0
    if et.d_ms is not None:
        dms = np.minimum(et.d_ms, 0.5 * np.maximum(eD_lim - ep_prec, 0.0))
        ep_prec = ep_prec + dms
        eps_prec = eps_prec + dms
    if et.d_libre is not None:
        # E6 🔵 retrait hydrique (Wood Handbook) : la couche qui sèche s'amincit sans contrainte ; à course fixée,
        # elle décharge toute la pile. Déformation libre (ni plastique, ni élastique).
        eps_prec = eps_prec + et.d_libre
    if et.pic > 0:
        from .couches_serie import moyenne_non_locale
        et.ep_voisin = moyenne_non_locale(ep_prec, h0_mm, max(et.l_bande_mm, 3.0 * float(np.mean(h0_mm))))
    for _ in range(it_max):
        q = np.clip(q, -400.0, 0.0)
        dp = np.clip(np.exp(q), 1e-170, np.maximum(eD_lim - ep_prec, 1e-14) * 0.999)
        q = np.log(dp)
        ep = ep_prec + dp
        sy, dsy = limite(ep, et)
        sy = np.maximum(sy, 1e-12)
        Eu = module_decharge(ep, et)
        r = C * (q - ln_ref) - (sig - pp) / sy + 1.0
        eps = eps_prec + ((sig - pp) - (s_prec - pp0)) / Eu + dp
        R = float(np.dot(h0_mm, eps)) + sig * souple - u_mm
        drq = C + (sig - pp) * dsy * dp / sy ** 2
        drs = -1.0 / sy
        dRq = h0_mm * dp
        dRs = float(np.sum(h0_mm / Eu)) + souple
        num = R - float(np.dot(dRq, r / drq))
        den = dRs - float(np.dot(dRq, drs / drq))
        ds = -num / den
        dq = np.clip(-(r + drs * ds) / drq, -3.0, 3.0)
        sig_new = sig + ds
        if sig_new < 0:
            sig_new = 0.5 * sig
        sig = sig_new
        q = q + dq
        if abs(ds) < tol * max(sig, 1e-6) and np.max(np.abs(dq)) < 1e-8:
            break
    dp = np.clip(np.exp(np.clip(q, -400.0, 0.0)), 1e-170, np.maximum(eD_lim - ep_prec, 1e-14) * 0.999)
    ep = ep_prec + dp
    eps = eps_prec + ((sig - pp) - (s_prec - pp0)) / module_decharge(ep, et) + dp
    return sig, ep, eps, np.log(dp)


# ---------------------------------------------------------------------------------------------------------------
# E4h 🟠 (sur base 🔵) : DEUX BRANCHES EN PARALLÈLE dans chaque couche.
#   σ = σ_w + σ_c
#   σ_w : flambement des parois, élasto-viscoplastique (Eyring), seuil σ_wy(ε_p) = σ_c(1 − δ) + a ε_p
#         (plateau de la loi additive, SANS le contact) ; dσ_w = E_u (dε − dε_p)
#   σ_c : contact des parois écrasées, ÉLASTIQUE (ne relaxe pas) : σ_c = f_c(ε) = b (ε − ε_y)⁺ / (ε_D − ε),
#         la même fonction que le terme de contact d'E3b, mais de la déformation totale de la couche.
# Physique : le flambement est piloté par la lignine près de sa transition (visqueux) ; des parois pressées les
# unes contre les autres répondent surtout élastiquement (compression de la paroi pleine). Aucun paramètre de plus.
# Le contact est linéarisé sur le pas (tangente k_c = f_c'(ε_prec)) : erreur O(Δε²), Δε ≈ 0.002 par pas.
# ---------------------------------------------------------------------------------------------------------------

def contact(eps: np.ndarray, et: EtatsCouches, s_fix=0.0) -> tuple[np.ndarray, np.ndarray]:
    """f_c(ε) et f_c'(ε), branche de contact. E5 🟠 : s_fix = déformation FIXÉE du réseau de contacts (son état
    naturel avance par fluage de la matrice, voir fixation) ; le contact ne porte que ε − ε_y − s_fix."""
    ey = et.sc * (1 - et.delta) / et.E
    b = et.sc / et.D if et.b_dens is None else et.b_dens
    L = np.maximum(et.eD - eps, 1e-6)
    x = np.maximum(eps - ey - s_fix, 0.0)
    g, dg = amorce_contact(x, _delta_cl(et, ey))
    return b * g / L, np.where(x > 0, b * (dg * L + g) / L ** 2, 0.0)


def fixation(eps: np.ndarray, s_fix: np.ndarray, et: EtatsCouches, dt_s: float, tau_s) -> np.ndarray:
    """E5 🟠 fixation de la forme comprimée : l'état naturel du réseau de contacts (parois fléchies, lumens
    fermés) rejoint la forme imposée par fluage de la matrice lignine-hémicelluloses, ṡ = (ε − ε_y − s)/τ_f.
    C'est le mécanisme admis de la « fixation » au pressage à chaud (relaxation des contraintes internes
    stockées dans la matrice) ; implicite (exact pour τ constant sur le pas)."""
    ey = et.sc * (1 - et.delta) / et.E
    x = np.maximum(eps - ey - s_fix, 0.0)
    return s_fix + x * (1.0 - np.exp(-dt_s / np.maximum(tau_s, 1e-9)))


def _eps_contact(y, et: EtatsCouches, s_fix):
    """Inverse de f_c (Δ_cl = 0) : ε tel que b x/(ε_D − ε) = y, x = ε − ε_y − s."""
    ey = et.sc * (1 - et.delta) / et.E
    b = et.sc / et.D if et.b_dens is None else et.b_dens
    e0 = ey + s_fix
    y = np.maximum(y, 0.0)
    return (y * et.eD + b * e0) / (y + b)


def pas_force_deux(sig: float, eps_prec, ep_prec, sw_prec, s_fix, et: EtatsCouches, dt_s: float, C: float,
                   eps_ref: float = EPS_REF_PAR_S, it: int = 60):
    """E5 : un pas à contrainte imposée, deux branches (parois visqueuses ‖ contacts), écoulement des parois
    dans les DEUX sens (Eyring symétrique : en décharge, le réseau de contacts redresse les parois fléchies,
    freiné par leur seuil). Par couche, inconnue σ_w, résolue par dichotomie (G croissante) :
      G(σ_w) = σ_w − σ_w,prec − E_u (Δε(σ_w) − Δε_p(σ_w)), Δε : f_c(ε) = σ − σ_w ; Δε_p = signe · ε̇ dt exp((|σ_w|/σ_y − 1)/C).
    Renvoie (ε_p, ε, σ_w)."""
    Eu = module_decharge(np.abs(ep_prec), et)
    sy = np.maximum(seuil_parois(np.maximum(ep_prec, 0.0), et)[0], 1e-9)
    k = eps_ref * dt_s

    def dpf(sw):
        return np.sign(sw) * k * np.exp(np.minimum((np.abs(sw) / sy - 1.0) / C, 50.0))

    def G(sw, ouvert):
        dp = dpf(sw)
        e_new = np.where(ouvert, eps_prec + (sw - sw_prec) / Eu + dp, _eps_contact(sig - sw, et, s_fix))
        return sw - sw_prec - Eu * (e_new - eps_prec - dp), e_new, dp

    ey = et.sc * (1 - et.delta) / et.E
    # contact ouvert ? (σ_w = σ et ε ≤ ε_y + s)
    dp_o = dpf(np.full_like(eps_prec, sig))
    e_o = eps_prec + (sig - sw_prec) / Eu + dp_o
    ouvert = e_o <= ey + s_fix
    lo = np.minimum(sw_prec, sig) - 5.0 * sy - 1.0
    hi = np.full_like(eps_prec, sig)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        g, _, _ = G(mid, np.zeros_like(ouvert))
        lo = np.where(g < 0, mid, lo)
        hi = np.where(g >= 0, mid, hi)
    sw = np.where(ouvert, sig, 0.5 * (lo + hi))
    _, e_new, dp = G(sw, ouvert)
    e_new = np.where(ouvert, e_o, e_new)
    dp = np.where(ouvert, dp_o, dp)
    return ep_prec + dp, np.minimum(e_new, et.eD - 1e-6), sw


def seuil_parois(ep: np.ndarray, et: EtatsCouches) -> tuple[np.ndarray, np.ndarray]:
    """σ_wy(ε_p) : plateau de flambement sans le contact."""
    lo = et.sc * (1 - et.delta)
    ey = lo / et.E
    e1 = et.eD * (1.0 - et.D ** (-1.0 / et.m))
    a = 2 * et.delta * et.sc / np.maximum(e1 - ey, 1e-9)
    return lo + a * ep, a * np.ones_like(ep)


def pas_deux_branches(u_mm: float, h0_mm: np.ndarray, eps_prec: np.ndarray, ep_prec: np.ndarray,
                      sw_prec: np.ndarray, et: EtatsCouches, aire_mm2: float, k_N_mm: float | None, dt_s: float,
                      C: float, q0: np.ndarray | None = None, eps_ref: float = EPS_REF_PAR_S, it_max: int = 60,
                      tol: float = 1e-10, s_fix=0.0):
    """Un pas implicite, deux branches. Renvoie (σ, ε_p, ε, q, σ_w)."""
    n = len(h0_mm)
    souple = aire_mm2 / k_N_mm if k_N_mm else 0.0
    ln_ref = np.log(eps_ref * dt_s)
    q = np.full(n, ln_ref - 8.0) if q0 is None else q0.copy()
    fc0, kc = contact(eps_prec, et, s_fix)
    S0 = fc0 + sw_prec
    sig = max(float(np.dot(h0_mm, S0) / np.sum(h0_mm)), 0.0)
    eD_lim = et.eD - 1e-6
    for _ in range(it_max):
        q = np.clip(q, -400.0, 0.0)
        dp = np.clip(np.exp(q), 1e-170, np.maximum(eD_lim - ep_prec, 1e-14) * 0.999)
        q = np.log(dp)
        ep = ep_prec + dp
        sy, dsy = seuil_parois(ep, et)
        sy = np.maximum(sy, 1e-12)
        Eu = module_decharge(ep, et)
        Kt = Eu + kc
        de = (sig - S0 + Eu * dp) / Kt
        sw = sw_prec + Eu * (de - dp)
        r = C * (q - ln_ref) - sw / sy + 1.0
        R = float(np.dot(h0_mm, eps_prec + de)) + sig * souple - u_mm
        dsw_q = -Eu * kc * dp / Kt
        drq = C - dsw_q / sy + sw * dsy * dp / sy ** 2
        drs = -(Eu / Kt) / sy
        dRq = h0_mm * Eu * dp / Kt
        dRs = float(np.sum(h0_mm / Kt)) + souple
        num = R - float(np.dot(dRq, r / drq))
        den = dRs - float(np.dot(dRq, drs / drq))
        ds = -num / den
        dq = np.clip(-(r + drs * ds) / drq, -3.0, 3.0)
        sig_new = sig + ds
        if sig_new < 0:
            sig_new = 0.5 * sig
        sig = sig_new
        q = q + dq
        if abs(ds) < tol * max(sig, 1e-6) and np.max(np.abs(dq)) < 1e-8:
            break
    dp = np.clip(np.exp(np.clip(q, -400.0, 0.0)), 1e-170, np.maximum(eD_lim - ep_prec, 1e-14) * 0.999)
    ep = ep_prec + dp
    Eu = module_decharge(ep, et)
    de = (sig - S0 + Eu * dp) / (Eu + kc)
    eps = np.minimum(eps_prec + de, et.eD - 1e-6)
    sw = sw_prec + Eu * (de - dp)
    return sig, ep, eps, np.log(dp), sw
