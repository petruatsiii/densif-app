"""Comportement d'une classe de cellules de densité relative ρr = ρ0/ρ_paroi.

Structure à cellules (Gibson & Ashby 1997), avec la paroi de paroi.py. Depuis la v6.6 (effondrement = mousse), une seule
famille de lois, celle des cellules ouvertes en trois dimensions, déjà employée pour le bois par Wolcott (1989) :

  flexion des parois (élastique)   E* = C_E Es(t_el) ρr²  (C_E = 1), densité ACTUELLE : E_u = E*/(1 − x)²  (x : écrasement)
  flambement élastique             σ_el = 0.05 Es ρr²
  charnières plastiques            σ_pl = 0.3 σ_ys ρr^1.5   + rappel du réseau caoutchoutique σ_N = 0.05 E_N ρr²
  (v6.0–6.5, effondrement = nid_abeilles : σ_el = 0.22 Es (t/l)³, σ_pl = 2/3 σ_ys (t/l)², t/l tiré de ρr ; ces lois
  rendent la résistance trop sensible à la densité : exposant 3.1 contre 1.4 ± 0.4 mesuré à 10 % de déformation)
  effondrement                     σ_c = le plus faible des deux (raccord lisse d'exposant n)
  contact des parois               σ_d = (σ_c/D) x/(ε_D − x),  ε_D = 1 − α ρr (1 + M ρs/ρw)  (paroi gonflée par l'eau)

Deux parts dans la résistance à l'écrasement (comme les modèles de polymères vitreux de Boyce, Parks & Argon 1988) :
  - part DISSIPATIVE (seuil σ_A,c = (1 − ψ_c) σ_c) : écoulement intermoléculaire des charnières (Eyring) ;
  - part ÉLASTIQUE stockée (rappel σ_B) : flambement élastique, réseau caoutchoutique, contacts des parois.
    σ_B = σ_B,max(x) · δ/δ_s · min(1, x/x_y),  σ_B,max = ψ_c σ_c + σ_d(x) ;
    δ_s : écrasement ÉLASTIQUE stocké (part ψ = σ_B,max/σ_y de chaque incrément ; le reste est dissipé et définitif) ;
    δ : la part de δ_s encore non fixée ; x_y = σ_c/E* : mise en charge élastique de la cellule.

Écoulement (Eyring, dans les deux sens) sous la contrainte effective σ_A = σ − σ_B :
    dx/dt = ε̇_ref [exp((σ_A − σ_A,c)/σ_v) − exp((−σ_A − σ_A,c)/σ_v)],
    σ_v = k_B T/(V* · 100 MPa) · (σ_c + σ_d)    (travail d'activation constant, option sensibilite_vitesse_constante,
    active par défaut ; l'ancienne forme (k_B T/V*) C_pl (t/l)² (1 + σ_d/σ_c) reste dans le code, désactivée). Charge : x augmente et δ avec lui.
Ouverture : si σ_B dépasse σ + σ_A,c, la cellule reprend sa forme (même loi d'Eyring, en sens inverse) (x, δ et δ_s diminuent ensemble, au plus de δ) :
une couche
caoutchoutique (σ_A,c ≈ 0) revient presque tout de suite, une couche vitreuse reste « gelée » (mémoire de forme).
La fixation (mobilite.py) et le séchage sous charge effacent δ : la forme comprimée devient la forme naturelle.
"""
from __future__ import annotations

import math

from ._jit import jit
from .parametres import P_s_eD, P_opt_densif, P_opt_collage_total, P_opt_C_constant, P_opt_recouvrance_mobilite, P_opt_contacts_elastiques, P_C_E, P_n_E, P_C_el, P_C_pl, P_D_dens, P_alpha, P_rho_s, P_n_min, P_Vact_m3, P_opt_mousse, P_opt_flambement, P_opt_charnieres, P_f_vitesse

K_B = 1.380649e-23
EPS_REF = 1.0 / 60.0       # vitesse de référence (1/s) : nominale des essais de la phase A (convention, comme le v5)


@jit
def proprietes(tl, rr, Ew, EN, sys_, M, T_C, Ew_el, p):
    """(σ_c, ψ_c, ε_D, E*, σ_v0) d'une classe de cellules (MPa, -, -, MPa, MPa).
    Ew : module de paroi à l'échelle de l'effondrement ; Ew_el : à l'échelle de la réponse élastique."""
    tl2 = tl * tl
    tl3 = tl2 * tl
    if p[P_opt_mousse] > 0.5:          # structure à cellules en 3 dimensions : ρr² (flambement, réseau), ρr^1.5 (charnières)
        tl3 = rr * rr
        tl2 = rr * math.sqrt(rr)
    s_el = p[P_C_el] * Ew * tl3
    s_N = p[P_C_el] * EN * tl3
    s_pl = p[P_C_pl] * sys_ * tl2
    a = s_pl + s_N
    n = p[P_n_min]
    s_c = (s_el ** (-n) + a ** (-n)) ** (-1.0 / n)
    wb = (s_c / s_el) ** n                       # part du flambement dans le mécanisme d'effondrement
    psi_c = wb + (1.0 - wb) * s_N / a
    if p[P_opt_flambement] < 0.5:        # ablation : charnières et réseau seuls
        s_c = a
        psi_c = s_N / a
    elif p[P_opt_charnieres] < 0.5:      # ablation : flambement élastique seul
        s_c = s_el
        psi_c = 1.0
    Mg = M if M < 0.30 else 0.30
    eD = 1.0 - p[P_alpha] * rr * (1.0 + Mg * p[P_rho_s] / 1000.0)
    if eD < 0.05:
        eD = 0.05
    E0 = p[P_C_E] * Ew_el * rr ** p[P_n_E]
    if p[P_opt_C_constant] > 0.5:
        # travail d'activation V*·σ_paroi constant : σ_v = (k_B T / (V* σ_w,ref)) σ_c, σ_w,ref = 100 MPa (convention)
        sv = K_B * (T_C + 273.15) / p[P_Vact_m3] / 1e8 * s_c
    else:
        sv = K_B * (T_C + 273.15) / p[P_Vact_m3] / 1e6 * p[P_C_pl] * tl2
    return s_c, psi_c, eD, E0, sv * p[P_f_vitesse]


@jit
def _contact1(x, s_c, eD, D, ga):
    g = eD - x
    if g < 1e-9:
        g = 1e-9
    if ga:
        u = eD / (D * g) - 1.0
        w = 0.02
        q = math.sqrt(u * u + w * w)
        return s_c * 0.5 * (u + q), s_c * 0.5 * (1.0 + u / q) * eD / (D * g * g)
    if x <= 0.0:
        return 0.0, s_c / D / eD
    return s_c / D * x / g, s_c / D * eD / (g * g)


@jit
def contact(x, s_c, eD, p):
    """σ_d (MPa) et sa dérivée par rapport à x.

    additive (v6.1)   : σ_d = (σ_c/D) x/(ε_D − x), ajouté dès le début de l'effondrement ;
    gibson_ashby      : Gibson & Ashby 1997 (densification) : σ = max(σ_c, (σ_c/D) ε_D/(ε_D − x)) — plateau plat
                        (l'effondrement se propage par bandes à contrainte constante), puis contact des parois quand
                        les cellules sont effondrées : σ_d = σ_c ⟨ε_D/(D(ε_D − x)) − 1⟩ (raccord lisse).
    Dispersion de la densité locale (s_eD) : la contrainte de propagation est celle de la cellule moyenne, mais le
    blocage dépend de la densité locale : 1 − ε_D ∝ ρr,local (log-normale, 3 points de Gauss–Hermite, moyenne à
    déformation égale — les cellules d'une bande sont en parallèle)."""
    D = p[P_D_dens]
    ga = p[P_opt_densif] > 0.5
    s = p[P_s_eD]
    if s <= 0.0:
        return _contact1(x, s_c, eD, D, ga)
    r3 = math.sqrt(3.0)
    sd = 0.0
    dsd = 0.0
    for k in range(3):
        xk = (k - 1) * r3
        wk = 2.0 / 3.0 if k == 1 else 1.0 / 6.0
        ek = 1.0 - (1.0 - eD) * math.exp(s * xk - 0.5 * s * s)
        if ek < 0.05:
            ek = 0.05
        a, b = _contact1(x, s_c, ek, D, ga)
        sd += wk * a
        dsd += wk * b
    return sd, dsd


@jit
def module_actuel(E0, x, nE):
    u = 1.0 - x
    if u < 0.02:
        u = 0.02
    return E0 / u ** nE


@jit
def fraction_rappel(x, x0, d0, ds0, psi, xy):
    """Fraction f de la contrainte de rappel encore active et df/dx, pour un écrasement x en fin de pas.

    δ (mémoire non fixée) et δ_s (mémoire stockée) : à la charge, la part élastique ψ de chaque incrément est
    stockée dans les deux ; à la recouvrance, les deux diminuent ; la fixation ne réduit que δ. f = δ/δ_s, avec la
    mise en charge élastique de la cellule (x < x_y)."""
    D = x - x0
    c = psi if D > 0.0 else 1.0
    d = d0 + c * D
    s = ds0 + c * D
    if s <= 1e-14:
        f = 1.0
        df = 0.0
    else:
        f = d / s
        df = c * (ds0 - d0) / (s * s)
    if f > 1.0:
        f = 1.0
        df = 0.0
    if f < 0.0:
        f = 0.0
        df = 0.0
    if x < xy:
        g = x / xy if x > 0.0 else 0.0
        return f * g, df * g + f / xy
    return f, df


@jit
def _vitesse(sig, x, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p):
    """(dx/dt, d(dx/dt)/dx, d(dx/dt)/dσ) au point x."""
    sd, dsd = contact(x, s_c, eD, p)
    kc = p[P_opt_contacts_elastiques]
    kn = kc if p[P_opt_collage_total] > 0.5 else 1.0     # collage aussi des parois flambées qui se touchent
    smax = kn * psi_c * s_c + kc * sd
    f, df = fraction_rappel(x, x0, d0, ds0, psi, xy)
    sB = smax * f
    dsB = kc * dsd * f + smax * df
    sAc = (1.0 - kn * psi_c) * s_c + (1.0 - kc) * sd
    sv = sv0 * (1.0 + sd / s_c)
    sA = sig - sB
    a1 = (sA - sAc) / sv
    a2 = (-sA - sAc) / sv
    if a1 > 600.0:
        a1 = 600.0
    if a2 > 600.0:
        a2 = 600.0
    e1 = math.exp(a1)
    e2 = math.exp(a2)
    # écrasement et recouvrance à la vitesse de référence (Eyring) ; option : recouvrance à la vitesse de la mobilité
    # de la matrice 1/τ(T*) (WLF) — testée et rejetée (journal, étape A8)
    k2 = 1.0 / tau_r if p[P_opt_recouvrance_mobilite] > 0.5 else EPS_REF
    r = EPS_REF * e1 - k2 * e2
    drds = (EPS_REF * e1 + k2 * e2) / sv      # dérivée par rapport à σ_A (σ_v supposé figé sur le pas)
    return r, -drds * dsB, drds


@jit
def part_elastique(x, s_c, psi_c, eD, p):
    """ψ = σ_B,max/σ_y : part élastique (récupérable) de la résistance à l'écrasement."""
    sd, _ = contact(x, s_c, eD, p)
    kc = p[P_opt_contacts_elastiques]
    kn = kc if p[P_opt_collage_total] > 0.5 else 1.0
    return (kn * psi_c * s_c + kc * sd) / (s_c + sd)


@jit
def ecrasement(sig, x0, d0, ds0, dt, s_c, psi_c, eD, sv0, xy, tau_r, p):
    """Écrasement x en fin de pas sous sig (Euler implicite) et dx/dσ. x ∈ [x0 − d0, ε_D)."""
    psi = part_elastique(x0, s_c, psi_c, eD, p)
    lo = x0 - d0
    if lo < 0.0:
        lo = 0.0
    hi = eD * (1.0 - 1e-7)
    if x0 > hi:                    # couche déjà pleine qui reprend de l'eau : la paroi gonfle et repousse (volume)
        return hi, 0.0
    # H(x) = x − x0 − dt v(x), croissante
    r, drdx, drds = _vitesse(sig, lo, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p)
    if lo - x0 - dt * r >= 0.0:
        return lo, 0.0
    r, drdx, drds = _vitesse(sig, hi, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p)
    if hi - x0 - dt * r <= 0.0:
        return hi, 0.0
    x = x0
    if x < lo:
        x = lo
    for _ in range(80):
        r, drdx, drds = _vitesse(sig, x, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p)
        H = x - x0 - dt * r
        if H > 0.0:
            hi = x
        else:
            lo = x
        Hp = 1.0 - dt * drdx
        xn = x - H / Hp
        if not (xn > lo and xn < hi):
            xn = 0.5 * (lo + hi)
        if abs(xn - x) < 1e-14 or hi - lo < 1e-14:
            x = xn
            break
        x = xn
    r, drdx, drds = _vitesse(sig, x, x0, d0, ds0, psi, s_c, psi_c, eD, sv0, xy, tau_r, p)
    Hp = 1.0 - dt * drdx
    return x, dt * drds / Hp
