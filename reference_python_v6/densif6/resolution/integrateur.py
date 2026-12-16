"""Boucle en temps du v6 : chaleur, eau et mécanique couplées, couche par couche (noyau compilé par Numba).

À chaque pas, dans l'ordre :
  1. état de chaque couche : Tg(M) de la lignine et des hémicelluloses, T*, module de la paroi, seuil, mobilité ;
  2. EAU : chaque couche perd (ou reprend) de l'eau selon la vapeur de ses lumens (isotherme), par les vaisseaux
     encore ouverts vers les bords (diffusion + Darcy au-delà de p_atm) et par les faces à l'air ; la chaleur de
     désorption est prise à la couche (bilan implicite : une couche ne peut pas sécher plus que sa chaleur) ;
  3. CHALEUR : conduction implicite entre couches et vers les plateaux ou l'air ;
  4. MÉCANIQUE : même contrainte dans toutes les couches (équilibre 1D), en série avec la presse ; chaque classe de
     cellules s'écrase (Eyring) ou reprend sa forme (mémoire) ; contrainte trouvée par Newton protégé ;
  5. MÉMOIRE : la part élastique de l'écrasement est stockée, puis fixée (hydrolyse du réseau, séchage sous
     charge) ; fluage mécanosorptif.

Segments du protocole (tableau seg, une ligne par segment) :
  0 pose      [durée]                         contrainte nulle, posée sur le plateau inférieur, face haute à l'air
  1 charge    [course visée mm, vitesse mm/s]  traverse pilotée en déplacement
  2 maintien  [durée]                         traverse bloquée
  3 remontée  [vitesse mm/s, force d'arrêt N] traverse qui remonte jusqu'à la force d'arrêt (ou perte de contact)
  4 force     [force N, durée]                force imposée (suivi à 200 N, maintien à force constante)
  5 sortie    [durée]                         hors presse, les deux faces à l'air ambiant
"""
from __future__ import annotations

import math

import numpy as np

from ..physique._jit import jit
from ..physique.cellules import ecrasement, fraction_rappel, module_actuel, part_elastique, proprietes, contact
from ..physique.eau import (activite, chaleur_desorption_J_kg, diffusivite_vapeur_air, rho_vapeur, rho_vapeur_patm,
                            P_ATM)
from ..physique.mobilite import tau_fixation_s, tau_mobilite_s
from ..physique.parametres import (P_mu, P_K_L, P_f_T, P_mu_g, P_n_ferm, P_rho_v_amb, P_T_iso_max, P_opt_memoire,
                                   P_opt_mecano, P_opt_fix_sechage, P_C_E, P_t_el, P_t_eff, P_n_E, P_opt_contacts_elastiques, P_lam_ct, P_sig0_ct, P_R_reseau, P_s_fix, P_opt_collage_total, P_opt_vaisseaux_couche, P_opt_ct_memoire)
from ..physique.paroi import module_paroi, module_paroi_caoutchouc, module_paroi_vitreux_ref, seuil_paroi
from ..physique.thermique import chaleur_massique, conduction_implicite, conductivite
from ..physique.transition_vitreuse import tg_hemicelluloses_C, tg_lignine_C

POSE, CHARGE, MAINTIEN, REMONTEE, FORCE, SORTIE = 0, 1, 2, 3, 4, 5


@jit
def _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur):
    """Propriétés de chaque classe de cellules de chaque couche à (T, M)."""
    N = T.shape[0]
    NE = tl.shape[0]
    EN = module_paroi_caoutchouc(p)
    for i in range(N):
        TsL = T[i] - tg_lignine_C(M[i], p)
        TsH = T[i] - tg_hemicelluloses_C(M[i], p)
        Ew = module_paroi(TsL, TsH, T[i], p[P_t_eff], p)
        Ew_el = module_paroi(TsL, TsH, T[i], p[P_t_el], p)
        ENi = EN if EN < Ew else Ew
        sys_ = seuil_paroi(TsL, TsH, p)
        taur[i] = tau_mobilite_s(T[i], TsL, p)
        for e in range(NE):
            a, b, c, d, f = proprietes(tl[e], rr[e], Ew, ENi, sys_, M[i], T[i], Ew_el, p)
            sc[i, e] = a
            psic[i, e] = b
            eD[i, e] = c
            E0[i, e] = d
            sv[i, e] = f


@jit
def _pas_eau(T, M, h0, eps_c, x, rho0, Lm, Wm, tab, fv, rrv, rr_bois, pop, poids, eD2,
             faces_air_bas, faces_air_haut, h_m, dt, p, dM_out):
    """Séchage de chaque couche (implicite, bilan d'énergie local). Modifie T et M ; dM_out = M_avant − M_après."""
    N = T.shape[0]
    NE = poids.shape[0]
    Tiso = p[P_T_iso_max]
    rv_inf = p[P_rho_v_amb]
    for i in range(N):
        # ouverture des vaisseaux de la couche (0 = tous écrasés)
        num = 0.0
        den = 0.0
        for e in range(NE):
            if pop[e] == 0:
                num += poids[e] * x[i, e] / eD2[i, e]
                den += poids[e]
        o = 1.0 - num / den if den > 0 else 0.0
        if o < 0.0:
            o = 0.0
        phiL = fv * (1.0 - rrv) * o                    # lumens de vaisseaux ouverts (conduits le long du fil)
        phiT = 1.0 - rr_bois / max(1.0 - eps_c[i], 1e-3)  # porosité ouverte totale
        if phiT < 0.0:
            phiT = 0.0
        Dva = diffusivite_vapeur_air(T[i], p)
        lam_diff = math.pi ** 2 * Dva * (phiL / (Lm * Lm) + p[P_f_T] * phiT / (Wm * Wm))
        lam_D = math.pi ** 2 * p[P_K_L] * o ** p[P_n_ferm] * P_ATM / (p[P_mu_g] * Lm * Lm)
        surf = 0.0
        if i == 0 and faces_air_bas:
            surf += h_m / h0[i]
        if i == N - 1 and faces_air_haut:
            surf += h_m / h0[i]
        Cv = rho0 * (1.0 + M[i]) * chaleur_massique(T[i], M[i], p)     # J/(m³ K)
        Lat = chaleur_desorption_J_kg(T[i], M[i], p)
        beta = Lat * rho0 / Cv
        # F(ΔM) = ΔM − dt R(M − ΔM, T − β ΔM)/ρ0, croissante ; racine par dichotomie
        lo = -0.02
        hi = M[i]
        for _ in range(45):
            dm = 0.5 * (lo + hi)
            Mn = M[i] - dm
            Tn = T[i] - beta * dm
            rv = rho_vapeur(Mn, Tn, tab, Tiso)
            R = (lam_diff + surf) * (rv - rv_inf)
            ex = rv - rho_vapeur_patm(Tn)
            if ex > 0.0:
                R += lam_D * ex
            F = dm - dt * R / rho0
            if F > 0.0:
                hi = dm
            else:
                lo = dm
        dm = 0.5 * (lo + hi)
        if dm > M[i]:
            dm = M[i]
        M[i] -= dm
        T[i] -= beta * dm
        dM_out[i] = dm


@jit
def _reponse(sig, N, NE, h0mm, x0, d0, ds0, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_out, eps_out, cperm):
    """Écrasement de la pièce (mm) sous sig et sa dérivée ; remplit x_out (classes) et eps_out (couches)."""
    tot = 0.0
    dtot = 0.0
    for i in range(N):
        el = 0.0
        de = 0.0
        for e in range(NE):
            xn, dx = ecrasement(sig, x0[i, e], d0[i, e], ds0[i, e], dt, sc[i, e], psic[i, e], eD[i, e], sv[i, e],
                                sc[i, e] / E0[i, e], taur[i], p)
            Eu = module_actuel(E0[i, e], xn, p[P_n_E])
            u = 1.0 - xn
            if u < 0.02:
                u = 0.02
            # contact rugueux des parois en contact (Greenwood–Williamson) : déformation élastique instantanée
            # λ ln(1 + σ/σ0), sur la fraction de lumens fermés x/ε_D (déformation des aspérités, collées ou non)
            g = xn / eD[i, e] if xn < eD[i, e] else 1.0
            lk = p[P_lam_ct]
            if p[P_opt_ct_memoire] > 0.5:
                # contacts élastiques non encore fixés (option contact_memoire) : la part réversible de leur
                # déformation suit la mémoire non fixée δ/δ_s ; la part fixée devient permanente (cperm)
                fm = d0[i, e] / ds0[i, e] if ds0[i, e] > 1e-12 else 1.0
                if fm > 1.0:
                    fm = 1.0
                lk = lk * fm
            ct = lk * g * math.log(1.0 + sig / p[P_sig0_ct])
            el += poids[e] * (sig / Eu + xn + ems[i, e] + ct + cperm[i, e])
            de += poids[e] * (1.0 / Eu + dx * (1.0 - p[P_n_E] * sig / (Eu * u)) + lk * g / (p[P_sig0_ct] + sig)
                              + dx * lk * math.log(1.0 + sig / p[P_sig0_ct]) / eD[i, e])
            x_out[i, e] = xn
        eps_out[i] = el
        tot += h0mm[i] * el
        dtot += h0mm[i] * de
    return tot, dtot


@jit
def simuler_noyau(seg, h0, rho0, T_init, M_init, A_mm2, k_N_mm, Lm, Wm, T_plateau, T_air_enceinte, h_air_enceinte,
                  T_amb, h_amb, poids, rr, tl, pop, fv, rrv, rr_bois, tab, p, dts, n_max):
    N = h0.shape[0]
    NE = poids.shape[0]
    nseg = seg.shape[0]
    h0mm = h0 * 1e3
    T = T_init.copy()
    M = M_init.copy()
    x = np.zeros((N, NE))          # écrasement de chaque classe de cellules
    dmem = np.zeros((N, NE))       # mémoire élastique non fixée δ (somme des modes)
    dmode = np.zeros((N, NE, 3))   # modes de fixation (temps τ_fix · m_q, log-normale de largeur s_fix)
    w_mode = np.array([1.0 / 6.0, 2.0 / 3.0, 1.0 / 6.0])
    dmode_av = np.zeros(3)
    m_mode = np.array([math.exp(-math.sqrt(3.0) * p[P_s_fix]), 1.0, math.exp(math.sqrt(3.0) * p[P_s_fix])])
    dsto = np.zeros((N, NE))       # mémoire élastique stockée δ_s
    ems = np.zeros((N, NE))        # fluage mécanosorptif
    cperm = np.zeros((N, NE))      # déformation de contact fixée (option contact_memoire)
    eps_c = np.zeros(N)
    x_new = np.zeros((N, NE))
    eps_new = np.zeros(N)
    dM = np.zeros(N)
    sc = np.zeros((N, NE))
    psic = np.zeros((N, NE))
    eD = np.zeros((N, NE))
    E0 = np.zeros((N, NE))
    sv = np.zeros((N, NE))
    eD_v = np.zeros((N, NE))
    taur = np.zeros(N)
    Cap = np.zeros(N)
    hc = np.zeros(N)
    kc = np.zeros(N)
    Ev_ref = module_paroi_vitreux_ref(p)
    Estar_v = np.zeros(NE)
    for e in range(NE):
        Estar_v[e] = p[P_C_E] * Ev_ref * rr[e] ** p[P_n_E]
    fixe_sechage = p[P_opt_fix_sechage] > 0.5
    fixation = p[P_opt_memoire] > 0.5
    # enregistrements
    r_t = np.zeros(n_max)
    r_u = np.zeros(n_max)
    r_ub = np.zeros(n_max)
    r_s = np.zeros(n_max)
    r_seg = np.zeros(n_max, dtype=np.int64)
    r_T = np.zeros((n_max, N))
    r_M = np.zeros((n_max, N))
    s_T = np.zeros((nseg, N))
    s_M = np.zeros((nseg, N))
    s_eps = np.zeros((nseg, N))
    s_em = np.zeros((nseg, N))
    s_x = np.zeros((nseg, N))
    s_ems = np.zeros((nseg, N))
    s_fin = np.zeros((nseg, 4))          # t, course traverse, course bois, σ en fin de segment
    k = 0
    ub = 0.0
    t = 0.0
    u = 0.0          # course de la traverse depuis le contact (mm)
    sig = 0.0
    dsig_prec = 0.0
    ty_prec = -1
    h_m_enc = h_air_enceinte / 1200.0    # transfert de masse (Chilton–Colburn, Le ≈ 1 : h_m = h/(ρ c_p) de l'air)
    h_m_amb = h_amb / 1200.0
    _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur)
    for js in range(nseg):
        ty = int(seg[js, 0])
        t0 = t
        fini = False
        n_pas_seg = 0
        while not fini:
            # --- pas de temps ---
            if ty == POSE:
                dt = dts[3]
                if t + dt >= t0 + seg[js, 1] - 1e-9:
                    dt = t0 + seg[js, 1] - t
                    fini = True
            elif ty == CHARGE:
                dt = dts[0]
                du = seg[js, 2] * dt
                if u + du >= seg[js, 1] - 1e-12:
                    du = seg[js, 1] - u
                    dt = du / seg[js, 2]
                    fini = True
            elif ty == MAINTIEN or ty == FORCE or ty == SORTIE:
                dur = seg[js, 1] if ty != FORCE else seg[js, 2]
                dt = dts[2] * (1.0 + (t - t0) / 2.0)
                if dt > dts[1]:
                    dt = dts[1]
                if t + dt >= t0 + dur - 1e-9:
                    dt = t0 + dur - t
                    fini = True
            else:   # REMONTEE
                dt = dts[2]
            if dt <= 0.0:
                break
            t += dt
            n_pas_seg += 1
            # --- 1. eau (avec les vaisseaux du pas précédent) ---
            # ε_D de fermeture des vaisseaux : celui de la couche 0 pour toutes les couches (v6.0–6.3, constantes
            # calibrées ainsi) ou celui de chaque couche (option vaisseaux_par_couche, audit 14/12 : plus juste)
            for i in range(N):
                for e in range(NE):
                    eD_v[i, e] = eD[i, e] if p[P_opt_vaisseaux_couche] > 0.5 else eD[0, e]
            air_bas = ty == SORTIE
            air_haut = ty == POSE or ty == SORTIE
            hm = h_m_amb if ty == SORTIE else h_m_enc
            _pas_eau(T, M, h0, eps_c, x, rho0, Lm, Wm, tab, fv, rrv, rr_bois, pop, poids, eD_v,
                     air_bas, air_haut, hm, dt, p, dM)
            # --- 2. chaleur ---
            for i in range(N):
                Cap[i] = rho0 * h0[i] * (1.0 + M[i]) * chaleur_massique(T[i], M[i], p)
                hc[i] = h0[i] * (1.0 - eps_c[i])
                kc[i] = conductivite(rho0 / max(1.0 - eps_c[i], 0.05), M[i], p)
            if ty == POSE:
                T[:] = conduction_implicite(T, Cap, hc, kc, dt, 0, T_plateau, 0.0, 1, T_air_enceinte, h_air_enceinte)
            elif ty == SORTIE:
                T[:] = conduction_implicite(T, Cap, hc, kc, dt, 1, T_amb, h_amb, 1, T_amb, h_amb)
            else:
                T[:] = conduction_implicite(T, Cap, hc, kc, dt, 0, T_plateau, 0.0, 0, T_plateau, 0.0)
            # --- 3. propriétés de fin de pas ---
            _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur)
            # fluage mécanosorptif sous la contrainte du pas précédent (explicite)
            if p[P_opt_mecano] > 0.5 and sig > 0.0:
                for i in range(N):
                    for e in range(NE):
                        ems[i, e] += p[P_mu] * sig / Estar_v[e] * abs(dM[i])
            # --- 4. mécanique ---
            sig_old = sig
            if ty == POSE or ty == SORTIE:
                sig = 0.0
                ub, _ = _reponse(0.0, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm)
            elif ty == FORCE:
                sig = seg[js, 1] / A_mm2
                ub, _ = _reponse(sig, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm)
                u = ub + seg[js, 1] / k_N_mm if k_N_mm > 0 else ub
            else:
                if ty == CHARGE:
                    u += seg[js, 2] * dt
                elif ty == REMONTEE:
                    u -= seg[js, 1] * dt
                cm = A_mm2 / k_N_mm if k_N_mm > 0 else 0.0
                g0, _ = _reponse(0.0, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm)
                if g0 >= u:      # la traverse ne touche plus le bois
                    sig = 0.0
                    ub = g0
                else:
                    lo = 0.0
                    hi = -1.0
                    s = sig_old + dsig_prec if sig_old + dsig_prec > 0 else (sig_old if sig_old > 0 else 0.1)
                    for it in range(100):
                        tot, dtot = _reponse(s, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids,
                                             x_new, eps_new, cperm)
                        G = tot + s * cm - u
                        if G > 0.0:
                            hi = s
                        else:
                            lo = s
                        if abs(G) < 1e-7:
                            break
                        sn = s - G / (dtot + cm)
                        if hi < 0.0:
                            if sn <= lo:
                                sn = 2.0 * s + 0.1
                        elif sn <= lo or sn >= hi:
                            sn = 0.5 * (lo + hi)
                        s = sn
                    sig = s
                    ub, _ = _reponse(sig, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new,
                                     eps_new, cperm)
            dsig_prec = (sig - sig_old) if ty == ty_prec else 0.0
            ty_prec = ty
            # --- 5. mémoire : stockage, recouvrance, fixation (spectre de 3 modes de fixation) ---
            for i in range(N):
                kf = 0.0
                if fixation:
                    aw = activite(M[i], T[i], tab, p[P_T_iso_max])
                    kf = 1.0 / tau_fixation_s(T[i], aw, p)
                    if p[P_R_reseau] > 0.0:
                        kf += 1.0 / (p[P_R_reseau] * taur[i])     # relaxation du réseau (échange de liaisons H)
                for e in range(NE):
                    D = x_new[i, e] - x[i, e]
                    psi = part_elastique(x[i, e], sc[i, e], psic[i, e], eD[i, e], p)
                    c = psi if D > 0.0 else 1.0
                    dtot0 = dmode[i, e, 0] + dmode[i, e, 1] + dmode[i, e, 2]
                    ds = dsto[i, e] + c * D
                    if ds < 0.0:
                        ds = 0.0
                    for q in range(3):
                        if D > 0.0:
                            dq = dmode[i, e, q] + c * D * w_mode[q]
                        elif dtot0 > 1e-15:
                            dq = dmode[i, e, q] * (1.0 + D / dtot0)
                        else:
                            dq = 0.0
                        dmode_av[q] = dq if dq > 0.0 else 0.0
                        dq *= math.exp(-dt * kf * m_mode[q])
                        if dq < 0.0:
                            dq = 0.0
                        dmode[i, e, q] = dq
                    d = dmode[i, e, 0] + dmode[i, e, 1] + dmode[i, e, 2]
                    if fixe_sechage and dM[i] != 0.0 and ds > 1e-12 and d > 0.0:
                        sd, _ = contact(x_new[i, e], sc[i, e], eD[i, e], p)
                        kn = p[P_opt_contacts_elastiques] if p[P_opt_collage_total] > 0.5 else 1.0
                        sB = (kn * psic[i, e] * sc[i, e] + p[P_opt_contacts_elastiques] * sd) * d / ds
                        red = p[P_mu] * sB / Estar_v[e] * abs(dM[i])
                        f = 1.0 - red / d if red < d else 0.0
                        for q in range(3):
                            dmode[i, e, q] *= f
                        d *= f
                    if d > ds:
                        for q in range(3):
                            dmode[i, e, q] *= ds / d
                        d = ds
                    if p[P_opt_ct_memoire] > 0.5 and ds > 1e-12 and sig > 0.0:
                        # la part de la mémoire des contacts effacée par la fixation pendant ce pas devient permanente
                        dav = 0.0
                        for q in range(3):
                            dav += dmode_av[q]
                        fa = dav / ds if dav < ds else 1.0
                        fb = d / ds if d < ds else 1.0
                        if fb < fa:
                            gx = x_new[i, e] / eD[i, e] if x_new[i, e] < eD[i, e] else 1.0
                            cperm[i, e] += p[P_lam_ct] * gx * math.log(1.0 + sig / p[P_sig0_ct]) * (fa - fb)
                    dmem[i, e] = d
                    dsto[i, e] = ds
                    x[i, e] = x_new[i, e]
                eps_c[i] = eps_new[i]
            # --- enregistrement ---
            if k < n_max:
                r_t[k] = t
                r_u[k] = u
                r_ub[k] = ub
                r_s[k] = sig
                r_seg[k] = js
                r_T[k, :] = T
                r_M[k, :] = M
                k += 1
            if ty == REMONTEE and (sig * A_mm2 <= seg[js, 2] or sig <= 0.0):
                fini = True
            if n_pas_seg > 200000:
                fini = True
        # instantané de fin de segment
        s_fin[js, 0] = t
        s_fin[js, 1] = u
        s_fin[js, 2] = ub
        s_fin[js, 3] = sig
        for i in range(N):
            s_T[js, i] = T[i]
            s_M[js, i] = M[i]
            s_eps[js, i] = eps_c[i]
            a1 = 0.0
            a2 = 0.0
            a3 = 0.0
            for e in range(NE):
                a1 += poids[e] * dmem[i, e]
                a2 += poids[e] * x[i, e]
                a3 += poids[e] * ems[i, e]
            s_em[js, i] = a1
            s_x[js, i] = a2
            s_ems[js, i] = a3
    return (r_t[:k], r_u[:k], r_ub[:k], r_s[:k], r_seg[:k], r_T[:k], r_M[:k],
            s_T, s_M, s_eps, s_em, s_x, s_ems, s_fin)
