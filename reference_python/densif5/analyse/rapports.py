"""Sorties texte : CSV (séparateur « ; », point décimal) et rapport Markdown chiffré."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

COLONNES_CSV = [
    "conditions", "code", "phase", "H", "M0_pct", "M0_source", "rho0", "T_init_C", "T_plateaux_C", "v_mm_min",
    "t_maintien_min", "e0_mm", "E_app_MPa", "sigma_y_MPa", "eps_y", "sigma_pl_MPa", "pente_pl_MPa",
    "eps_D", "sigma_max_MPa", "eps_max", "W_tot_MJ_m3", "F_max_kN", "r1", "r10", "r100", "t_demi_s", "chute",
    "s_log", "n_puiss", "tau_puiss_s", "k_sys_kN_mm", "e_min_presse_mm", "retour_mm", "rho_rel", "eps_D_GA",
    "a_m2_s", "T_front_C", "T_coeur_fin_charge_C", "T_moy_fin_charge_C", "Tg_lig_kwei", "Tg_hemi_kwei",
    "Tg_lig_kwei_partage", "Tg_hemi_kwei_partage", "Tg_lig_GT_v4", "frac_ramollie_fin_charge_lig_kwei",
]


def _fmt(v):
    if isinstance(v, float):
        if v != v:
            return ""
        return f"{v:.6g}"
    return "" if v is None else str(v)


def ecrire_csv(lignes: list[dict], chemin: Path) -> None:
    """Colonnes standard, puis toute colonne supplémentaire commençant par « prevu_ »."""
    extra = sorted({k for l in lignes for k in l if k.startswith("prevu_")})
    cols = COLONNES_CSV + extra
    with chemin.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        for l in lignes:
            w.writerow([_fmt(l.get(c)) for c in cols])


def _t(rows, entetes):
    s = "| " + " | ".join(entetes) + " |\n|" + "---|" * len(entetes) + "\n"
    return s + "".join("| " + " | ".join(str(x) for x in r) + " |\n" for r in rows)


def rapport_exploration(R: dict, config: dict, figures: list[Path], chemin: Path) -> None:
    g = R["groupes"]
    k_hyp = config["projet"]["machine"]["raideur_kN_mm"]
    s = ["# Rapport d'exploration des données (généré automatiquement)\n",
         "Chiffres calculés par `python main.py explorer`. Interprétation : `documentation/MODELE_PHYSIQUE.md` "
         "et `documentation/JOURNAL_V5.md`. Pièces désignées par leurs conditions, code entre parenthèses.\n",
         f"Raideur machine supposée : **{k_hyp:g} kN/mm (⚪ HYP, à remplacer par la donnée du labo)**. "
         "Contrainte nominale F/(L0 W0), déformation nominale.\n",
         f"Thermique : **{config['modele'].get('thermique', 'analytique_plaque')}** ; mise en place sur le plateau "
         f"inférieur {config['projet']['protocole'].get('mise_en_place_s', 0):g} s, face haute à l'air "
         f"(h = {config['projet']['protocole'].get('h_air_W_m2K', 0):g} W/m²K, ⚪ HYP), "
         f"{config['projet'].get('numerique', {}).get('n_couches', '-')} couches.\n"]
    exclus = [e for e in R["essais"] if e.exclu]
    s.append(f"Pièces analysées : {len(R['lignes'])} ; à 20 mm/min : {len(R['lignes_v20'])} ; exclues : "
             + (", ".join(f"{e.etiquette()} — {'; '.join(e.exclu)}" for e in exclus) or "aucune") + "\n")

    s.append("\n## 1. Groupes (humidité x température des plateaux), 20 mm/min\n")
    rows = []
    for (H, T), d in g.items():
        rows.append([H, f"{T:.0f}", d["n"], f"{d['M0_pct']:.1f} ± {d['sd_M0']:.1f}", f"{d['rho0']:.0f}",
                     f"{d['T_init_C']:.0f}", f"{d['T_coeur_fin_charge_C']:.0f}", f"{d['T_front_C']:.0f}",
                     f"{d['Tg_lig_kwei']:.0f} / {d['Tg_hemi_kwei']:.0f}",
                     f"{d['sigma_pl_MPa']:.2f} ± {d['sd_sigma_pl']:.2f}", f"{d['E_app_MPa']:.0f}",
                     f"{d['eps_D']:.2f}", f"{d['sigma_max_MPa']:.1f}"])
    s.append(_t(rows, ["H", "T plateaux (°C)", "n", "M0 (%)", "ρ0 (kg/m³)", "T initiale (°C)",
                       "T cœur fin de charge (°C)", "T front (°C)", "Tg lignine / hémi. (°C)",
                       "σ_plateau (MPa)", "E_app (MPa)", "ε_D", "σ fin de charge (MPa)"]))

    s.append("\n## 2. Normalisation par Tg (contrainte de plateau)\n")
    s.append("Écart-type des résidus de log10(σ_pl) autour d'une courbe maîtresse (polynôme de degré 2). "
             "0.05 ≈ ±12 %. Les 10 meilleurs candidats et les références :\n")
    best = [r for r in R["candidats_plateau"] if r["temperature"] != "-"][:10]
    refs = [r for r in R["candidats_plateau"] if r["temperature"] == "-"]
    s.append(_t([[r["temperature"], r["Tg"], r["n_densite"], f"{r['ecart_log10']:.3f}"] for r in best + refs],
                ["température", "Tg", "exposant densité n", "écart log10"]))
    ip = R["intra_plateau"]
    s.append(f"\nÀ l'intérieur des groupes (régression avec effet de groupe) : exposant de densité "
             f"n = {ip['n_rho']:.2f} ± {ip['u_n_rho']:.2f} ; effet de l'humidité "
             f"{ip['b_M']:+.4f} ± {ip['u_b_M']:.4f} log10/point ; résidu {ip['residu_log10']:.3f}.\n")
    for T, p in R["pentes_inter"].items():
        s.append(f"- Entre groupes à {T:.0f} °C : H1 → H2 (même T initiale) {p['dlog_sigma_dM']:+.4f} log10/point "
                 f"d'humidité ; H0 → H1 (même humidité, T initiale 20 → 95 °C) {p['dlog_sigma_dT_init']:+.4f} log10/°C.\n")
    s.append(f"\n**Effet de la température des plateaux** (prévision 🟠 : pente H0 → H1 de "
             f"{R['pente_dlog_sigma_dT']:+.4f} log10/°C appliquée à l'écart de température du front) :\n\n")
    s.append(_t([[H, f"{d['dT_front']:.1f}", f"{d['rapport_predit']:.2f}", f"{d['rapport_sigma_pl']:.2f}"]
                 for H, d in R["effet_T_plateaux"].items()],
                ["H", "front 170 - 130 °C (°C)", "σ_pl(170)/σ_pl(130) prévu", "mesuré"]))
    if "sensibilite_mise_en_place" in R:
        sm = R["sensibilite_mise_en_place"]
        s.append("\nSensibilité (pièces H0 : " + " ; ".join(sm["pieces"].values()) + ") :\n\n")
        s.append(_t([[f"{x['mise_en_place_s']:g}", f"{x['h_air']:g}", f"{x['T_front_130']:.0f}", f"{x['T_front_170']:.0f}",
                      f"{x['rapport_predit']:.2f}"] for x in sm["lignes"]],
                    ["mise en place (s)", "h air (W/m²K)", "T front 130 (°C)", "T front 170 (°C)", "rapport prévu"]))

    f = R["formes"]
    s.append("\n## 3. Forme commune des courbes (test d'Uhmeier)\n")
    s.append(_t([[f"{e:.2f}", f"{100 * a:.0f}", f"{100 * b:.0f}"] for e, a, b in zip(f["eps"], f["cv_brut"], f["cv_norm"])],
                ["ε", "CV σ brute (%)", "CV σ/σ_pl (%)"]))

    r = R["relaxation"]
    s.append(f"\n## 4. Relaxation au maintien ({r['n']} pièces)\n")
    s.append(f"F/F0 : {r['r1'][0]:.2f} ± {r['r1'][1]:.2f} à 1 s, {r['r10'][0]:.2f} ± {r['r10'][1]:.2f} à 10 s, "
             f"{r['r100'][0]:.2f} ± {r['r100'][1]:.2f} à 100 s ; demi-chute {r['t_demi_s'][0]:.1f} ± {r['t_demi_s'][1]:.1f} s ; "
             f"loi puissance par pièce n = {r['n_puiss'][0]:.2f} ± {r['n_puiss'][1]:.2f}. Courbe maîtresse (médiane de "
             f"{R['relaxation_maitresse']['n_courbes']} courbes) : F/F0 = (1 + t/{R['relaxation_maitresse']['tau_s']:.2f} s)^"
             f"(-{R['relaxation_maitresse']['n']:.3f}), écart RMS {R['relaxation_maitresse']['rms']:.3f} ; "
             f"exponentielle étirée F/F0 = exp(-(t/{R['relaxation_maitresse']['tau_kww_s']:.1f} s)^"
             f"{R['relaxation_maitresse']['beta_kww']:.3f}), écart RMS {R['relaxation_maitresse']['rms_kww']:.3f}.\n\n")
    s.append(_t([[H, f"{T:.0f}", n, f"{m:.1f} ± {sd:.1f}"] for (H, T), (m, sd, n) in R["relaxation_groupes"].items()],
                ["H", "T plateaux (°C)", "n", "demi-chute (s)"]))

    s.append("\n## 5. Vitesse (170 °C, sans maintien)\n")
    for ech, d in R["vitesse"].items():
        s.append(f"- {d['H']} (échantillon {ech}) : σ_pl = "
                 + ", ".join(f"{x:.2f} MPa à {v:g} mm/min (M0 {M:.1f} %)" for v, x, M in zip(d["v"], d["sigma_pl"], d["M"]))
                 + f" → sensibilité m = dln σ / dln v = {d['m']:.2f}\n")
    n = r["n_puiss"][0]
    s.append(f"- Pour comparaison, une loi viscoplastique σ ∝ ε̇^m seule donnerait une relaxation en loi puissance "
             f"d'exposant n = m/(1-m) ; le n mesuré ({n:.2f}) correspondrait à m = {n / (1 + n):.2f}.\n")

    s.append("\n## 6. Raideur de la presse\n")
    s.append(f"Raideur du système (machine + bois) au début de l'ouverture : max {R['machine']['k_sys_max']:.0f} kN/mm, "
             f"médiane {R['machine']['k_sys_median']:.0f} kN/mm ({R['machine']['n']} pièces) → **k_machine ≥ "
             f"{R['machine']['k_sys_max']:.0f} kN/mm**.\n\n")
    S = R["sensibilite_machine"]
    s.append(_t([[k, f"{v['E_app_median']:.0f}", f"{v['sigma_pl_median']:.2f}", f"{v['eps_D_median']:.3f}"] for k, v in S.items()],
                ["raideur", "E_app médian (MPa)", "σ_pl médian (MPa)", "ε_D médian"]))

    s.append("\n## Figures\n")
    s.extend(f"- `{p.name}`\n" for p in figures)
    chemin.write_text("".join(s), encoding="utf-8")


def rapport_niveau0(N: dict, config: dict, figure: Path, chemin: Path) -> None:
    s = ["# Niveau 0 — prédiction sans aucun paramètre ajusté (E2)\n\n",
         "Loi d'une couche (paroi depuis ses constituants, nid d'abeille de Gibson-Ashby, densification) + "
         "thermique d'E1. Moyennes par groupe, pièces à 20 mm/min. Variantes : matrice de la paroi "
         "(Reuss = en série, Voigt = en parallèle) et mécanisme d'effondrement (flambement, plastique).\n\n"]
    s.append(_t([[k, f"{v['rms_log_E']:.2f}", f"{v['rms_log_sigma']:.2f}"] for k, v in N["variantes"].items()],
                ["variante", "écart RMS log10 E_app", "écart RMS log10 σ_pl"]))
    s.append("\n(1.0 en log10 = facteur 10 ; 0.30 = facteur 2.)\n")
    for nom, v in N["variantes"].items():
        s.append(f"\n## {nom}\n\n")
        s.append(_t([[H, f"{T:.0f}", g["n"], f"{g['E_app_MPa']:.0f}", f"{g['E_app_prevu']:.1f}",
                      f"{g['sigma_pl_MPa']:.2f}", f"{g['sigma_pl_prevu']:.2f}", f"{g['eps_D']:.2f}",
                      f"{g['eps_D_prevu']:.2f}", f"{g['rapport_mesure']:.3f}", f"{g['rapport_prevu']:.3f}"]
                     for (H, T), g in v["groupes"].items()],
                    ["H", "T (°C)", "n", "E_app mes.", "E_app prévu", "σ_pl mes.", "σ_pl prévu", "ε_D mes.",
                     "ε_D prévu", "σ/E mes.", "σ/E prévu"]))
    s.append("\n## Module de paroi impliqué par les mesures\n\n"
             "Es = E_app / (C_E ρr³) : ce que la paroi devrait valoir pour que le nid d'abeille redonne le module "
             "mesuré (🟣, aucun ajustement).\n\n")
    s.append(_t([[H, f"{T:.0f}", f"{v / 1000:.1f}"] for (H, T), v in N["Es_implique"].items()],
                ["H", "T (°C)", "Es impliqué (GPa)"]))
    s.append(f"\nFigure : `{figure.name}`\n")
    chemin.write_text("".join(s), encoding="utf-8")


def rapport_calibration(cal: dict, diag: dict, ev_cal: dict, ev_val: dict, config: dict, figure: Path, chemin: Path,
                        ecrit: bool) -> None:
    import collections
    s = ["# Calibration E2b — courbes de presse uniquement\n\n",
         f"Calibration sur {cal['n_pieces']} pièces (sélection « {config['projet']['calibration']['selection']} »), "
         f"indicateurs E_app et σ_plateau, écarts en log10. Validation sur {len(ev_val['lignes'])} pièces jamais vues "
         "(autres échantillons).\n\n",
         "## Paramètres calibrés 🟢\n\n"]
    from ..configuration import entree
    from ..calibration.identification import PARAMS
    rows = []
    for nom, chemin_, _ in PARAMS:
        e = entree(config["materiau"], chemin_)
        rows.append([nom, f"{cal['params'][nom]:.4g}", f"±{100 * cal['incertitude_rel'][nom]:.0f} %",
                     f"{e['plage_litterature'][0]:g} – {e['plage_litterature'][1]:g}", e.get("essai", "")])
    s.append(_t(rows, ["paramètre", "valeur", "incertitude (1 écart-type)", "plage littérature", "essai qui le mesurerait"]))
    corr = cal["correlations"][0][1] if len(cal["correlations"]) > 1 else float("nan")
    s.append(f"\nCorrélation Es_v / κ : {corr:+.2f} (identifiables séparément si |ρ| < 0.9). "
             f"Paramètre en butée : {', '.join(cal['sur_borne']) or 'aucun'}. Écart RMS de calibration : "
             f"{cal['rms_log10']:.3f} log10.\n")
    s.append(f"\n{'**Valeurs écrites dans config/materiau_peuplier.json** (ancienne version : .avant_calibration).' if ecrit else 'Valeurs NON écrites dans la configuration (relancer avec --ecrire).'}\n")
    s.append("\n## Vérification de la pente de ramollissement (littérature contre presses)\n\n"
             f"Pente vitreuse s : littérature (Cousins 1976, lignine isolée) {diag['s_litterature']:.4f} /°C ; "
             f"recalée librement sur les presses {diag['s_presses']:.4f} ± {diag['u_s_presses']:.4f} /°C "
             f"(écart {diag['ecart_en_sigmas']:.1f} écart-type). La valeur de littérature est gardée.\n")
    s.append("\n## Écarts prévu / mesuré\n\n")
    s.append(_t([[n, f"{ev['rms_log_E']:.3f} (±{100 * (10 ** ev['rms_log_E'] - 1):.0f} %)", f"{ev['biais_log_E']:+.3f}",
                  f"{ev['rms_log_s']:.3f} (±{100 * (10 ** ev['rms_log_s'] - 1):.0f} %)", f"{ev['biais_log_s']:+.3f}"]
                 for n, ev in (("calibration", ev_cal), ("validation", ev_val))],
                ["jeu", "RMS log10 E_app", "biais E_app", "RMS log10 σ_pl", "biais σ_pl"]))
    for nom, ev in (("calibration", ev_cal), ("validation", ev_val)):
        G = collections.defaultdict(list)
        for l in ev["lignes"]:
            G[l["groupe"]].append(l)
        s.append(f"\n### Par groupe ({nom})\n\n")
        s.append(_t([[H, f"{T:.0f}", len(v), f"{np.mean([x['E_mes'] for x in v]):.0f}", f"{np.mean([x['E_prevu'] for x in v]):.0f}",
                      f"{np.mean([x['s_mes'] for x in v]):.2f}", f"{np.mean([x['s_prevu'] for x in v]):.2f}"]
                     for (H, T), v in sorted(G.items())],
                    ["H", "T (°C)", "n", "E_app mes.", "E_app prévu", "σ_pl mes.", "σ_pl prévu"]))
    s.append("\n## Pièce par pièce (validation)\n\n")
    s.append(_t([[l["conditions"] + f" ({l['code']})", f"{l['E_mes']:.0f}", f"{l['E_prevu']:.0f}", f"{l['s_mes']:.2f}",
                  f"{l['s_prevu']:.2f}"] for l in ev_val["lignes"]],
                ["pièce", "E_app mes.", "E_app prévu", "σ_pl mes.", "σ_pl prévu"]))
    s.append(f"\nFigure : `{figure.name}`\n")
    chemin.write_text("".join(s), encoding="utf-8")


def _par_groupe(ev: dict) -> dict:
    import collections
    G = collections.defaultdict(list)
    for o in ev["lignes"]:
        G[o["groupe"]].append(o)
    return {g: {"n": len(v), "rms": float(np.sqrt(np.mean([o["rms_log"] ** 2 for o in v]))),
                "biais": float(np.mean([o["biais_log"] for o in v]))} for g, v in sorted(G.items())}


def rapport_calibration_courbes(cal: dict, ev_c: dict, ev_v: dict, config: dict, figures: list, chemin: Path,
                                ecrit: bool) -> None:
    from ..calibration.courbes import CHEMINS
    from ..configuration import entree
    s = ["# Calibration — courbes de chargement complètes (courbes de presse uniquement)\n\n",
         f"Modèle : couches en série couplées à la thermique (mode « {cal['mode']} »). Calibration sur "
         f"{cal['n_pieces']} pièces, " + (f"validation sur {len(ev_v['lignes'])} pièces jamais vues (autres échantillons). "
         if ev_v is not ev_c else "toutes calibrées : les tableaux « validation » ci-dessous sont l'AJUSTEMENT ; "
         "l'erreur de prédiction est donnée par la validation croisée (python main.py valider). ") +
         f"Écart : log10(σ prévu / σ mesuré) pour ε du bois dans {config['projet']['calibration_courbes']['eps']}.\n\n"]
    rows = []
    for k, v in cal["params"].items():
        e = entree(config["materiau"], CHEMINS[k])
        rows.append([k, f"{v:.4g}", f"±{100 * cal['incertitude_rel'][k]:.0f} %",
                     f"{e['plage_litterature'][0]:g} – {e['plage_litterature'][1]:g}", e.get("essai", "")])
    s.append(_t(rows, ["paramètre 🟢", "valeur", "incertitude", "plage littérature", "essai qui le mesurerait"]))
    if cal.get("correlations") and len(cal["correlations"]) > 1:
        s.append(f"\nCorrélation {list(cal['params'])[0]} / {list(cal['params'])[1]} : {cal['correlations'][0][1]:+.2f}. "
                 f"En butée : {', '.join(cal['sur_borne']) or 'aucun'}.\n")
    s.append(f"\n{'**Valeurs écrites dans config/materiau_peuplier.json** (ancienne version : .avant_calibration).' if ecrit else 'Valeurs NON écrites (relancer avec --ecrire).'}\n\n")
    s.append(_t([[n, f"{ev['rms_log_moyen']:.3f} (±{100 * (10 ** ev['rms_log_moyen'] - 1):.0f} %)",
                  f"{ev['biais_log_moyen']:+.3f}"] for n, ev in (("calibration", ev_c), ("validation", ev_v))],
                ["jeu", "RMS log10 sur la courbe", "biais"]))
    if ev_v.get("forme"):
        lib = {"E_app": ("module apparent (élastique)", "log10"), "sigma_y": ("limite élastique σ_y", "log10"),
               "sigma_pl": ("contrainte de plateau σ_pl", "log10"),
               "pente_rel": ("pente relative du plateau", "absolu"), "eps_D": ("début de densification ε_D", "absolu"),
               "remontee": ("raideur de la densification", "log10"),
               "E_el": ("pente élastique (fenêtre fine)", "log10"), "sigma_coude": ("contrainte au coude", "log10"),
               "eps_coude": ("déformation au coude", "absolu"), "larg_coude": ("largeur du coude", "absolu")}
        s.append("\n## Forme de la courbe (validation)\n\nMêmes indicateurs calculés sur la courbe prévue et la "
                 "courbe mesurée. Biais > 0 : le modèle surestime.\n\n")
        s.append(_t([[lib[k][0], lib[k][1], f"{d['rms']:.3f}", f"{d['biais']:+.3f}", d["n"]]
                     for k, d in ev_v["forme"].items()], ["critère", "écart", "RMS", "biais", "n"]))
    s.append("\n## Par groupe (validation)\n\n")
    s.append(_t([[g[0], f"{g[1]:.0f}", d["n"], f"{d['rms']:.3f}", f"{100 * (10 ** d['biais'] - 1):+.0f} %"]
                 for g, d in _par_groupe(ev_v).items()], ["H", "T (°C)", "n", "RMS log10", "biais"]))
    s.append("\n## Pièce par pièce (validation)\n\n")
    s.append(_t([[o["conditions"] + f" ({o['code']})", f"{o['rms_log']:.3f}", f"{100 * (10 ** o['biais_log'] - 1):+.0f} %"]
                 for o in ev_v["lignes"]], ["pièce", "RMS log10", "biais"]))
    s.append("\nFigures : " + ", ".join(f"`{f.name}`" for f in figures) + "\n")
    chemin.write_text("".join(s), encoding="utf-8")


def rapport_minimal(comp: dict, figure: Path, chemin: Path) -> None:
    s = ["# Test du modèle minimal (E3)\n\n",
         "Même thermique, mêmes données, même nombre de paramètres calibrés (Es_v, κ). « couches » : chaque couche "
         "s'effondre à sa propre température. « moyenne » : toutes les couches prennent la température moyenne de "
         "la pièce.\n\n"]
    s.append(_t([[n, f"{v['params']['Es_v_MPa'] / 1000:.1f}", f"{v['params']['kappa']:.4f}", f"{v['cal']:.3f}", f"{v['val']:.3f}"]
                 for n, v in comp.items()], ["modèle", "Es_v (GPa)", "κ", "RMS calibration", "RMS validation"]))
    gs = sorted({g for v in comp.values() for g in v["biais_groupes"]})
    s.append("\nBiais moyen par groupe (validation) :\n\n")
    s.append(_t([[f"{g[0]} {g[1]:.0f} °C"] + [f"{100 * (10 ** comp[n]['biais_groupes'][g] - 1):+.0f} %" for n in comp] for g in gs],
                ["groupe"] + list(comp)))
    s.append(f"\nFigure : `{figure.name}`\n")
    chemin.write_text("".join(s), encoding="utf-8")


def rapport_maintien(cal: dict, ev_mc: dict, ev_mv: dict, V: list, ev_v: dict, figures: list, chemin: Path,
                     ecrit: bool) -> None:
    s = ["# Viscosité (E4) — calibrée sur les maintiens, validée sur les maintiens, la vitesse et les chargements\n\n",
         "Loi : σ = σ_b(p) (1 + C ln(ṗ/ε̇_ref)) dans chaque couche (écoulement d'Eyring, terme de vitesse de "
         "Johnson–Cook), ε̇_ref = 1/60 s⁻¹. Un seul paramètre, C, calibré sur la relaxation r(t) = σ(t)/σ(fin de "
         f"charge) des maintiens de {cal['n_pieces']} pièces de calibration (1 à 250 s).\n\n",
         _t([["C 🟢", f"{cal['C']:.4g}", f"±{100 * cal['incertitude_rel']:.0f} %", f"{cal['rms_r']:.3f}",
              "oui" if cal["sur_borne"] else "non"]], ["paramètre", "valeur", "incertitude", "RMS sur r(t)", "en butée"]),
         f"\n{'**Valeur écrite dans config/materiau_peuplier.json.**' if ecrit else 'Valeur NON écrite (relancer avec --ecrire).'}\n\n",
         "## Maintiens\n\n",
         _t([[n, len(ev["lignes"]), f"{ev['rms_moyen']:.3f}", f"{ev['biais_moyen']:+.3f}"]
             for n, ev in (("calibration", ev_mc), ("validation (jamais vus)", ev_mv))],
            ["jeu", "pièces", "RMS sur r(t)", "biais sur r(t)"])]
    G = {}
    for o in ev_mv["lignes"]:
        G.setdefault(o["groupe"], []).append(o)
    s.append("\nPar groupe (validation) :\n\n")
    s.append(_t([[g[0], f"{g[1]:.0f}", len(L), f"{np.sqrt(np.mean([o['rms'] ** 2 for o in L])):.3f}",
                  f"{np.mean([o['biais'] for o in L]):+.3f}"] for g, L in sorted(G.items())],
                ["H", "T (°C)", "n", "RMS r(t)", "biais r(t)"]))
    s.append("\n## Effet de vitesse (phase B, jamais utilisé en calibration)\n\nlog10(σ rapide / σ lent) à ε = 0.10 / 0.20 / 0.30.\n\n")
    s.append(_t([[o["H"], f"{o['T']:.0f}", o["echantillon"], f"{o['v'][0]:g} → {o['v'][1]:g}",
                  " / ".join(f"{x:.2f}" for x in o["mesure"]), " / ".join(f"{x:.2f}" for x in o["prevu"])] for o in V],
                ["H", "T (°C)", "échantillon", "vitesses (mm/min)", "mesuré", "prévu"]))
    s.append(f"\n## Chargements de validation avec viscosité\n\nRMS log10 {ev_v['rms_log_moyen']:.3f}, biais "
             f"{ev_v['biais_log_moyen']:+.3f} ({len(ev_v['lignes'])} pièces).\n")
    if ev_v.get("forme"):
        s.append("\n" + _t([[k, f"{d['rms']:.3f}", f"{d['biais']:+.3f}"] for k, d in ev_v["forme"].items()],
                           ["critère de forme", "RMS", "biais"]))
    s.append("\nFigures : " + ", ".join(f"`{f.name}`" for f in figures) + "\n")
    chemin.write_text("".join(s), encoding="utf-8")


def rapport_validation_croisee(res: list, chemin: Path, cfg_indicateurs: dict | None = None) -> None:
    s = ["# Validation croisée par réplicat\n\n",
         "Chaque pli : calibration sur les pièces indiquées, prévision de pièces d'AUTRES échantillons (planches), "
         "depuis leurs seules conditions initiales. C'est l'erreur de prédiction attendue sur une nouvelle planche.\n\n"]
    rows, toutes = [], []
    for nom, cal, ev in res:
        toutes += [o["rms_log"] for o in ev["lignes"]] if nom.startswith("réplicat") else []
        m = ev.get("maintiens") or {}
        rows.append([nom, cal["n_pieces"], len(ev["lignes"]), f"{ev['rms_log_moyen']:.3f}", f"{ev['biais_log_moyen']:+.3f}",
                     f"{m['rms_moyen']:.3f}" if m.get("lignes") else "—",
                     ", ".join(f"{k} {v:.3g}" for k, v in cal["params"].items())])
    s.append(_t(rows, ["pli", "calibration", "test", "RMS log10", "biais", "maintiens RMS r(t)", "paramètres"]))
    if toutes:
        s.append(f"\n**Phase A, toutes les pièces prévues sans les avoir vues : RMS log10 {np.mean(toutes):.3f}** "
                 f"(plancher : une pièce prévue par la moyenne des pièces des AUTRES planches de son groupe, sans modèle ≈ 0.060 avec la compensation du pied, 0.067 sans).\n")
        from . import forme as _forme
        lig = [o for nom, cal, ev in res if nom.startswith("réplicat") for o in ev["lignes"]]
        syn = _forme.synthese(lig)
        s.append("\n### Forme des courbes prévues (mêmes pièces, sans les avoir vues)\n\n"
                 "Règle d'acceptation d'une brique (E4f–E4g) : l'erreur sur la courbe ne se dégrade pas (≤ +0.002), les "
                 "maintiens non plus, ET les critères de forme s'améliorent (partie élastique et coude, limite élastique, "
                 "pente du plateau, début et raideur de la densification).\n\n")
        noms = {"E_app": "module apparent (log10)", "sigma_y": "limite élastique σ_y (log10)",
                "sigma_pl": "contrainte de plateau (log10)", "pente_rel": "pente relative du plateau",
                "eps_D": "début de densification ε_D", "remontee": "raideur de la densification (log10)",
                "E_el": "pente élastique, fenêtre fine (log10)", "sigma_coude": "contrainte au coude (log10)",
                "eps_coude": "déformation au coude", "larg_coude": "largeur du coude"}
        pl = _forme.plancher(lig, cfg_indicateurs) if cfg_indicateurs else {}
        s.append(_t([[noms[k], f"{d['rms']:.3f}", f"{pl[k]:.3f}" if k in pl else "—",
                      f"×{d['rms'] / pl[k]:.1f}" if pl.get(k) else "—", f"{d['biais']:+.3f}", d["n"]] for k, d in syn.items()],
                    ["critère", "RMS", "plancher (dispersion entre planches)", "rapport", "biais (prévu − mesuré)", "n"]))
    ouv = [o for nom, cal, ev in res if nom.startswith("réplicat") for o in (ev.get("ouverture") or {}).get("lignes", [])]
    if ouv:
        from collections import defaultdict
        d = np.array([o["ecart_mm"] for o in ouv])
        d0 = np.array([o.get("e_sans_recouvrance_mm", o["e_apres_prevu_mm"] - o["lambda"] * o["u_bois_mm"] * o["r_ouv"]) - o["e_apres_mesure_mm"] for o in ouv])
        pl = res[0][2]["ouverture"].get("plancher_mm", float("nan"))
        s.append("\n### Ouverture (E5–E9) : épaisseur après sortie et courbes d'ouverture, prévues sans avoir vu la planche\n\n"
                 "e_après = e0 − u_bois (1 − λ σ_ouv/σ_max) ; u_bois et σ_ouv/σ_max prévus par le modèle (charge + maintien), "
                 "λ calibré sur les pièces de calibration du pli.\n\n"
                 f"**RMS {np.sqrt(np.mean(d ** 2)):.2f} mm, biais {np.mean(d):+.2f} mm** ({len(d)} pièces) ; sans recouvrance "
                 f"(E4) : RMS {np.sqrt(np.mean(d0 ** 2)):.2f} mm ; plancher (dispersion entre planches) {pl:.2f} mm.\n\n")
        pls = res[0][2]["ouverture"].get("planchers", {})
        rms_ = lambda a, b: np.sqrt(np.mean([(o[a] - o[b]) ** 2 for o in ouv if a in o])) if any(a in o for o in ouv) else float("nan")
        rl = [o["remontee_rms_log"] for o in ouv if "remontee_rms_log" in o]
        rs = [o["suivi_rms_mm"] for o in ouv if "suivi_rms_mm" in o]
        s.append("**Courbes d'ouverture (E9)**, prévues sans avoir vu la planche (modèle / plancher entre planches) :\n\n"
                 + _t([["recouvrance pendant la remontée (mm)", f"{rms_('instantane_prevu_mm', 'instantane_mesure_mm'):.2f}", f"{pls.get('instantane_mm', float('nan')):.2f}"],
                       ["recouvrance pendant le suivi à 200 N (mm)", f"{rms_('differe_prevu_mm', 'differe_mesure_mm'):.2f}", f"{pls.get('differe_mm', float('nan')):.2f}"],
                       ["courbe d'épaisseur pendant le suivi (mm)", f"{np.sqrt(np.mean(np.square(rs))) if rs else float('nan'):.2f}", f"{pls.get('suivi_mm', float('nan')):.2f}"],
                       ["force pendant la remontée (log10)", f"{np.sqrt(np.mean(np.square(rl))) if rl else float('nan'):.3f}", ""]],
                      ["prévision", "modèle", "plancher"]) + "\n")
        g = defaultdict(list)
        for o in ouv:
            g[(o["T"], o["H"], o["t_maintien_min"])].append((o["e_apres_mesure_mm"], o["e_apres_prevu_mm"], o["r_ouv"]))
        s.append(_t([[f"{k[0]:.0f}", k[1], f"{k[2]:g}", len(v), f"{np.mean([x[0] for x in v]):.2f}",
                      f"{np.mean([x[1] for x in v]):.2f}", f"{np.mean([x[1] - x[0] for x in v]):+.2f}",
                      f"{np.mean([x[2] for x in v]):.2f}"] for k, v in sorted(g.items())],
                    ["T (°C)", "H", "maintien (min)", "n", "e_après mesuré (mm)", "prévu (mm)", "écart (mm)", "σ_ouv/σ_max prévu"]))
    for nom, cal, ev in res:
        s.append(f"\n## {nom}\n\n")
        s.append(_t([[g[0], f"{g[1]:.0f}", d["n"], f"{d['rms']:.3f}", f"{100 * (10 ** d['biais'] - 1):+.0f} %"]
                     for g, d in _par_groupe(ev).items()], ["H", "T (°C)", "n", "RMS log10", "biais"]))
    chemin.write_text("".join(s), encoding="utf-8")
