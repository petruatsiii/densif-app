#!/usr/bin/env python3
"""Point d'entrée unique du modèle de densification du peuplier (v5).

Utilisation (dans un terminal ouvert dans ce dossier) :
    python main.py controle              lit l'Excel et les courbes, liste les essais et les anomalies
    python main.py explorer              étape E0 : indicateurs, tests de normalisation, figures, rapport
    python main.py explorer --raideur 150   idem avec une autre raideur de presse (kN/mm)
    python main.py thermique -s "C1a.2"     thermique d'une ou plusieurs pièces : CSV couche par couche + figure
    python main.py niveau0               E2 : prédiction sans aucun paramètre ajusté, comparée aux mesures
    python main.py predire -s phase_A    E3 : courbes de chargement prévues (conditions initiales seules) contre mesurées
    python main.py calibrer              E3 : calibre Es_v et κ sur les COURBES de presse complètes, puis valide
    python main.py calibrer --ecrire     idem, et écrit les valeurs dans config/materiau_peuplier.json
    python main.py calibrer --methode indicateurs   ancienne calibration E2b (E_app et σ_plateau)
    python main.py minimal               E3 : test du modèle minimal (couches contre température moyenne)

Sélection (-s) : un nom de config/projet.json → selections (ex. mini, phase_A) ou une liste de codes
séparés par des virgules (ex. "C1a.2,D8a.2"). Les commandes predire, calibrer, valider arrivent en E3 à E6.
Chaque commande écrit ses résultats dans resultats/<commande>_<date>/ avec une copie
de la configuration utilisée (reproductibilité).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from densif5 import VERSION
from densif5.configuration import ErreurConfiguration, charger_tout, chemin_projet
from densif5.execution import Execution


def cmd_controle(config, args, ex: Execution) -> None:
    from densif5.donnees.chargement import charger_essais
    essais = charger_essais(config, ex.journal)
    ex.journal("\nEssais :")
    for e in essais:
        etat = "EXCLU" if e.exclu else ("ok" if e.courbe else "sans courbe")
        ex.journal(f"  [{etat:11s}] {e.etiquette()}  ρ0 = {e.rho0 or 0:.0f} kg/m3, M0 = {e.M0_pct or 0:.1f} % "
                   f"({e.M0_source})" + (f"  — {'; '.join(e.notes + e.exclu)}" if e.notes or e.exclu else ""))


def cmd_explorer(config, args, ex: Execution) -> None:
    from densif5.analyse import exploration, figures, rapports
    if args.raideur is not None:
        config["projet"]["machine"]["raideur_kN_mm"] = args.raideur
    R = exploration.explorer(config, ex.journal)
    figs = figures.toutes(R, config, ex.dossier / "figures")
    rapports.ecrire_csv(R["lignes"], ex.dossier / "indicateurs.csv")
    rapports.rapport_exploration(R, config, figs, ex.dossier / "RAPPORT_EXPLORATION.md")
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_EXPLORATION.md'}")
    ex.journal(f"Indicateurs : {ex.dossier / 'indicateurs.csv'} ; figures : {ex.dossier / 'figures'}")


def _selection(config, essais, texte):
    from densif5.donnees.chargement import selectionner
    if not texte:
        return [e for e in essais if e.utilisable]
    sel = config["projet"]["selections"].get(texte)
    if sel is not None:
        return [e for e in selectionner(essais, sel) if e.utilisable]
    codes = [c.strip() for c in texte.split(",") if c.strip()]
    trouves = [e for e in essais if e.code in codes and e.utilisable]
    manquants = set(codes) - {e.code for e in trouves}
    if manquants:
        raise ErreurConfiguration(f"pièces introuvables ou exclues : {', '.join(sorted(manquants))}")
    return trouves


def cmd_thermique(config, args, ex: Execution) -> None:
    import csv
    from densif5.analyse import figures
    from densif5.donnees.chargement import charger_essais
    from densif5.thermique import simulation as si
    essais = _selection(config, charger_essais(config, ex.journal), args.selection or "mini")
    for e in essais:
        hist = si.simuler(e, config)
        n = hist.T_C.shape[1]
        ch = ex.dossier / f"thermique_{e.code}.csv"
        with ch.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["# " + e.etiquette()])
            w.writerow(["temps_s", "phase", "epaisseur_mm", "T_bas_C", "T_coeur_C", "T_haut_C"]
                       + [f"T_couche{i + 1}_z0={z:.2f}mm" for i, z in enumerate(hist.z0_mm)])
            for k in range(0, len(hist.t_s), max(1, int(round(1.0 / config["projet"]["numerique"]["dt_s"])))):
                T = hist.T_C[k]
                w.writerow([f"{hist.t_s[k]:.2f}", hist.phase[k], f"{hist.epaisseur_mm[k]:.4f}", f"{T[0]:.2f}",
                            f"{T[n // 2]:.2f}", f"{T[-1]:.2f}"] + [f"{x:.2f}" for x in T])
        fig = figures.thermique_piece(hist, e, ex.dossier)
        i0 = int(abs(hist.t_s).argmin())
        ex.journal(f"  {e.etiquette()} : début de charge bas/cœur/haut = {hist.T_C[i0, 0]:.0f} / "
                   f"{hist.T_C[i0, n // 2]:.0f} / {hist.T_C[i0, -1]:.0f} °C ; fin = {hist.T_C[-1, 0]:.0f} / "
                   f"{hist.T_C[-1, n // 2]:.0f} / {hist.T_C[-1, -1]:.0f} °C -> {ch.name}, {fig.name}")


def cmd_niveau0(config, args, ex: Execution) -> None:
    from densif5.analyse import exploration, figures, niveau0, rapports
    R = exploration.explorer(config, ex.journal)
    N = niveau0.niveau0(R, config, ex.journal)
    fig = figures.niveau0(N, R, ex.dossier)
    rapports.rapport_niveau0(N, config, fig, ex.dossier / "RAPPORT_NIVEAU0.md")
    rapports.ecrire_csv([{**l, **{f"prevu_{k.replace('_prevu', '')}": v for k, v in p.items() if k.endswith("prevu")}}
                         for l, p in zip(R["lignes_v20"], next(iter(N["variantes"].values()))["lignes"])],
                        ex.dossier / "indicateurs.csv")
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_NIVEAU0.md'}")


def _entree_ou_creer(mat: dict, chemin: str) -> dict:
    """Entrée de configuration (créée vide si absente : constantes E9 d'une ancienne configuration)."""
    d = mat
    for p in chemin.split("."):
        d = d.setdefault(p, {})
    d.setdefault("valeur", 0.0)
    return d


def _ecrire_params(params: dict, chemins: dict, info: str, ex: Execution) -> None:
    import json
    import shutil
    from densif5.configuration import RACINE, entree
    p = RACINE / "config" / "materiau_peuplier.json"
    shutil.copy2(p, p.with_name(p.name + ".avant_calibration"))
    mat = json.loads(p.read_text(encoding="utf-8"))
    for nom, v in params.items():
        e = entree(mat, chemins[nom])
        e["valeur"] = round(float(v), 6)
        e["etiquette"] = "CAL"
        e["calibration"] = info
    p.write_text(json.dumps(mat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ex.journal(f"valeurs écrites dans {p.name} (ancienne version : {p.name}.avant_calibration)")


def cmd_calibrer(config, args, ex: Execution) -> None:
    if args.methode == "indicateurs":
        return cmd_calibrer_indicateurs(config, args, ex)
    if args.methode == "maintien":
        return cmd_calibrer_maintien(config, args, ex)
    from densif5.analyse import exploration, figures, rapports
    from densif5.calibration import courbes, decoupage
    R = exploration.explorer(config, ex.journal)
    cal_l, val_l = decoupage.decouper(R["lignes"], config["projet"])
    noms = config["projet"]["calibration_courbes"]["parametres"]
    ex.journal(f"calibration sur les courbes : {len(cal_l)} pièces ; validation : {len(val_l)} pièces ; paramètres {noms}")
    if courbes.poids_maintiens(config) > 0:
        ex.journal("  calibration CONJOINTE : chargements et maintiens (la viscosité C est calibrée avec le reste)")
    from densif5.configuration import RACINE as _R
    reprise = _R / "resultats" / "calibration_en_cours.json"
    if args.reprendre:
        ex.journal(f"  --reprendre : départ depuis {reprise} s'il correspond")
    cal = courbes.calibrer(cal_l, config, noms, journal=ex.journal, point_de_reprise=reprise, reprendre=args.reprendre)
    ev_c = courbes.evaluer(cal_l, config, cal["params"], journal=ex.journal, libelle="simulation des pièces de calibration")
    ev_v = courbes.evaluer(val_l, config, cal["params"], journal=ex.journal,
                           libelle="simulation des pièces de validation") if val_l else None
    if ev_v:
        ex.journal(f"  validation : RMS log10 {ev_v['rms_log_moyen']:.3f}, biais {ev_v['biais_log_moyen']:+.3f}")
    else:
        ex.journal("  toutes les pièces servent à la calibration : erreur de prédiction par « python main.py valider »")
    from densif5.calibration import ouverture as _ouv
    cfg = courbes._cfg_params(config, cal["params"])
    k_o = _ouv.calibrer_complete(cal_l)        # E9 : φ, τ, β, p mesurés sur les courbes d'ouverture
    for nm, ch_ in _ouv.CHEMINS_E9.items():
        _entree_ou_creer(cfg["materiau"], ch_)["valeur"] = k_o[nm]
    o = _ouv.calibrer(cal_l, cfg)
    if _ouv.reglage_humidite(cfg)["forme"] == "M_plus_Mc":     # E11 : recouvrance pondérée par l'eau des couches
        _entree_ou_creer(cfg["materiau"], _ouv.CHEMIN_MC)["valeur"] = o["M_c_pct"]
        ex.journal(f"  ouverture (E11) : recouvrance ∝ (M + M_c) des couches écrasées, M_c = {o['M_c_pct']:.1f} %")
    ev_o = _ouv.evaluer(val_l or cal_l, cfg, o["lambda"])
    ex.journal(f"  ouverture (E9) : φ = {k_o['phi']:.3f}, τ = {k_o['tau']:.2f} s, β = {k_o['beta']:.2f}, p = {k_o['p']:.2f} "
               f"({k_o['n']} courbes d'ouverture) ; λ = {o['lambda']:.3f} ({o['n_pieces']} pièces) ; "
               f"e_après RMS {ev_o['rms_mm']:.2f} mm, recouvrance instantanée {ev_o['instantane_rms_mm']:.2f} mm, "
               f"différée {ev_o['differe_rms_mm']:.2f} mm")
    if args.ecrire:
        p_ecr = dict(cal["params"]); p_ecr["lambda_rec"] = o["lambda"]
        ch = dict(courbes.CHEMINS); ch["lambda_rec"] = _ouv.CHEMIN_LAMBDA
        if _ouv.reglage_humidite(cfg)["forme"] == "M_plus_Mc":
            p_ecr["M_c_rec"] = o["M_c_pct"]; ch["M_c_rec"] = _ouv.CHEMIN_MC
        for nm, ch_ in _ouv.CHEMINS_E9.items():
            p_ecr[f"ouv_{nm}"] = k_o[nm]; ch[f"ouv_{nm}"] = ch_
        _ecrire_params(p_ecr, ch, f"{ex.dossier.name} : courbes de {cal['n_pieces']} pièces (λ : e_après)", ex)
        from densif5.analyse import incertitude as _inc
        from densif5.configuration import charger_tout as _ct
        ref = _inc.ecrire_reference(_ct(), VERSION, ex.dossier.name, cal["n_pieces"], chemin_projet(config["projet"], "excel"))
        ex.journal(f"calibration de référence gelée : {ref.name} (les prédictions l'utilisent ; ne recalibrer que si le modèle change)")
    figs = [figures.courbes_prevues(ev_c, ex.dossier, f"Calibration ({cal['n_pieces']} pièces)", "12b_courbes_calibration.png")]
    if ev_v:
        figs.insert(0, figures.courbes_prevues(ev_v, ex.dossier, "Validation : pièces jamais vues, prévues depuis leurs "
                                               "seules conditions initiales", "12_courbes_validation.png"))
    rapports.rapport_calibration_courbes(cal, ev_c, ev_v or ev_c, config, figs, ex.dossier / "RAPPORT_CALIBRATION.md",
                                         args.ecrire)
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_CALIBRATION.md'}")


def cmd_valider(config, args, ex: Execution) -> None:
    """Validation croisée par réplicat (erreur de PRÉDICTION honnête). Pour chaque réplicat de la phase A :
    calibration sur les deux autres, prévision de celui-ci ; puis phase A → autres phases. Figures : par groupe et
    par pièce, chaque pièce prévue par un modèle qui ne l'a JAMAIS vue. Long (≈ 1 h)."""
    from densif5.analyse import exploration, figures, rapports
    from densif5.calibration import courbes, decoupage
    from densif5.resolution import integrateur
    R = exploration.explorer(config, ex.journal)
    noms = config["projet"]["calibration_courbes"]["parametres"]
    par_code = {l["code"]: l["essai"] for l in R["lignes"]}
    from densif5.avancement import Avancement
    res, lignes_A, lignes_autres = [], [], []
    essais_complets = []
    plis = list(decoupage.plis_replicats(R["lignes"], config["projet"]))
    av = Avancement(len(plis), "validation croisée, plis", ex.journal)
    ex.journal(f"{len(plis)} plis (≈ 10 à 15 min par pli sur 2 cœurs)")
    for nom, cal_l, test_l in plis:
        ex.journal(f"pli « {nom} » : calibration sur {len(cal_l)} pièces, test sur {len(test_l)}")
        cal = courbes.calibrer(cal_l, config, noms, journal=ex.journal)
        ev = courbes.evaluer(test_l, config, cal["params"], journal=ex.journal, libelle=f"pli {nom}, pièces test")
        ex.journal(f"  test : RMS log10 {ev['rms_log_moyen']:.3f}, biais {ev['biais_log_moyen']:+.3f}")
        from densif5.calibration import maintien as _mt
        ev["maintiens"] = _mt.evaluer(test_l, courbes._cfg_params(config, cal["params"]))
        if ev["maintiens"]["lignes"]:
            ex.journal(f"  maintiens test : RMS sur r(t) {ev['maintiens']['rms_moyen']:.3f} ({len(ev['maintiens']['lignes'])} pièces)")
        cfg = courbes._cfg_params(config, cal["params"])
        from densif5.calibration import ouverture as _ouv
        k_o = _ouv.calibrer_complete(cal_l)    # E9 : constantes d'ouverture mesurées sur les pièces de calibration
        for nm, ch_ in _ouv.CHEMINS_E9.items():
            _entree_ou_creer(cfg["materiau"], ch_)["valeur"] = k_o[nm]
        o_c = _ouv.calibrer(cal_l, cfg)
        lam = o_c["lambda"]
        if _ouv.reglage_humidite(cfg)["forme"] == "M_plus_Mc":     # E11 : M_c ajusté sur les seules pièces du pli
            _entree_ou_creer(cfg["materiau"], _ouv.CHEMIN_MC)["valeur"] = o_c["M_c_pct"]
        ev["ouverture"] = _ouv.evaluer(test_l, cfg, lam)
        ev["ouverture"]["plancher_mm"] = _ouv.plancher_mm(R["lignes"])
        ev["ouverture"]["planchers"] = _ouv.planchers_ouverture(R["lignes"])
        ev["ouverture"]["constantes"] = k_o
        for o in ev["ouverture"]["lignes"]:
            o["lambda"] = lam
        if ev["ouverture"]["lignes"]:
            ex.journal(f"  ouverture test : λ {lam:.3f}, M_c {o_c['M_c_pct']:.1f} %, e_après RMS {ev['ouverture']['rms_mm']:.2f} mm "
                       f"(sans recouvrance {ev['ouverture']['rms_sans_recouvrance_mm']:.2f} mm)")
        res.append((nom, cal, ev))
        _entree_ou_creer(cfg["materiau"], _ouv.CHEMIN_LAMBDA)["valeur"] = lam      # E13 : essai complet prévu
        from densif5.resolution import cycles as _cy
        for o in ev["lignes"]:
            e = par_code[o["code"]]
            if e.courbe is not None and e.e_apres_mm is not None:
                essais_complets.append((e, _cy.simuler(e, cfg, _cy.protocole_standard(e))))
            r_m = integrateur.simuler_charge(e, cfg, avec_maintien=True) if e.t_maintien_min > 0 else None
            o["conditions"] = o["conditions"] + f" — prévu sans l'avoir vue (pli {nom})"
            figures.piece_prevue(e, o, r_m, ex.dossier)
        (lignes_A if nom.startswith("réplicat") else lignes_autres).extend(ev["lignes"])
        av.pas(f"pli {nom} terminé")
    if lignes_A:
        figures.courbes_prevues({"lignes": lignes_A}, ex.dossier, "Validation croisée : chaque pièce de la phase A prévue "
                                "par un modèle calibré SANS sa planche", "12_validation_croisee.png")
        figures.courbes_prevues({"lignes": lignes_A}, ex.dossier, "Validation croisée, début de courbe (partie élastique "
                                "et coude) : chaque pièce prévue sans sa planche", "12c_validation_croisee_debut.png", eps_max=0.12)
    lm_A = [o for nom, _, ev in res if nom.startswith("réplicat") for o in (ev.get("maintiens") or {}).get("lignes", [])]
    if lm_A:                 # E14c : maintiens r(t) mesurés / prévus, chaque pièce prévue sans sa planche, par condition
        f15 = figures.relaxation_prevue({"lignes": lm_A}, ex.dossier, "Validation croisée : maintiens r(t) mesurés et "
                                        "prévus, chaque pièce prévue par un modèle calibré SANS sa planche",
                                        "15_maintiens_validation_croisee.png")
        ex.journal(f"  maintiens en validation croisée : {f15.name} ({len(lm_A)} pièces)")
    if essais_complets:      # E13 : une pièce maintenue 5 min par groupe, essai entier prévu sans l'avoir vue
        choix, vus = [], set()
        for e, Rc in sorted(essais_complets, key=lambda x: (x[0].H, x[0].T_plateaux_C, abs(x[0].t_maintien_min - 5))):
            if (e.H, e.T_plateaux_C) not in vus:
                vus.add((e.H, e.T_plateaux_C)); choix.append((e, Rc))
        f_ = figures.essai_complet(choix, ex.dossier, "Validation croisée : essais ENTIERS (charge, maintien, remontée, "
                                   "suivi) prévus sans voir la planche de la pièce")
        ex.journal(f"  essais complets : {f_.name}")
    rapports.rapport_validation_croisee(res, ex.dossier / "RAPPORT_VALIDATION_CROISEE.md", config["projet"]["indicateurs"])
    # E10 : erreurs de prédiction mesurées -> intervalles de prédiction (config/incertitudes.json)
    from densif5.analyse import incertitude as _inc
    plis_A = [(nom, cal, ev) for nom, cal, ev in res if nom.startswith("réplicat")]
    if plis_A:
        rms = lambda x: float(np.sqrt(np.mean(np.square(x)))) if len(x) else float("nan")
        ouv = [o for _, _, ev in plis_A for o in (ev.get("ouverture") or {}).get("lignes", [])]
        mt_ = [ev["maintiens"]["rms_moyen"] for _, _, ev in plis_A if ev.get("maintiens", {}).get("lignes")]
        d = {"source": f"{ex.dossier.name} (validation croisée par réplicat, modèle {VERSION})",
             "courbe_log10": rms([o["rms_log"] for o in lignes_A]),
             "maintien_r": float(np.mean(mt_)) if mt_ else _inc.DEFAUT["maintien_r"],
             "e_apres_mm": rms([o["ecart_mm"] for o in ouv]) if ouv else _inc.DEFAUT["e_apres_mm"],
             "instantane_mm": rms([o["instantane_prevu_mm"] - o["instantane_mesure_mm"] for o in ouv if "instantane_prevu_mm" in o]),
             "differe_mm": rms([o["differe_prevu_mm"] - o["differe_mesure_mm"] for o in ouv if "differe_prevu_mm" in o]),
             "parametres_plis": [cal["params"] for _, cal, _ in plis_A]}
        ex.journal(f"  incertitudes de prédiction écrites : {_inc.ecrire(d).name} (courbe ± {1.96 * d['courbe_log10']:.3f} log10, "
                   f"e_après ± {1.96 * d['e_apres_mm']:.2f} mm à 95 %)")
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_VALIDATION_CROISEE.md'} ; une figure par pièce dans {ex.dossier / 'pieces'}")


def cmd_calibrer_maintien(config, args, ex: Execution) -> None:
    """E4 : viscosité C calibrée sur les MAINTIENS des pièces de calibration ; validation sur les maintiens des
    autres pièces, sur l'effet de vitesse (phase B, jamais utilisé) et sur les courbes de chargement."""
    from densif5.analyse import exploration, figures, rapports
    from densif5.calibration import courbes, decoupage, maintien
    if config["modele"].get("viscosite", "aucune") == "aucune":
        raise ValueError("config/modele.json : viscosite = aucune ; choisir eyring_log pour calibrer C")
    R = exploration.explorer(config, ex.journal)
    cal_l, val_l = decoupage.reference(R["lignes"], config["projet"])
    ex.journal(f"calibration de C sur les maintiens de {len(maintien.avec_maintien(cal_l))} pièces")
    cal = maintien.calibrer(cal_l, config, journal=ex.journal)
    C = cal["C"]
    ev_mc, ev_mv = maintien.evaluer(cal_l, config, C), maintien.evaluer(val_l, config, C)
    ex.journal(f"  maintiens de validation : RMS {ev_mv['rms_moyen']:.3f}, biais {ev_mv['biais_moyen']:+.3f}")
    V = maintien.evaluer_vitesse([l["essai"] for l in R["lignes"]], config, C)
    for o in V:
        ex.journal(f"  vitesse {o['H']} ({o['echantillon']}) : mesuré {np.round(o['mesure'], 3)}, prévu {np.round(o['prevu'], 3)}")
    ev_v = courbes.evaluer(val_l, config, {"C_visc": C}, journal=ex.journal, libelle="chargements de validation")
    ex.journal(f"  chargements de validation : RMS log10 {ev_v['rms_log_moyen']:.3f}, biais {ev_v['biais_log_moyen']:+.3f}")
    if args.ecrire:
        _ecrire_params({"C_visc": C}, courbes.CHEMINS, f"{ex.dossier.name} : maintiens de {cal['n_pieces']} pièces", ex)
    figs = [figures.relaxation_prevue(ev_mv, ex.dossier, "Maintiens des pièces de validation (jamais vus), prévus "
                                      "depuis leurs seules conditions initiales"),
            figures.relaxation_prevue(ev_mc, ex.dossier, "Maintiens des pièces de calibration", "15b_maintiens_calibration.png"),
            figures.vitesse_prevue(V, ex.dossier),
            figures.courbes_prevues(ev_v, ex.dossier, "Chargements de validation avec viscosité", "12_courbes_validation.png")]
    rapports.rapport_maintien(cal, ev_mc, ev_mv, V, ev_v, figs, ex.dossier / "RAPPORT_MAINTIEN.md", args.ecrire)
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_MAINTIEN.md'}")


def cmd_minimal(config, args, ex: Execution) -> None:
    from densif5.analyse import exploration, figures, rapports
    from densif5.calibration import courbes, decoupage
    R = exploration.explorer(config, ex.journal)
    cal_l, val_l = decoupage.reference(R["lignes"], config["projet"])
    comp = {}
    for mode in ("couches", "moyenne"):
        cal = courbes.calibrer(cal_l, config, ["Es_v_MPa", "kappa"], mode=mode, journal=ex.journal)
        ev = courbes.evaluer(val_l, config, cal["params"], mode=mode)
        comp[mode] = {"params": cal["params"], "cal": cal["rms_log10"], "val": ev["rms_log_moyen"],
                      "biais_groupes": {g: d["biais"] for g, d in rapports._par_groupe(ev).items()}}
        ex.journal(f"  {mode} : validation RMS log10 {ev['rms_log_moyen']:.3f}")
    fig = figures.comparaison_modeles(comp, ex.dossier)
    rapports.rapport_minimal(comp, fig, ex.dossier / "RAPPORT_MODELE_MINIMAL.md")
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_MODELE_MINIMAL.md'}")


def cmd_predire(config, args, ex: Execution) -> None:
    import csv
    import numpy as np
    from densif5.analyse import exploration, figures
    from densif5.calibration import courbes
    from densif5.resolution import integrateur
    R = exploration.explorer(config, ex.journal)
    codes = {e.code for e in _selection(config, R["essais"], args.selection or "phase_A")}
    from densif5.analyse import incertitude as _inc
    _inc.verifier_reference(config, VERSION, ex.journal)
    Ltout = [l for l in R["lignes"] if l["code"] in codes]
    L = [l for l in Ltout if l["v_mm_min"] == 20.0]          # figure par groupe : vitesse nominale
    params = {}
    ev_tout = courbes.evaluer(Ltout, config, params, journal=ex.journal, libelle="simulation des chargements")
    ev = dict(ev_tout, lignes=[o for o in ev_tout["lignes"] if any(l["code"] == o["code"] for l in L)])
    par_code = {l["code"]: l["essai"] for l in Ltout}
    from densif5.avancement import Avancement
    av = Avancement(len(ev_tout["lignes"]), "maintiens et figures par pièce", ex.journal, tous=max(1, len(Ltout) // 10))
    for o in ev_tout["lignes"]:
        av.pas(o["code"])
        r = o["resultat"]
        e = par_code[o["code"]]
        r_m = integrateur.simuler_charge(e, config, avec_maintien=True) if e.t_maintien_min > 0 else None
        figures.piece_prevue(e, o, r_m, ex.dossier)
        with (ex.dossier / f"courbe_{o['code']}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow([f"# {o['conditions']} ({o['code']})"])
            w.writerow(["temps_s", "course_traverse_mm", "eps_bois_prevu", "sigma_prevu_MPa", "sigma_mesure_MPa_meme_eps",
                        "eps_couche_bas", "eps_couche_coeur", "eps_couche_haut", "T_bas_C", "T_coeur_C", "T_haut_C"])
            n = r.eps_couches.shape[1]
            for i in range(0, len(r.t_s), max(1, len(r.t_s) // 200)):
                w.writerow([f"{r.t_s[i]:.2f}", f"{r.course_mm[i]:.4f}", f"{r.eps_bois[i]:.5f}", f"{r.sigma_MPa[i]:.4f}",
                            f"{np.interp(r.eps_bois[i], o['eps_mes'], o['sig_mes']):.4f}", f"{r.eps_couches[i, 0]:.4f}",
                            f"{r.eps_couches[i, n // 2]:.4f}", f"{r.eps_couches[i, -1]:.4f}", f"{r.T_couches[i, 0]:.1f}",
                            f"{r.T_couches[i, n // 2]:.1f}", f"{r.T_couches[i, -1]:.1f}"])
        ex.journal(f"  {o['conditions']} ({o['code']}) : RMS log10 {o['rms_log']:.3f}, biais {100 * (10 ** o['biais_log'] - 1):+.0f} %")
    from densif5.calibration import ouverture as _ouv
    from densif5.configuration import valeur as _val
    lam_o = _val(config["materiau"], _ouv.CHEMIN_LAMBDA)
    items = []
    for l in L:
        e = l["essai"]
        if e.e_apres_mm is None or e.phase != "A":
            continue
        s_o = _ouv.etat_ouverture_complet(e, config)
        items.append((e, _ouv.ouverture_complete(e, s_o, config, lam_o), _ouv.mesures(e)))
    if items:
        figures.ouverture_prevue(items, ex.dossier)
        ex.journal(f"  ouverture (E9) : 13_ouverture_prevue.png ({len(items)} pièces)")
        from densif5.resolution import cycles as _cy      # E13 : essai entier, une pièce maintenue 5 min par groupe
        choix, vus = [], set()
        for e, _, _ in sorted(items, key=lambda x: (x[0].H, x[0].T_plateaux_C, abs(x[0].t_maintien_min - 5))):
            if (e.H, e.T_plateaux_C) not in vus:
                vus.add((e.H, e.T_plateaux_C)); choix.append((e, _cy.simuler(e, config, _cy.protocole_standard(e))))
        f_ = figures.essai_complet(choix, ex.dossier, "Essais entiers (charge, maintien, remontée, suivi) prévus depuis "
                                   "les seules conditions initiales (calibration de référence)")
        ex.journal(f"  essais complets : {f_.name}")
    if ev["lignes"]:
        figures.courbes_prevues(ev, ex.dossier, "Courbes de chargement prévues depuis les seules conditions initiales",
                                "12_courbes_prevues.png")
        figures.courbes_prevues(ev, ex.dossier, "Début de courbe (partie élastique et coude)", "12c_courbes_prevues_debut.png",
                                eps_max=0.12)
    rep = {}
    for H in ("H0", "H2"):
        for T in (130.0, 170.0):
            o = next((x for x in ev["lignes"] if x["groupe"] == (H, T)), None)
            if o:
                rep[(o["conditions"].split(" · maintien")[0] + f" ({o['code']})", H, T)] = o["resultat"]
    if rep:
        figures.profils_densification(rep, ex.dossier)
    ex.journal(f"\nRMS log10 moyen {ev_tout['rms_log_moyen']:.3f} sur {len(Ltout)} pièces ; une figure par pièce dans "
               f"{ex.dossier / 'pieces'} ; résultats : {ex.dossier}")


def cmd_simuler(config, args, ex: Execution) -> None:
    """Courbe prévue pour des données initiales LIBRES (pièce non testée) : python main.py simuler -f cas.json"""
    import csv
    from densif5.analyse import figures
    from densif5.configuration import RACINE
    from densif5.resolution import integrateur, simulation_libre
    chemin = Path(args.fichier) if args.fichier else RACINE / "config" / "exemple_simulation.json"
    ex.journal(f"données initiales : {chemin}")
    from densif5.analyse import incertitude as _inc
    from densif5.resolution import aveugle as _av
    _inc.verifier_reference(config, VERSION, ex.journal)
    inc = _inc.charger()
    res = []
    for e, hors in simulation_libre.lire_cas(chemin):
        r = integrateur.simuler_charge(e, config, avec_maintien=e.t_maintien_min > 0,
                                       dt=0.01 if e.v_mm_min > 100 else None)
        res.append((e, r, hors))
        ex.journal(f"  {e.code} : σ à ε = 0.1 / 0.3 / 0.5 : " + " / ".join(
            f"{np.interp(x, r.eps_bois, r.sigma_MPa):.2f}" for x in (0.1, 0.3, 0.5)) + " MPa"
            + (f" ; maintien : σ fin / σ début = {r.sigma_maintien_MPa[-1] / r.sigma_MPa[-1]:.2f}" if r.t_maintien_s is not None else ""))
        from densif5.calibration import ouverture as _ouv
        from densif5.configuration import valeur as _val
        s_o = _ouv.etat_ouverture_complet(e, config)
        o_o = _ouv.ouverture_complete(e, s_o, config, _val(config['materiau'], _ouv.CHEMIN_LAMBDA))
        ex.journal(f"    ouverture (E11) : recouvrance pendant la remontée {o_o['instantane_mm']:.2f} mm, pendant le suivi "
                   f"{o_o['differe_suivi_mm']:.2f} mm ; épaisseur en fin de suivi {o_o['epaisseur_fin_suivi_mm']:.2f} mm, "
                   f"après sortie {o_o['epaisseur_apres_mm']:.2f} mm (e0 {e.e0_mm:.2f} mm, σ_ouv/σ_max {s_o['r_ouv']:.2f})")
        p_av = _av.predire_cas(e, config, inc)
        ex.journal(f"    intervalle à 95 % : σ(0.3) [{np.interp(0.3, p_av['eps'], p_av['sigma_bas_MPa']):.2f} ; "
                   f"{np.interp(0.3, p_av['eps'], p_av['sigma_haut_MPa']):.2f}] MPa, épaisseur après sortie "
                   f"[{p_av['ouverture']['epaisseur_apres_95pct_mm'][0]:.2f} ; {p_av['ouverture']['epaisseur_apres_95pct_mm'][1]:.2f}] mm"
                   + (f" (dépendance aux paramètres ± {1.96 * p_av['u_param_log10_max']:.3f} log10 : la calibration pèse)"
                      if p_av['u_param_log10_max'] > 0.5 * inc['courbe_log10'] else ""))
        pa_ = p_av.get("densite_apres_sortie")
        ex.journal(f"    profil de densité : faces / cœur = {p_av['densite']['rapport_faces_coeur']:.2f} en fin de charge"
                   + (f", {pa_['rapport_faces_coeur']:.2f} après la sortie (E11, recouvrance couche par couche)" if pa_ else "")
                   + f" (fichier densite_{e.code.replace(' ', '_')}.csv)")
        with (ex.dossier / f"densite_{e.code.replace(' ', '_')}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["couche", "z_fin_charge_mm", "masse_volumique_fin_charge_kg_m3", "z_apres_sortie_mm",
                        "masse_volumique_apres_sortie_kg_m3"])
            for i, (z, rho) in enumerate(zip(p_av["densite"]["z_mm"], p_av["densite"]["rho_kg_m3"])):
                w.writerow([i + 1, f"{z:.3f}", f"{rho:.1f}"] + ([f"{pa_['z_mm'][i]:.3f}", f"{pa_['rho_kg_m3'][i]:.1f}"] if pa_ else ["", ""]))
        for h in hors:
            ex.journal(f"    ⚠ hors du domaine des essais (extrapolation) : {h}")
        with (ex.dossier / f"simulation_{e.code.replace(' ', '_')}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow([f"# {e.code} : M0 {e.M0_pct:g} %, ρ0 {e.rho0:.0f} kg/m3, pièce {e.T_initiale_C:g} °C, plateaux "
                        f"{e.T_plateaux_C:g} °C, {e.v_mm_min:g} mm/min, maintien {e.t_maintien_min:g} min"])
            w.writerow(["phase", "temps_s", "eps_bois", "sigma_MPa"])
            for i in range(len(r.t_s)):
                w.writerow(["charge", f"{r.t_s[i]:.2f}", f"{r.eps_bois[i]:.5f}", f"{r.sigma_MPa[i]:.4f}"])
            if r.t_maintien_s is not None:
                for t, sg in zip(r.t_maintien_s, r.sigma_maintien_MPa):
                    w.writerow(["maintien", f"{r.t_s[-1] + t:.2f}", f"{r.eps_bois[-1]:.5f}", f"{sg:.4f}"])
    fig = figures.simulations(res, ex.dossier)
    ex.journal(f"\nFigure : {fig}")


def cmd_cycles(config, args, ex: Execution) -> None:
    """E12 : protocoles libres (paliers, maintiens intermédiaires, décharges, recharges) :
    python main.py cycles -f mon_protocole.json   (modèle : config/exemple_cycles.json)"""
    import csv
    from densif5.analyse import incertitude as _inc
    from densif5.avancement import Avancement
    from densif5.resolution import cycles
    from densif5.configuration import RACINE
    chemin = Path(args.fichier) if args.fichier else RACINE / "config" / "exemple_cycles.json"
    ex.journal(f"protocoles : {chemin}")
    _inc.verifier_reference(config, VERSION, ex.journal)
    cas = cycles.lire_protocoles(chemin)
    av = Avancement(len(cas), "protocoles", ex.journal)
    res = []
    for e, seg, hors in cas:
        R = cycles.simuler(e, config, seg)
        res.append((e, seg, R))
        nom = e.code.replace(" ", "_")
        ex.journal(f"  {e.code} : M0 {e.M0_pct:g} %, ρ0 {e.rho0:.0f} kg/m3, pièce {e.T_initiale_C:g} °C, plateaux "
                   f"{e.T_plateaux_C:g} °C, e0 {e.e0_mm:g} mm")
        for ph in R.fin_segments:
            sgm = seg[ph["segment"]]
            i = max(j for j, k in enumerate(R.segment) if k == ph["segment"]) if ph["segment"] in R.segment else None
            sig = R.sigma_MPa[i] if i is not None else 0.0
            ep = float(np.sum(ph["h_mm"]))
            ex.journal(f"    {ph['segment'] + 1}. {sgm['type']:<15} fin à t = {ph['t_s']:7.1f} s : σ {sig:6.2f} MPa, "
                       f"épaisseur {ep:6.2f} mm, ρ moyenne {e.rho0 * e.e0_mm / ep:4.0f} kg/m3")
        if R.epaisseur_finale_mm is not None:
            ex.journal(f"    épaisseur après sortie : {R.epaisseur_finale_mm:.2f} mm")
        if not cycles.est_standard(seg):
            ex.journal("    ⚠ protocole différent de ceux des essais : prédiction NON VALIDÉE (aucun essai de ce type)")
        for h in hors:
            ex.journal(f"    ⚠ hors du domaine des essais (extrapolation) : {h}")
        with (ex.dossier / f"cycles_{nom}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["segment", "type", "temps_s", "course_traverse_mm", "epaisseur_mm", "eps_bois", "sigma_MPa"])
            for j in range(len(R.t_s)):
                k = R.segment[j]
                w.writerow([k + 1, seg[k]["type"], f"{R.t_s[j]:.2f}", f"{R.course_mm[j]:.4f}",
                            f"{e.e0_mm - R.ecrasement_mm[j]:.4f}", f"{R.ecrasement_mm[j] / e.e0_mm:.5f}",
                            f"{R.sigma_MPa[j]:.4f}"])
        with (ex.dossier / f"cycles_densite_{nom}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["couche"] + [f"rho_fin_segment_{ph['segment'] + 1}_{seg[ph['segment']]['type']}_kg_m3"
                                     for ph in R.fin_segments])
            for i in range(len(R.fin_segments[0]["rho_kg_m3"]) if R.fin_segments else 0):
                w.writerow([i + 1] + [f"{ph['rho_kg_m3'][i]:.1f}" for ph in R.fin_segments])
        av.pas(e.code)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
    for e, seg, R in res:
        eb = R.eps_bois()
        ax[0].plot(eb, R.sigma_MPa, lw=1.2, label=e.code)
        ax[1].plot(R.t_s, R.sigma_MPa, lw=1.2)
        ax[2].plot(R.t_s, e.e0_mm - np.asarray(R.ecrasement_mm), lw=1.2)
    ax[0].set_xlabel("déformation du bois ε"); ax[0].set_ylabel("contrainte σ (MPa)")
    ax[1].set_xlabel("temps (s)"); ax[1].set_ylabel("contrainte σ (MPa)")
    ax[2].set_xlabel("temps (s)"); ax[2].set_ylabel("épaisseur de la pièce (mm)")
    for a in ax:
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=8)
    fig.suptitle("Protocoles libres : prédictions du modèle, non validées par des essais de ce type", fontsize=11)
    fig.tight_layout()
    fig.savefig(ex.dossier / "cycles.png", dpi=130)
    plt.close(fig)
    ex.journal(f"\nFigure : {ex.dossier / 'cycles.png'} ; CSV : cycles_<cas>.csv (temps), cycles_densite_<cas>.csv (profils)")


def cmd_aveugle(config, args, ex: Execution) -> None:
    """E10 : prédiction à l'aveugle SCELLÉE d'essais prévus : python main.py aveugle -f plan.json"""
    import csv
    import json as _json
    from densif5.analyse import incertitude as _inc
    from densif5.configuration import RACINE
    from densif5.resolution import aveugle as _av, simulation_libre
    if not args.fichier:
        raise ValueError("aveugle : donner le plan d'essais avec -f (même format que config/exemple_simulation.json, "
                         "plus « code_essai » une fois l'essai fait)")
    _inc.verifier_reference(config, VERSION, ex.journal)
    inc = _inc.charger()
    ex.journal(f"incertitudes : {inc['source']} (courbe ± {1.96 * inc['courbe_log10']:.3f} log10 à 95 %)")
    plan = _json.loads(Path(args.fichier).read_text(encoding="utf-8"))
    cas = plan["cas"] if isinstance(plan, dict) else plan
    out = {"plan": str(args.fichier), "cas": []}
    for (e, hors), c in zip(simulation_libre.lire_cas(Path(args.fichier)), cas):
        p = _av.predire_cas(e, config, inc)
        p.update(nom=e.code, donnees=c, hors_domaine=hors)
        out["cas"].append(p)
        o = p["ouverture"]
        ex.journal(f"  {e.code} : σ(0.3) = {np.interp(0.3, p['eps'], p['sigma_MPa']):.2f} MPa "
                   f"[{np.interp(0.3, p['eps'], p['sigma_bas_MPa']):.2f} ; {np.interp(0.3, p['eps'], p['sigma_haut_MPa']):.2f}] ; "
                   f"épaisseur après sortie {o['epaisseur_apres_mm']:.2f} mm [{o['epaisseur_apres_95pct_mm'][0]:.2f} ; "
                   f"{o['epaisseur_apres_95pct_mm'][1]:.2f}] ; densité faces/cœur {p['densite']['rapport_faces_coeur']:.2f}")
        for h in hors:
            ex.journal(f"    ⚠ hors du domaine des essais (extrapolation) : {h}")
    (ex.dossier / "PREDICTIONS.json").write_text(_json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    with (ex.dossier / "PREDICTIONS.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cas", "eps", "sigma_prevu_MPa", "sigma_bas_95_MPa", "sigma_haut_95_MPa"])
        for p in out["cas"]:
            for i, x in enumerate(p["eps"]):
                w.writerow([p["nom"], f"{x:.3f}", f"{p['sigma_MPa'][i]:.4f}", f"{p['sigma_bas_MPa'][i]:.4f}", f"{p['sigma_haut_MPa'][i]:.4f}"])
    sc = _av.sceller(ex.dossier, VERSION)
    ex.journal(f"\nPrédictions scellées : {ex.dossier / 'PREDICTIONS.json'} ({sc.name}). Archiver ou envoyer ce dossier AVANT "
               f"les essais ; ensuite : python main.py comparer -f {ex.dossier}")


def cmd_comparer(config, args, ex: Execution) -> None:
    """E10 : compare des prédictions à l'aveugle scellées aux essais réalisés : python main.py comparer -f dossier"""
    import json as _json
    from densif5.donnees.chargement import charger_essais
    from densif5.resolution import aveugle as _av
    if not args.fichier:
        raise ValueError("comparer : donner le dossier de la prédiction à l'aveugle avec -f")
    d = Path(args.fichier)
    ok, msg = _av.verifier_sceau(d)
    ex.journal(msg)
    P = _json.loads((d / "PREDICTIONS.json").read_text(encoding="utf-8"))
    E = {e.code: e for e in charger_essais(config, journal=ex.journal)}
    lignes = ["# Comparaison prédiction à l'aveugle / essais", "", f"{msg}", "",
              "| cas | essai | RMS log10 | biais | points dans l'intervalle 95 % | e_après mesuré / prévu (mm) | dans l'intervalle |",
              "|---|---|---|---|---|---|---|"]
    R = []
    for p in P["cas"]:
        code = (p.get("donnees") or {}).get("code_essai")
        e = E.get(code) if code else None
        if e is None or e.courbe is None:
            ex.journal(f"  {p['nom']} : pas d'essai associé (ajouter « code_essai » dans le plan) ou pas de courbe")
            continue
        c = _av.comparer_cas(p, e)
        R.append(c)
        ea = (f"{c['e_apres_mesure_mm']:.2f} / {c['e_apres_prevu_mm']:.2f}", "oui" if c["e_apres_dans_intervalle"] else "NON") \
            if "e_apres_mesure_mm" in c else ("—", "—")
        lignes.append(f"| {p['nom']} | {code} | {c['rms_log10']:.3f} | {100 * (10 ** c['biais_log10'] - 1):+.0f} % | "
                      f"{100 * c['part_dans_intervalle']:.0f} % | {ea[0]} | {ea[1]} |")
        ex.journal(f"  {p['nom']} ({code}) : RMS log10 {c['rms_log10']:.3f}, {100 * c['part_dans_intervalle']:.0f} % des points dans l'intervalle")
    if R:
        lignes += ["", f"**Ensemble ({len(R)} essai{'s' if len(R) > 1 else ''})** : RMS log10 {np.sqrt(np.mean([c['rms_log10'] ** 2 for c in R])):.3f} ; "
                   f"points dans l'intervalle à 95 % : {100 * np.mean([c['part_dans_intervalle'] for c in R]):.0f} % "
                   "(attendu ≈ 95 % si les intervalles sont justes)."]
    (ex.dossier / "COMPARAISON.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    ex.journal(f"\nRapport : {ex.dossier / 'COMPARAISON.md'}")


def cmd_extrapoler(config, args, ex: Execution) -> None:
    """E10 : tests d'extrapolation (condition jamais vue) : python main.py extrapoler [-s numéros]"""
    import json as _json
    from densif5.analyse import exploration
    from densif5.calibration import extrapolation as _xp
    tests = config["projet"].get("extrapolation") or _xp.TESTS
    if args.selection:
        tests = [tests[int(i) - 1] for i in args.selection.split(",")]
    R = exploration.explorer(config, ex.journal)
    res = []
    for t in tests:
        r = _xp.executer(t, R["lignes"], config, ex.dossier, journal=ex.journal)
        res.append(r)
        ex.journal(f"  → {t['nom']} : courbe {r['courbe']:.3f} (biais {100 * (10 ** r['biais'] - 1):+.0f} %), "
                   f"maintiens {r['maintiens']:.3f}, e_après {r['e_apres_mm']:.2f} mm")
        (ex.dossier / "extrapolation.json").write_text(_json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    L = ["# Tests d'extrapolation : prédire une condition jamais vue", "",
         "Référence : validation croisée par réplicat (nouvelles planches, conditions déjà vues).", "",
         "| test | calibré / prédit (pièces) | constantes fixées | courbe (RMS log10) | biais | maintiens | e_après (mm) | élastique | plateau | ε_D |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        f = r["forme"]
        L.append(f"| {r['nom']} | {r['n_cal']} / {r['n_test']} | {', '.join(f'{k} = {v:g}' for k, v in r['fixes'].items()) or '—'} | "
                 f"{r['courbe']:.3f} | {100 * (10 ** r['biais'] - 1):+.0f} % | {r['maintiens']:.3f} | {r['e_apres_mm']:.2f} | "
                 f"{f.get('E_el', float('nan')):.3f} | {f.get('sigma_pl', float('nan')):.3f} | {f.get('eps_D', float('nan')):.3f} |")
    (ex.dossier / "RAPPORT_EXTRAPOLATION.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_EXTRAPOLATION.md'}")


def cmd_calibrer_indicateurs(config, args, ex: Execution) -> None:
    import json
    import shutil
    from densif5.analyse import exploration, figures, rapports
    from densif5.calibration import decoupage, identification as idf
    from densif5.configuration import RACINE
    R = exploration.explorer(config, ex.journal)
    cal_l, val_l = decoupage.reference(R["lignes"], config["projet"])
    ex.journal(f"calibration : {len(cal_l)} pièces ; validation : {len(val_l)} pièces (autres échantillons)")
    Pc, Pv = idf.preparer(cal_l, config), idf.preparer(val_l, config)
    cal = idf.calibrer(Pc, config)
    for nom, v in cal["params"].items():
        ex.journal(f"  {nom} = {v:.4g} (±{100 * cal['incertitude_rel'][nom]:.0f} %)")
    diag = idf.pente_libre(Pc, cal["params"], config)
    ex.journal(f"  pente vitreuse : littérature {diag['s_litterature']:.4f}, presses {diag['s_presses']:.4f} ± "
               f"{diag['u_s_presses']:.4f} /°C")
    ev_c, ev_v = idf.evaluer(Pc, cal["params"], config), idf.evaluer(Pv, cal["params"], config)
    ex.journal(f"  validation : RMS log10 E_app {ev_v['rms_log_E']:.3f}, σ_pl {ev_v['rms_log_s']:.3f}")
    (ex.dossier / "parametres_calibres.json").write_text(json.dumps(
        {"params": cal["params"], "incertitude_rel": cal["incertitude_rel"], "correlations": cal["correlations"],
         "diagnostic_pente": diag, "validation": {k: v for k, v in ev_v.items() if k != "lignes"}},
        indent=2, ensure_ascii=False), encoding="utf-8")
    if args.ecrire:
        from densif5.configuration import entree
        p = RACINE / "config" / "materiau_peuplier.json"
        shutil.copy2(p, p.with_name(p.name + ".avant_calibration"))
        mat = json.loads(p.read_text(encoding="utf-8"))
        for nom, chemin_, _ in idf.PARAMS:
            e = entree(mat, chemin_)
            e["valeur"] = round(cal["params"][nom], 6)
            e["etiquette"] = "CAL"
            e["calibration"] = (f"{ex.dossier.name} : {cal['n_pieces']} pièces (sélection "
                                f"{config['projet']['calibration']['selection']}), ±{100 * cal['incertitude_rel'][nom]:.0f} %")
        p.write_text(json.dumps(mat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        ex.journal(f"valeurs écrites dans {p.name} (ancienne version : {p.name}.avant_calibration)")
    fig = figures.validation(ev_c, ev_v, ex.dossier)
    rapports.rapport_calibration(cal, diag, ev_c, ev_v, config, fig, ex.dossier / "RAPPORT_CALIBRATION.md", args.ecrire)
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_CALIBRATION.md'}")


AIDE_COMMANDES = """commandes (détail : LISEZMOI.md ; modèles de fichiers dans config/) :

  prévoir
    simuler     courbe prévue pour des pièces libres (données initiales seules)
                  python main.py simuler -f mes_cas.json        modèle : config/exemple_simulation.json
    cycles      protocoles libres : paliers, maintiens intermédiaires, décharges, recharges
                  python main.py cycles -f mes_paliers.json     modèle : config/exemple_cycles.json
                  étapes : charge {taux, vitesse_mm_min} | maintien {duree_s} | decharge {force_N}
                           maintien_force {duree_s} | sortie {delai_s}   (taux = taux cumulé visé)
    aveugle     prédiction scellée d'essais à venir (avec intervalles à 95 %)
                  python main.py aveugle -f plan.json           modèle : config/exemple_plan_aveugle.json
    comparer    compare une prédiction à l'aveugle aux essais réalisés
                  python main.py comparer -f resultats/aveugle_<date>
    predire     prévoit tous les essais de l'Excel (calibration de référence) et les figures

  vérifier
    valider     validation croisée par planche : erreur sur des pièces jamais vues (long)
    extrapoler  tests d'extrapolation : conditions jamais vues pendant la calibration (long)
                  python main.py extrapoler [-s 1,3]
    controle    contrôles de cohérence des données

  calibrer
    calibrer    calibre les constantes sur les essais de presse de la phase A (long)
                  python main.py calibrer --ecrire              écrit les valeurs dans la configuration
                  python main.py calibrer --reprendre           reprend une calibration interrompue

  explorer
    explorer, thermique, niveau0, minimal   analyses des données et diagnostics (versions précédentes)
"""

COMMANDES = {"cycles": cmd_cycles, "aveugle": cmd_aveugle, "comparer": cmd_comparer, "extrapoler": cmd_extrapoler, "calibrer": cmd_calibrer, "valider": cmd_valider, "simuler": cmd_simuler, "minimal": cmd_minimal, "predire": cmd_predire, "controle": cmd_controle, "explorer": cmd_explorer, "thermique": cmd_thermique, "niveau0": cmd_niveau0}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=f"Densification du peuplier — modèle 1D v{VERSION}",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=AIDE_COMMANDES)
    p.add_argument("commande", nargs="?", choices=sorted(COMMANDES), help="voir la liste ci-dessous")
    p.add_argument("--raideur", type=float, default=None, help="raideur de la presse (kN/mm), remplace config")
    p.add_argument("--methode", choices=["courbes", "indicateurs", "maintien"], default="courbes",
                   help="calibrer : sur les courbes complètes (E3, défaut), sur E_app et σ_plateau (E2b) "
                        "ou la viscosité sur les maintiens (E4)")
    p.add_argument("--ecrire", action="store_true", help="calibrer : écrit les valeurs dans la configuration")
    p.add_argument("--reprendre", action="store_true",
                   help="calibrer : repart des meilleurs paramètres d'une calibration interrompue (resultats/calibration_en_cours.json)")
    p.add_argument("-f", "--fichier", default=None, help="simuler / aveugle / cycles : fichier JSON de données initiales (défaut : config/exemple_simulation.json, "
                        "config/exemple_cycles.json) ; "
                        "comparer : dossier d'une prédiction à l'aveugle")
    p.add_argument("-s", "--selection", default=None, help="sélection de config ou codes séparés par des virgules")
    args = p.parse_args(argv)
    if args.commande is None:          # « python main.py » seul : affiche l'aide et la liste des commandes
        p.print_help()
        return
    try:
        config = charger_tout()
        ex = Execution(args.commande, chemin_projet(config["projet"], "resultats"), argv)
        try:
            COMMANDES[args.commande](config, args, ex)
        finally:
            ex.fermer()
    except ErreurConfiguration as err:
        print(f"ERREUR de configuration : {err}", file=sys.stderr)
        return 2
    except Exception as err:  # message lisible, détail dans la trace
        print(f"ERREUR : {type(err).__name__} : {err}", file=sys.stderr)
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
