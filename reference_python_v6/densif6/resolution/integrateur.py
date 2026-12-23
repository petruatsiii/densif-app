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
from ..physique.eau import (activite, chaleur_desorption_J_kg, diffusivite_transverse, diffusivite_vapeur_air, rho_vapeur, rho_vapeur_patm, taux_coeur, part_bord,
                            P_ATM)
from ..physique.mobilite import tau_fixation_s, tau_mobilite_s
from ..physique.parametres import (P_mu, P_K_L, P_f_T, P_mu_g, P_n_ferm, P_rho_v_amb, P_T_iso_max, P_opt_memoire,
                                   P_opt_mecano, P_opt_fix_sechage, P_C_E, P_t_el, P_t_eff, P_n_E, P_opt_contacts_elastiques, P_lam_ct, P_sig0_ct, P_R_reseau, P_s_fix, P_opt_collage_total, P_opt_vaisseaux_couche, P_opt_ct_memoire,
                                   P_opt_visco_mem, P_opt_el_actuelle, P_opt_diff_transv, P_a_retrait, P_rho_s, P_opt_seuil_eyring, P_f_rad, P_opt_courts,
                                   P_f_latente, P_opt_sechage, P_opt_fermeture, P_opt_migration)
from ..physique.paroi import (module_paroi, module_paroi_caoutchouc, module_paroi_memoire, module_paroi_vitreux_ref,
                              retention, seuil_eyring, seuil_paroi)
from ..physique.thermique import chaleur_massique, conduction_implicite, conductivite
from ..physique.transition_vitreuse import tg_hemicelluloses_C, tg_lignine_C

POSE, CHARGE, MAINTIEN, REMONTEE, FORCE, SORTIE = 0, 1, 2, 3, 4, 5


@jit
def _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur, dt, defl, dL, dH, dflex, esh):
    """Propriétés de chaque classe de cellules de chaque couche à (T, M).

    Viscoélasticité avec mémoire (option) : defl = flexion cumulée des parois de la couche, dL et dH = la part de
    cette flexion dont la contrainte vitreuse (lignine, hémicelluloses) n'a pas encore relaxé, au début du pas ;
    dflex = flexion ajoutée au pas précédent (estimation de celle du pas). Chaque branche est un élément de Maxwell :
    dδ/dt = dflex/dt − δ/τ(T*). esh : retrait de la couche depuis l'humidité initiale."""
    N = T.shape[0]
    NE = tl.shape[0]
    EN = module_paroi_caoutchouc(p)
    Ev = module_paroi_vitreux_ref(p)
    for i in range(N):
        TsL = T[i] - tg_lignine_C(M[i], p)
        TsH = T[i] - tg_hemicelluloses_C(M[i], p)
        if p[P_opt_visco_mem] > 0.5:
            uL = dt / tau_mobilite_s(T[i], TsL, p)
            uH = dt / tau_mobilite_s(T[i], TsH, p)
            df = dflex[i]
            if defl[i] + df < 1e-9:
                df = 1e-9
            s = defl[i] + df
            zL = (dL[i] * math.exp(-min(uL, 700.0)) + df * retention(uL)) / s
            zH = (dH[i] * math.exp(-min(uH, 700.0)) + df * retention(uH)) / s
            Ew = module_paroi_memoire(TsL, TsH, zL, zH, p)
        else:
            Ew = module_paroi(TsL, TsH, T[i], p[P_t_eff], p)
        Ew_el = module_paroi(TsL, TsH, T[i], p[P_t_el], p)
        ENi = EN if EN < Ew else Ew
        if p[P_opt_seuil_eyring] > 0.5:
            sys_ = seuil_eyring(Ew, ENi, Ev, T[i], p)
        else:
            sys_ = seuil_paroi(TsL, TsH, p)
        taur[i] = tau_mobilite_s(T[i], TsL, p)
        for e in range(NE):
            a, b, c, d, f = proprietes(tl[e], rr[e], Ew, ENi, sys_, M[i], T[i], Ew_el, p)
            sc[i, e] = a
            psic[i, e] = b
            # retrait : le volume libéré par les parois qui sèchent est rendu par la couche entière (esh) ; la matière
            # pleine est donc atteinte pour un écrasement plus petit d'autant (pas de double compte)
            eD[i, e] = c - esh[i] if c - esh[i] > 0.05 else 0.05
            E0[i, e] = d
            sv[i, e] = f


@jit
def _bilan_eau(dm, M, T, beta, tab, Tiso, lam, lam_D, rv_inf, c, lam_W):
    """F(ΔM) du séchage implicite d'une couche (voir _pas_eau)."""
    Tn = T - beta * dm
    rv = rho_vapeur(M - dm, Tn, tab, Tiso)
    R = lam * (rv - rv_inf) + lam_W * (M - dm)
    ex = rv - rho_vapeur_patm(Tn)
    if ex > 0.0:
        R += lam_D * ex
    return dm - c * R


@jit
def _pas_eau(T, M, h0, eps_c, x, rho0, Lm, Wm, tab, fv, rrv, rr_bois, pop, poids, eD2,
             faces_air_bas, faces_air_haut, h_m, dt, p, dM_out, FoL, FoW):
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
        if p[P_opt_fermeture] < 0.5:                   # ablation : vaisseaux toujours ouverts
            o = 1.0
        phiL = fv * (1.0 - rrv) * o                    # lumens de vaisseaux ouverts (conduits le long du fil)
        phiT = 1.0 - rr_bois / max(1.0 - eps_c[i], 1e-3)  # porosité ouverte totale
        if phiT < 0.0:
            phiT = 0.0
        Dva = diffusivite_vapeur_air(T[i], p)
        lam_diff = math.pi ** 2 * Dva * (phiL / (Lm * Lm) + p[P_f_T] * phiT / (Wm * Wm))
        lam_W = 0.0
        if p[P_opt_diff_transv] > 0.5:
            # vers les bords en travers du fil : même diffusion que dans l'épaisseur (remplace le facteur 1/50 supposé)
            lam_diff = math.pi ** 2 * Dva * phiL / (Lm * Lm)
            va = 1.0 - rr_bois * (1.0 + M[i] * p[P_rho_s] / 1000.0) / max(1.0 - eps_c[i], 0.05)
            gL = math.pi ** 2          # premier mode de la diffusion vers deux bords (temps longs)
            gW = math.pi ** 2
            DW = diffusivite_transverse(M[i], T[i], va, p[P_rho_s], p, tab, Tiso)
            if p[P_opt_courts] > 0.5:
                # solution exacte de la plaque : M est l'humidité du MILIEU de la pièce (celle qui fixe la mécanique) ;
                # le bord, plus sec, ne compte que dans la masse d'eau perdue (part_bord)
                m1 = M[i] - 0.004 if M[i] > 0.004 else 0.0
                pente = (rho_vapeur(M[i] + 0.004, T[i], tab, Tiso) - rho_vapeur(m1, T[i], tab, Tiso)) / (M[i] + 0.004 - m1)
                dFo = Dva * phiL * max(pente, 0.0) / rho0 / (Lm * Lm) * dt
                gL = taux_coeur(FoL[i], dFo)
                FoL[i] += dFo
                dFo = DW / (Wm * Wm) * dt
                gW = taux_coeur(FoW[i], dFo)
                FoW[i] += dFo
            lam_diff = gL * Dva * phiL / (Lm * Lm)
            lam_W = rho0 * gW / (Wm * Wm) * DW
        lam_D = math.pi ** 2 * p[P_K_L] * o ** p[P_n_ferm] * P_ATM / (p[P_mu_g] * Lm * Lm)
        surf = 0.0
        if i == 0 and faces_air_bas:
            surf += h_m / h0[i]
        if i == N - 1 and faces_air_haut:
            surf += h_m / h0[i]
        Cv = rho0 * (1.0 + M[i]) * chaleur_massique(T[i], M[i], p)     # J/(m³ K)
        Lat = p[P_f_latente] * chaleur_desorption_J_kg(T[i], M[i], p)
        beta = Lat * rho0 / Cv
        # F(ΔM) = ΔM − dt R(M − ΔM, T − β ΔM)/ρ0 : R décroît avec ΔM, donc F' ≥ 1 et la racine est entre 0 et −F(0) ;
        # fausse position modifiée (Illinois), 1e-15 près
        f0 = _bilan_eau(0.0, M[i], T[i], beta, tab, Tiso, lam_diff + surf, lam_D, rv_inf, dt / rho0, lam_W)
        dm = -f0
        if abs(f0) > 1e-15:
            xa, fa = 0.0, f0
            xb = -f0 if -f0 < M[i] else M[i]
            fb = _bilan_eau(xb, M[i], T[i], beta, tab, Tiso, lam_diff + surf, lam_D, rv_inf, dt / rho0, lam_W)
            cote = 0
            dm = xb
            for _ in range(80):
                if fb == fa or abs(fb) < 1e-16:
                    dm = xb
                    break
                xc = xb - fb * (xb - xa) / (fb - fa)
                fc = _bilan_eau(xc, M[i], T[i], beta, tab, Tiso, lam_diff + surf, lam_D, rv_inf, dt / rho0, lam_W)
                dm = xc
                if abs(fc) < 1e-15 or abs(xb - xa) < 1e-16:
                    break
                if fc * fb < 0.0:
                    xa, fa = xb, fb
                    cote = 0
                else:
                    if cote == 1:
                        fa *= 0.5
                    cote = 1
                xb, fb = xc, fc
        if dm > M[i]:
            dm = M[i]
        M[i] -= dm
        T[i] -= beta * dm
        dM_out[i] = dm


@jit
def _reponse(sig, N, NE, h0mm, x0, d0, ds0, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_out, eps_out, cperm, esh, flex_out):
    """Écrasement de la pièce (mm) sous sig et sa dérivée ; remplit x_out (classes) et eps_out (couches)."""
    tot = 0.0
    dtot = 0.0
    # déformation élastique σ/E* de la couche ACTUELLE (épaisseur h0 (1 − x)) rapportée à h0 : exposant n + 1 (v6.5)
    nE = p[P_n_E] + 1.0 if p[P_opt_el_actuelle] > 0.5 else p[P_n_E]
    for i in range(N):
        el = 0.0
        de = 0.0
        for e in range(NE):
            xn, dx = ecrasement(sig, x0[i, e], d0[i, e], ds0[i, e], dt, sc[i, e], psic[i, e], eD[i, e], sv[i, e],
                                sc[i, e] / E0[i, e], taur[i], p)
            Eu = module_actuel(E0[i, e], xn, nE)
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
            de += poids[e] * (1.0 / Eu + dx * (1.0 - nE * sig / (Eu * u)) + lk * g / (p[P_sig0_ct] + sig)
                              + dx * lk * math.log(1.0 + sig / p[P_sig0_ct]) / eD[i, e])
            x_out[i, e] = xn
        flex_out[i] = el
        el += esh[i]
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
    defl = np.zeros(N)             # flexion cumulée des parois (option viscoelasticite_memoire)
    dvL = np.zeros(N)              # dont la contrainte vitreuse de la lignine n'a pas relaxé
    dvH = np.zeros(N)              # dont la contrainte vitreuse des hémicelluloses n'a pas relaxé
    flex = np.zeros(N)
    flex_new = np.zeros(N)
    dflex = np.zeros(N)
    esh = np.zeros(N)              # retrait depuis l'humidité initiale (option retrait)
    msec = np.zeros(N)
    FoL = np.zeros(N)              # avancement de la diffusion vers les bords (D t/l²), le long et en travers du fil
    FoW = np.zeros(N)
    kD = np.zeros(N)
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
    s_Mm = np.zeros((nseg, N))           # humidité moyenne de la couche, bords secs compris (bilan de masse)
    s_eps = np.zeros((nseg, N))
    s_em = np.zeros((nseg, N))
    s_x = np.zeros((nseg, N))
    s_ems = np.zeros((nseg, N))
    s_fin = np.zeros((nseg, 5))          # t, course traverse, course bois, σ en fin de segment
    k = 0
    ub = 0.0
    t = 0.0
    u_contact = 0.0
    u = 0.0          # course de la traverse depuis le contact (mm)
    sig = 0.0
    dsig_prec = 0.0
    ty_prec = -1
    h_m_enc = h_air_enceinte / 1200.0    # transfert de masse (Chilton–Colburn, Le ≈ 1 : h_m = h/(ρ c_p) de l'air)
    h_m_amb = h_amb / 1200.0
    _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur, dts[0], defl, dvL, dvH, dflex, esh)
    for js in range(nseg):
        ty = int(seg[js, 0])
        t0 = t
        fini = False
        n_pas_seg = 0
        if ty == CHARGE and u == 0.0 and p[P_a_retrait] > 0.0:
            # la traverse touche la pièce là où elle est : retirée (séchée) depuis la mesure de e0 ; la course de la
            # presse est comptée depuis ce contact
            u_contact = ub if ub > 0.0 else 0.0
            u = u_contact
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
                if u + du >= seg[js, 1] + u_contact - 1e-12:
                    du = seg[js, 1] + u_contact - u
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
            if p[P_opt_sechage] > 0.5:
                _pas_eau(T, M, h0, eps_c, x, rho0, Lm, Wm, tab, fv, rrv, rr_bois, pop, poids, eD_v,
                         air_bas, air_haut, hm, dt, p, dM, FoL, FoW)
            # humidité qui diffuse d'une couche à l'autre (même loi que pendant le conditionnement ; plateaux étanches)
            if p[P_opt_diff_transv] > 0.5 and p[P_opt_migration] > 0.5:
                for i in range(N):
                    va = 1.0 - rr_bois * (1.0 + M[i] * p[P_rho_s] / 1000.0) / max(1.0 - eps_c[i], 0.05)
                    msec[i] = rho0 * h0[i]
                    hc[i] = h0[i] * max(1.0 - eps_c[i], 0.05)
                    kD[i] = p[P_f_rad] * (diffusivite_transverse(M[i], T[i], va, p[P_rho_s], p, tab, p[P_T_iso_max])
                             * rho0 / max(1.0 - eps_c[i], 0.05))
                M[:] = conduction_implicite(M, msec, hc, kD, dt, 2, 0.0, 0.0, 2, 0.0, 0.0)
            for i in range(N):
                esh[i] = p[P_a_retrait] * (M_init[i] - M[i])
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
            _etat_couches(T, M, p, tl, rr, sc, psic, eD, E0, sv, taur, dt, defl, dvL, dvH, dflex, esh)
            # fluage mécanosorptif sous la contrainte du pas précédent (explicite)
            if p[P_opt_mecano] > 0.5 and sig > 0.0:
                for i in range(N):
                    for e in range(NE):
                        ems[i, e] += p[P_mu] * sig / Estar_v[e] * abs(dM[i])
            # --- 4. mécanique ---
            sig_old = sig
            if ty == POSE or ty == SORTIE:
                sig = 0.0
                ub, _ = _reponse(0.0, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm, esh, flex_new)
            elif ty == FORCE:
                sig = seg[js, 1] / A_mm2
                ub, _ = _reponse(sig, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm, esh, flex_new)
                u = ub + seg[js, 1] / k_N_mm if k_N_mm > 0 else ub
            else:
                if ty == CHARGE:
                    u += seg[js, 2] * dt
                elif ty == REMONTEE:
                    u -= seg[js, 1] * dt
                cm = A_mm2 / k_N_mm if k_N_mm > 0 else 0.0
                g0, _ = _reponse(0.0, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids, x_new, eps_new, cperm, esh, flex_new)
                if g0 >= u:      # la traverse ne touche plus le bois
                    sig = 0.0
                    ub = g0
                else:
                    lo = 0.0
                    hi = -1.0
                    s = sig_old + dsig_prec if sig_old + dsig_prec > 0 else (sig_old if sig_old > 0 else 0.1)
                    for it in range(100):
                        tot, dtot = _reponse(s, N, NE, h0mm, x, dmem, dsto, ems, dt, sc, psic, eD, E0, sv, taur, p, poids,
                                             x_new, eps_new, cperm, esh, flex_new)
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
                                     eps_new, cperm, esh, flex_new)
            dsig_prec = (sig - sig_old) if ty == ty_prec else 0.0
            ty_prec = ty
            if p[P_opt_visco_mem] > 0.5:
                for i in range(N):
                    df = flex_new[i] - flex[i]
                    flex[i] = flex_new[i]
                    uL = dt / tau_mobilite_s(T[i], T[i] - tg_lignine_C(M[i], p), p)
                    uH = dt / tau_mobilite_s(T[i], T[i] - tg_hemicelluloses_C(M[i], p), p)
                    if df >= 0.0:
                        defl[i] += df
                        dvL[i] = dvL[i] * math.exp(-min(uL, 700.0)) + df * retention(uL)
                        dvH[i] = dvH[i] * math.exp(-min(uH, 700.0)) + df * retention(uH)
                        dflex[i] = df
                    else:        # les parois se redressent : flexion et part non relaxée diminuent dans le même rapport
                        f = 1.0 + df / defl[i] if defl[i] > -df else 0.0
                        defl[i] *= f
                        dvL[i] *= f * math.exp(-min(uL, 700.0))
                        dvH[i] *= f * math.exp(-min(uH, 700.0))
                        dflex[i] = 0.0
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
            s_Mm[js, i] = M[i] * (part_bord(FoL[i]) * part_bord(FoW[i]) if p[P_opt_courts] > 0.5 else 1.0)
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
    s_fin[0, 4] = u_contact
    return (r_t[:k], r_u[:k], r_ub[:k], r_s[:k], r_seg[:k], r_T[:k], r_M[:k],
            s_T, s_M, s_eps, s_em, s_x, s_ems, s_fin, s_Mm)
