"""Étape E0 : exploration des données, sans modèle. Calcule tout ce que le rapport
et les figures utilisent, et le renvoie dans un dictionnaire."""
from __future__ import annotations

import collections

import numpy as np

from . import indicateurs as ind
from . import normalisation as no
from ..donnees.chargement import charger_essais


def _regression_intra_groupes(lignes, cle_y):
    """log10(y) = effet de groupe (H x T) + n log10(ρ/ρs) + b M0.
    Seules les variations À L'INTÉRIEUR des groupes déterminent n et b."""
    groupes = sorted({(l["H"], l["T_plateaux_C"]) for l in lignes})
    X = np.array([[1.0 if (l["H"], l["T_plateaux_C"]) == g else 0.0 for g in groupes]
                  + [np.log10(l["rho_rel"]), l["M0_pct"]] for l in lignes])
    Y = np.log10([l[cle_y] for l in lignes])
    b, *_ = np.linalg.lstsq(X, Y, rcond=None)
    r = Y - X @ b
    s2 = r @ r / (len(Y) - X.shape[1])
    cov = s2 * np.linalg.inv(X.T @ X)
    return {"n_rho": b[-2], "u_n_rho": np.sqrt(cov[-2, -2]), "b_M": b[-1], "u_b_M": np.sqrt(cov[-1, -1]),
            "residu_log10": np.sqrt(s2)}


def explorer(config: dict, journal=print) -> dict:
    proj = config["projet"]
    essais = charger_essais(config, journal)
    utiles = [e for e in essais if e.utilisable]
    lignes = []
    for e in utiles:
        l = {"essai": e, "conditions": e.etiquette(avec_code=False), "code": e.code, "phase": e.phase,
             "H": e.H, "M0_pct": e.M0_pct, "M0_source": e.M0_source, "rho0": e.rho0,
             "T_init_C": e.T_initiale_C, "T_plateaux_C": e.T_plateaux_C, "v_mm_min": e.v_mm_min,
             "t_maintien_min": e.t_maintien_min, "e0_mm": e.e0_mm}
        l.update(ind.tous(e, proj))
        l.update(no.variables_essai(e, l, config))
        lignes.append(l)
    journal(f"indicateurs calculés pour {len(lignes)} pièces")
    A = [l for l in lignes if l["v_mm_min"] == 20.0]
    R = {"essais": essais, "lignes": lignes, "lignes_v20": A}

    # --- groupes (H x T plateaux), vitesse 20 mm/min ---
    G = collections.defaultdict(list)
    for l in A:
        G[(l["H"], l["T_plateaux_C"])].append(l)
    R["groupes"] = {k: {c: float(np.nanmean([l[c] for l in v])) for c in
                        ("M0_pct", "rho0", "T_init_C", "sigma_pl_MPa", "E_app_MPa", "sigma_max_MPa", "eps_D",
                         "T_front_C", "T_coeur_fin_charge_C", "T_moy_fin_charge_C", "Tg_lig_kwei", "Tg_hemi_kwei",
                         "Tg_lig_GT_v4", "frac_ramollie_fin_charge_lig_kwei", "a_m2_s", "t_charge_s")}
                    | {"n": len(v), "sd_sigma_pl": float(np.std([l["sigma_pl_MPa"] for l in v])),
                       "sd_M0": float(np.std([l["M0_pct"] for l in v]))}
                    for k, v in sorted(G.items())}

    # --- normalisation ---
    R["candidats_plateau"] = no.tableau_candidats(A, "sigma_pl_MPa")
    R["candidats_module"] = no.tableau_candidats(A, "E_app_MPa")
    R["intra_plateau"] = _regression_intra_groupes(A, "sigma_pl_MPa")
    R["intra_module"] = _regression_intra_groupes(A, "E_app_MPa")
    # pente « inter-groupes » H0 -> H1 (même humidité, T initiale 20 -> 95 °C) et H1 -> H2 (même T, M ↑)
    g = R["groupes"]
    R["pentes_inter"] = {}
    for T in (130.0, 170.0):
        if all((h, T) in g for h in ("H0", "H1", "H2")):
            R["pentes_inter"][T] = {
                "dlog_sigma_dT_init": (np.log10(g[("H1", T)]["sigma_pl_MPa"]) - np.log10(g[("H0", T)]["sigma_pl_MPa"]))
                / (g[("H1", T)]["T_front_C"] - g[("H0", T)]["T_front_C"]),
                "dlog_sigma_dM": (np.log10(g[("H2", T)]["sigma_pl_MPa"]) - np.log10(g[("H1", T)]["sigma_pl_MPa"]))
                / (g[("H2", T)]["M0_pct"] - g[("H1", T)]["M0_pct"])}

    # effet de la température des plateaux à état du cœur égal, comparé à la prévision
    # 🟠 prévision : pente mesurée entre H0 et H1 (même humidité, T initiale différente), appliquée à
    # l'écart de température du front d'effondrement entre 130 et 170 °C.
    pente = float(np.mean([p["dlog_sigma_dT_init"] for p in R["pentes_inter"].values()])) if R["pentes_inter"] else float("nan")
    R["pente_dlog_sigma_dT"] = pente
    eff = {}
    for H in ("H0", "H1", "H2"):
        if (H, 130.0) in R["groupes"] and (H, 170.0) in R["groupes"]:
            g1, g2 = R["groupes"][(H, 130.0)], R["groupes"][(H, 170.0)]
            dT = g2["T_front_C"] - g1["T_front_C"]
            eff[H] = {"rapport_sigma_pl": g2["sigma_pl_MPa"] / g1["sigma_pl_MPa"], "dT_front": dT,
                      "rapport_predit": 10 ** (pente * dT)}
    R["effet_T_plateaux"] = eff
    # sensibilité à la mise en place (durée, échange avec l'air), pièces H0 (les plus sensibles)
    if config["modele"].get("thermique") == "volumes_finis":
        from ..thermique import simulation as si
        n = proj["numerique"]["n_couches"]
        lo, hi = proj["indicateurs"]["plateau_eps"]
        eps_pl = np.linspace(lo, hi, 9)
        rep = {T: next(l for l in A if l["H"] == "H0" and l["T_plateaux_C"] == T) for T in (130.0, 170.0)}
        sens = []
        for duree in (0.0, 30.0, 35.0, 40.0):
            for h in (5.0, 20.0, 50.0):
                Tf = {}
                for T, l in rep.items():
                    hist = si.simuler(l["essai"], config, t_fin_s=l["t_charge_s"],
                                      protocole_modifie={"mise_en_place_s": duree, "h_air_W_m2K": h})
                    Tf[T] = float(np.mean(si.T_front(l["essai"], hist, eps_pl, l["eps_D_GA"], n)))
                sens.append({"mise_en_place_s": duree, "h_air": h, "T_front_130": Tf[130.0], "T_front_170": Tf[170.0],
                             "rapport_predit": 10 ** (pente * (Tf[170.0] - Tf[130.0]))})
        R["sensibilite_mise_en_place"] = {"pieces": {T: l["conditions"] + f" ({l['code']})" for T, l in rep.items()},
                                          "lignes": sens}

    # --- formes (test d'Uhmeier) ---
    cs = []
    for l in A:
        eps, sig = ind.courbe_charge(l["essai"], proj["mesure"])
        cs.append((eps, sig, l["sigma_pl_MPa"]))
    R["formes"] = no.dispersion_formes(cs)

    # --- relaxation ---
    rel = [l for l in A if l["t_maintien_min"] > 0 and l.get("n_puiss") == l.get("n_puiss") and "n_puiss" in l]
    R["relaxation"] = {c: (float(np.nanmean([l[c] for l in rel])), float(np.nanstd([l[c] for l in rel])))
                       for c in ("r1", "r10", "r100", "t_demi_s", "chute", "s_log", "n_puiss", "tau_puiss_s")}
    R["relaxation"]["n"] = len(rel)
    # courbe maîtresse : médiane des F/F0 sur une grille log, puis ajustement de la loi puissance
    grille = np.logspace(-1, np.log10(290.0), 60)
    courbes = []
    for l in rel:
        c = l["essai"].courbe
        t = c.t[c.i_fin_charge:c.i_ouverture + 1] - c.t[c.i_fin_charge]
        if t[-1] >= grille[-1]:
            courbes.append(np.interp(grille, t, c.F[c.i_fin_charge:c.i_ouverture + 1] / c.F[c.i_fin_charge]))
    med = np.median(np.array(courbes), axis=0)
    from scipy.optimize import curve_fit
    (n_m, tau_m), _ = curve_fit(lambda t, n, tau: (1 + t / tau) ** (-n), grille, med, p0=(0.4, 3.0),
                                bounds=([1e-3, 1e-3], [5, 1e3]))
    R["relaxation_maitresse"] = {"t": grille, "F_F0_median": med, "n": float(n_m), "tau_s": float(tau_m),
                                 "rms": float(np.sqrt(np.mean(((1 + grille / tau_m) ** (-n_m) - med) ** 2))),
                                 "n_courbes": len(courbes)}
    # exponentielle étirée (Kohlrausch-Williams-Watts) : F/F0 = exp(-(t/τ)^β), spectre large typique des polymères
    (tau_k, beta), _ = curve_fit(lambda t, tau, b: np.exp(-(t / tau) ** b), grille, med, p0=(30.0, 0.5),
                                 bounds=([1e-2, 0.05], [1e4, 1.0]))
    R["relaxation_maitresse"].update(
        tau_kww_s=float(tau_k), beta_kww=float(beta),
        rms_kww=float(np.sqrt(np.mean((np.exp(-(grille / tau_k) ** beta) - med) ** 2))))
    Gr = collections.defaultdict(list)
    for l in rel:
        Gr[(l["H"], l["T_plateaux_C"])].append(l["t_demi_s"])
    R["relaxation_groupes"] = {k: (float(np.mean(v)), float(np.std(v)), len(v)) for k, v in sorted(Gr.items())}

    # --- vitesse (phase B : échantillons testés à plusieurs vitesses, 170 °C, sans maintien) ---
    V = collections.defaultdict(dict)
    for l in lignes:
        if l["T_plateaux_C"] == 170.0 and l["t_maintien_min"] == 0:
            V[l["essai"].echantillon][l["v_mm_min"]] = l
    R["vitesse"] = {}
    for ech, d in V.items():
        if len(d) >= 3:
            v = np.array(sorted(d))
            s = np.array([d[x]["sigma_pl_MPa"] for x in v])
            m, _ = np.polyfit(np.log(v), np.log(s), 1)
            R["vitesse"][ech] = {"v": v.tolist(), "sigma_pl": s.tolist(), "m": float(m),
                                 "H": d[v[0]]["H"], "M": [d[x]["M0_pct"] for x in v],
                                 "labels": [d[x]["conditions"] for x in v]}

    # --- machine ---
    ks = [l["k_sys_kN_mm"] for l in lignes if l.get("k_sys_kN_mm") == l.get("k_sys_kN_mm") and l.get("k_sys_kN_mm")]
    R["machine"] = {"k_sys_max": float(max(ks)), "k_sys_median": float(np.median(ks)), "n": len(ks)}
    sens = {}
    for f in proj["machine"]["facteurs_sensibilite"] + [None]:
        k = proj["machine"]["raideur_kN_mm"] * f if f else None
        EE = [e for e in charger_essais(config, journal=lambda *a: None, raideur_kN_mm=k)
              if e.utilisable and e.v_mm_min == 20.0]
        I = [ind.tous(e, proj) for e in EE]
        sens["sans correction" if k is None else f"{k:g} kN/mm"] = {
            "E_app_median": float(np.median([i["E_app_MPa"] for i in I])),
            "sigma_pl_median": float(np.median([i["sigma_pl_MPa"] for i in I])),
            "eps_D_median": float(np.nanmedian([i["eps_D"] for i in I]))}
    R["sensibilite_machine"] = sens
    return R
