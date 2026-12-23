"""densif6 — modèle 1D physique de la densification du peuplier (v6). Point d'entrée unique.

    python main.py                 liste des commandes
    python main.py controle        lit les données, vérifie la configuration (sources, étiquettes)
    python main.py simuler -s D8a.2            simule une pièce (code) ; -s phase_A, -s mini, -s "C1a.1,B5a.2"
    python main.py simuler -f config/exemple_simulation.json   pièce décrite par ses conditions initiales
    python main.py niveau0         toutes les pièces de la phase A avec les valeurs de la LITTÉRATURE (aucun ajustement)
    python main.py calibrer [--ecrire]         calibration des 6 constantes, ensemble, sur toute la phase A
    python main.py valider         validation croisée (3 plis + autres phases + autres vitesses), comparaison au v5
    python main.py tout            TOUTES les figures (comme le v5), constantes actuelles, sans calibration ni
                                   validation : une figure par pièce, essais entiers, v6 contre v5, épaisseur en
                                   plage, tableau par pièce, RAPPORT.md (quelques minutes) ; -s pour une sélection
    python main.py identifiabilite ce que les essais fixent vraiment (sensibilités, corrélations)
    python main.py convergence     nombre de couches et pas de temps
    python main.py extrapoler      transférabilité : conditions jamais vues (densité, température, humidité)
    python main.py dimensions      la même pièce à plusieurs tailles (indépendance aux dimensions)
    python main.py ablation        retirer UNE brique du modèle à la fois : l'effet de chacune (environ 1 min) ;
                                   --recalibrer : le reste peut-il la remplacer ? (long) ; --extrapoler : et dans des
                                   conditions jamais vues ? (très long) ; -s "sechage,collage" : quelques briques ;
                                   -s "profil+migration" : ces briques retirées ensemble ;
                                   -f DOSSIER : reprend un calcul interrompu ou ajoute un niveau

Chaque commande écrit dans resultats/<date>_<commande>/ (journal.txt, rapports, figures).
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

from densif6 import VERSION
from densif6.configuration import (RACINE, ErreurConfiguration, charger_tout, chemin_projet, entree, est_fige,
                                   parcourir)


class Execution:
    def __init__(self, nom: str):
        self.dossier = RACINE / "resultats" / (dt.datetime.now().strftime("%Y-%m-%d_%H%M%S") + "_" + nom)
        self.dossier.mkdir(parents=True, exist_ok=True)
        self._f = open(self.dossier / "journal.txt", "w", encoding="utf-8")
        self.t0 = time.time()
        self.journal(f"densif6 {VERSION} — {nom} — {dt.datetime.now():%d/%m/%Y %H:%M}")

    def journal(self, *a):
        txt = " ".join(str(x) for x in a)
        print(txt, flush=True)
        self._f.write(txt + "\n")
        self._f.flush()

    def fermer(self):
        self.journal(f"terminé en {(time.time() - self.t0) / 60:.1f} min ; résultats : {self.dossier}")
        self._f.close()


def _essais(config, ex):
    from densif6.donnees.chargement import charger_essais
    return charger_essais(config, ex.journal)


def _selection(config, essais, texte):
    from densif6.donnees.chargement import selectionner
    if not texte:
        texte = "phase_A"
    sel = config["projet"]["selections"]
    if texte in sel:
        L = selectionner(essais, sel[texte])
    else:
        codes = {c.strip() for c in texte.split(",")}
        L = [e for e in essais if e.code in codes]
    return [e for e in L if e.utilisable]


def valeurs_initiales(config) -> dict:
    """Valeurs de la littérature (ou estimations a priori) des constantes calibrées : « valeur_initiale »."""
    out = {}
    for ch, e in parcourir(config["materiau"]):
        if "valeur_initiale" in e and e.get("etiquette") == "CAL" and not e.get("inactive"):
            out[ch] = e["valeur_initiale"]
    return out


# ------------------------------------------------------------------------------------------------------------
def cmd_controle(config, args, ex):
    E = _essais(config, ex)
    U = [e for e in E if e.utilisable]
    ex.journal(f"\n{len(U)} pièces utilisables sur {len(E)}")
    ex.journal("\nHumidité initiale par pièce (v6 : valeur de CHAQUE pièce) :")
    for e in sorted(U, key=lambda e: (e.phase, e.H, e.code)):
        ex.journal(f"  {e.etiquette()} — ρ0 {e.rho0:.0f} kg/m³ — M0 : {e.M0_source}")
    ex.journal("\nConstantes du matériau :")
    n = {}
    for ch, e in parcourir(config["materiau"]):
        et = e.get("etiquette", "?")
        cle = "inactives (options)" if e.get("inactive") else et
        n[cle] = n.get(cle, 0) + 1
        if et not in ("LIT", "DER", "PROP", "HYP", "MES", "CAL"):
            ex.journal(f"  ⚠ étiquette inconnue : {ch}")
        if et in ("LIT", "CAL") and not e.get("source"):
            ex.journal(f"  ⚠ source manquante : {ch}")
    ex.journal("  " + ", ".join(f"{k} : {v}" for k, v in sorted(n.items())))
    cal = [p for et in config["projet"]["calibration"]["etapes"] for p in et["parametres"]]
    ex.journal(f"  constantes calibrées : {len(cal)} ({', '.join(c.split('.')[-1] for c in cal)})")
    from densif6.physique._jit import NUMBA
    ex.journal(f"\nNumba : {'oui (calcul rapide)' if NUMBA else 'NON — pip install numba (calculs ≈ 50 fois plus lents)'}")


def cmd_simuler(config, args, ex):
    from densif6.analyse import evaluation as ev
    from densif6.analyse import figures as fg
    if args.fichier:
        from densif6.resolution.libre import essais_libres
        L = essais_libres(Path(args.fichier), config)
        for e, segs in L:
            from densif6.resolution import simulation as sim
            r = sim.simuler(e, config, segments=segs)
            o = r.ouverture(e.aire0_mm2) if any(s["type"] == "sortie" for s in r.segments) else None
            eps, s = r.charge
            ex.journal(f"\n{e.etiquette()}")
            from densif6.analyse import intervalles as iv
            I = iv.lire(RACINE / "config" / "intervalles.json")
            for q in (0.02, 0.1, 0.2, 0.3, 0.4, 0.5):
                if q < eps[-1]:
                    sq = np.interp(q, eps, s)
                    ex.journal(f"  ε = {q:.2f} : σ = {sq:.2f} MPa")
            if o:
                if I:
                    lo, hi = iv.plage_epaisseur(I, o["e_apres_mm"], float(e.M0_pct))
                    ex.journal(f"  épaisseur après sortie : {lo:.2f} – {hi:.2f} mm (prévue {o['e_apres_mm']:.2f} ± 0.25 ; "
                               f"e0 = {e.e0_mm:.2f} mm)")
                else:
                    ex.journal(f"  épaisseur après sortie : {o['e_apres_mm']:.2f} mm (e0 = {e.e0_mm:.2f} mm)")
            fg.profils([(e, r)], ex.dossier, f"profils_{e.code}.png")
        return
    E = _essais(config, ex)
    S = _selection(config, E, args.selection or "mini")
    L = ev.evaluer(S, config, garder=True)
    for o in L:
        ex.journal(f"\n{o['conditions']} ({o['code']})")
        ex.journal(f"  courbe : RMS log10 {o['rms_log']:.3f}, biais {o['biais_log']:+.3f}")
        if "maintien_rms" in o:
            ex.journal(f"  maintien : RMS sur r {o['maintien_rms']:.3f}")
        if o.get("ecart_mm") is not None:
            ex.journal(f"  épaisseur après sortie : prévue {o['e_apres_prevu_mm']:.2f} mm, mesurée "
                       f"{o['e_apres_mesure_mm']:.2f} mm")
    par = {e.code: e for e in E}
    fg.courbes(L, {}, par, config["projet"], ex.dossier, "courbes.png")
    fg.profils([(par[o["code"]], o["resultat"]) for o in L], ex.dossier)


def cmd_niveau0(config, args, ex):
    """Toutes les pièces de la phase A avec les valeurs a priori (littérature) des constantes calibrées."""
    from densif6.analyse import evaluation as ev
    from densif6.resolution.simulation import config_avec
    v0 = valeurs_initiales(config)
    cfg = config_avec(config, v0)
    ex.journal("Valeurs a priori : " + ", ".join(f"{k.split('.')[-1]} = {v:g}" for k, v in v0.items()))
    E = _essais(config, ex)
    A = [e for e in E if e.utilisable and e.phase == "A" and e.v_mm_min == 20.0]
    L = ev.evaluer(A, cfg)
    s = ev.synthese(L)
    ex.journal(json.dumps({k: v for k, v in s.items() if k != "forme"}, indent=1, ensure_ascii=False))


def _ecrire_params(config, params: dict, info: str, ex):
    """Écrit les constantes calibrées dans config/materiau_v6.json (copie de l'ancien fichier gardée)."""
    p = RACINE / "config" / "materiau_v6.json"
    shutil.copy(p, p.with_suffix(".json.avant_calibration"))
    mat = json.loads(p.read_text(encoding="utf-8"))
    for ch, v in params.items():
        e = entree(mat, ch)
        if "valeur_initiale" not in e:
            e["valeur_initiale"] = e["valeur"]
        e["valeur"] = float(v)
        e["calibration"] = info
    p.write_text(json.dumps(mat, indent=2, ensure_ascii=False), encoding="utf-8")
    ex.journal(f"constantes écrites dans {p.name} (ancien fichier : {p.name}.avant_calibration)")


def cmd_calibrer(config, args, ex):
    from densif6.calibration import identification as idf
    E = _essais(config, ex)
    A = [e for e in E if e.utilisable and e.phase == "A" and e.v_mm_min == 20.0]
    ex.journal(f"calibration sur les {len(A)} pièces de la phase A (20 mm/min)")
    R = idf.calibrer(A, config, ex.journal)
    (ex.dossier / "calibration.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float),
                                                 encoding="utf-8")
    ex.journal("\n" + "\n".join(f"  {k} = {v:.5g}" for k, v in R["params"].items()))
    if args.ecrire:
        _ecrire_params(config, R["params"], f"phase A ({len(A)} pièces), {dt.date.today():%d/%m/%Y}", ex)


def cmd_valider(config, args, ex):
    from densif6.analyse import comparaison as cp
    from densif6.analyse import evaluation as ev
    from densif6.analyse import figures as fg
    from densif6.analyse import plancher as pc
    from densif6.avancement import Avancement
    from densif6.calibration import identification as idf
    from densif6.calibration import plis as pl
    from densif6.resolution.simulation import config_avec
    E = _essais(config, ex)
    par = {e.code: e for e in E}
    plis = pl.plis_replicats(E)
    av = Avancement(len(plis), "validation croisée, plis", ex.journal)
    res = []
    for nom, cal, test in plis:
        ex.journal(f"\npli « {nom} » : calibration sur {len(cal)} pièces, test sur {len(test)}")
        R = idf.calibrer(cal, config, ex.journal)
        cfg = config_avec(config, R["params"])
        L = ev.evaluer(test, cfg)
        for o in L:
            o["pli"] = nom
            o["M0"] = par[o["code"]].M0_pct
        s = ev.synthese(L)
        ex.journal(f"  test : courbe {s['courbe_rms_log']:.4f}, maintiens {s['maintien_rms']:.4f}, "
                   f"e_après {s['e_apres_rms_mm']:.2f} mm")
        res.append({"pli": nom, "params": R["params"], "etapes": R["etapes"], "lignes": L, "synthese": s})
        av.pas(nom)
    # autres vitesses : modèle calibré sur toute la phase A (dernier pli « autres phases »)
    cfgA = config_avec(config, res[-1]["params"]) if res[-1]["pli"] == "autres phases" else config
    V = pl.autres_vitesses(E)
    LV = ev.evaluer(V, cfgA) if V else []
    # synthèses
    LA = [o for r in res if r["pli"].startswith("réplicat") for o in r["lignes"]]
    LO = [o for r in res if r["pli"] == "autres phases" for o in r["lignes"]]
    s6 = ev.synthese(LA)
    v5 = cp.charger_v5()
    l5 = cp.lignes_v5([o["code"] for o in LA], par)
    s5 = ev.synthese(l5) if l5 else None
    plan = pc.planchers(E, config["projet"])
    # stabilité des constantes entre plis
    noms = list(res[0]["params"])
    stab = {n: [r["params"][n] for r in res if r["pli"].startswith("réplicat")] for n in noms}
    # rapport
    T = [f"# Validation croisée du v6 ({VERSION}) — {dt.datetime.now():%d/%m/%Y %H:%M}", "",
         "Chaque pièce de la phase A est prévue par un modèle calibré SANS sa planche (3 plis, découpage identique au "
         "v5), depuis ses seules conditions initiales. v5 : prédictions E14 de chaque pli (même découpage). "
         "Plancher : pièce prévue par la moyenne des pièces des autres planches de sa condition, sans modèle.", "",
         f"## Erreurs de prédiction ({len(LA)} pièces de la phase A)", "", cp.tableau(s6, s5, plan), "",
         f"Épaisseur après sortie, dispersion entre planches (définition du v5) : {plan['e_apres_dispersion_mm']:.2f} mm.",
         "", "## Critères de forme", "", cp.tableau_forme(s6.get("forme"), s5.get("forme") if s5 else None), "",
         "## Constantes calibrées : valeur dans chaque pli (stabilité = argument contre le surajustement)", "",
         "| Constante | " + " | ".join(r["pli"] for r in res if r["pli"].startswith("réplicat")) + " | écart relatif |",
         "|---|" + "---|" * (len(stab[noms[0]]) + 1)]
    for n in noms:
        v = np.array(stab[n])
        T.append(f"| {n} | " + " | ".join(f"{x:.4g}" for x in v) + f" | {100 * (v.max() - v.min()) / v.mean():.0f} % |")
    T += ["", f"Nombre de constantes calibrées : v6 {len(noms)} ; v5 (E14) 18 (11 sur les courbes, λ, M_c, φ, τ, β, p, q).",
          "", "## Par condition (v6)", "", "| Condition | n | biais log10 σ | RMS log10 σ | RMS maintien | biais e_après (mm) |",
          "|---|---|---|---|---|---|"]
    from collections import defaultdict
    G = defaultdict(list)
    for o in LA:
        G[(o["H"], o["T"], o["t_maintien_min"])].append(o)
    for g, v in sorted(G.items()):
        mr = [o["maintien_rms"] for o in v if "maintien_rms" in o]
        T.append(f"| {g[0]} · {g[1]:.0f} °C · maintien {g[2]:g} min | {len(v)} | {np.mean([o['biais_log'] for o in v]):+.3f} | "
                 f"{ev.rms([o['rms_log'] for o in v]):.3f} | {(np.mean(mr) if mr else float('nan')):.3f} | "
                 f"{np.mean([o['ecart_mm'] for o in v if o.get('ecart_mm') is not None]):+.2f} |")
    if LO:
        so = ev.synthese(LO)
        T += ["", f"## Autres phases ({len(LO)} pièces, calibré sur toute la phase A)", "",
              f"courbe {so['courbe_rms_log']:.3f} (biais {so['courbe_biais_log']:+.3f}), maintiens {so['maintien_rms']:.3f}, "
              f"e_après {so['e_apres_rms_mm']:.2f} mm (biais {so['e_apres_biais_mm']:+.2f} mm)"]
    if LV:
        sv = ev.synthese(LV)
        T += ["", f"## Autres vitesses ({len(LV)} pièces à 2 et 200 mm/min, jamais vues en calibration)", "",
              f"courbe {sv['courbe_rms_log']:.3f} (biais {sv['courbe_biais_log']:+.3f}), e_après {sv['e_apres_rms_mm']:.2f} mm",
              "", "| Pièce | vitesse | RMS log10 σ | biais | e_après prévu / mesuré (mm) |", "|---|---|---|---|---|"]
        for o in LV:
            e = par[o["code"]]
            T.append(f"| {o['conditions']} ({o['code']}) | {e.v_mm_min:g} | {o['rms_log']:.3f} | {o['biais_log']:+.3f} | "
                     f"{o['e_apres_prevu_mm']:.2f} / {o['e_apres_mesure_mm'] or float('nan'):.2f} |")
    (ex.dossier / "RAPPORT_VALIDATION_V6.md").write_text("\n".join(T), encoding="utf-8")
    # figures
    f = [fg.barres(s6, s5, plan, ex.dossier), fg.courbes(LA, v5, par, config["projet"], ex.dossier),
         fg.maintiens(LA, v5, ex.dossier), fg.epaisseurs(LA, v5, ex.dossier), fg.ouverture(LA, par, ex.dossier)]
    choix, vus = [], set()
    for e in sorted([par[o["code"]] for o in LA], key=lambda e: (e.H, e.T_plateaux_C, e.t_maintien_min)):
        if (e.H, e.T_plateaux_C) not in vus:
            vus.add((e.H, e.T_plateaux_C))
            choix.append(e)
    from densif6.resolution import simulation as sim
    f.append(fg.profils([(e, sim.simuler(e, cfgA)) for e in choix], ex.dossier))
    # sauvegarde
    def propre(o):
        return {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in o.items() if k != "resultat"}
    (ex.dossier / "validation.json").write_text(json.dumps(
        {"version": VERSION, "plis": [{**{k: v for k, v in r.items() if k != "lignes"}, "lignes": [propre(o) for o in r["lignes"]]}
                                      for r in res],
         "autres_vitesses": [propre(o) for o in LV], "synthese_v6": s6, "synthese_v5": s5, "plancher": plan},
        indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    ex.journal("\n" + cp.tableau(s6, s5, plan))
    ex.journal(f"\nRapport : {ex.dossier / 'RAPPORT_VALIDATION_V6.md'} ; figures : " + ", ".join(p.name for p in f))


def cmd_identifiabilite(config, args, ex):
    from densif6.calibration import identifiabilite as ide
    E = _essais(config, ex)
    A = [e for e in E if e.utilisable and e.phase == "A" and e.v_mm_min == 20.0]
    noms = [p for et in config["projet"]["calibration"]["etapes"] for p in et["parametres"]
            if not est_fige(config["materiau"], p)]
    R = ide.analyser(A, config, noms, journal=ex.journal)
    txt = ide.rapport(R)
    (ex.dossier / "IDENTIFIABILITE.md").write_text(txt, encoding="utf-8")
    ex.journal("\n" + txt)


def cmd_convergence(config, args, ex):
    from densif6.resolution import simulation as sim
    E = _essais(config, ex)
    S = _selection(config, E, args.selection or "mini")
    ex.journal("écart à un calcul de référence (80 couches, incrément de course 0.05 % de e0)")
    for e in S:
        ref = sim.simuler(e, config, n=80, dt_charge=0.0005 * e.e0_mm / (e.v_mm_min / 60))
        er, sr = ref.charge
        for n in (10, 20, 40):
            t0 = time.time()
            r = sim.simuler(e, config, n=n)
            ep, sp = r.charge
            g = np.linspace(0.005, min(ep[-1], er[-1]) - 1e-3, 40)
            d = np.sqrt(np.mean(np.log10(np.interp(g, ep, sp) / np.interp(g, er, sr)) ** 2))
            ex.journal(f"  {e.code} N = {n:3d} : courbe {d:.4f} log10, e_après {r.epaisseur_apres_mm - ref.epaisseur_apres_mm:+.3f} mm "
                       f"({time.time() - t0:.2f} s)")


def cmd_extrapoler(config, args, ex):
    """Transférabilité : calibrer sur une partie des conditions, prédire des conditions JAMAIS vues."""
    from densif6.analyse import evaluation as ev
    from densif6.calibration import identification as idf
    from densif6.resolution.simulation import config_avec
    E = _essais(config, ex)
    A = [e for e in E if e.utilisable and e.phase == "A" and e.v_mm_min == 20.0]
    med = float(np.median([e.rho0 for e in A]))
    tests = [("densités hautes (calibré sur ρ0 < médiane)", lambda e: e.rho0 < med),
             ("densités basses (calibré sur ρ0 ≥ médiane)", lambda e: e.rho0 >= med),
             ("plateaux 170 °C (calibré à 130 °C)", lambda e: e.T_plateaux_C == 130.0),
             ("plateaux 130 °C (calibré à 170 °C)", lambda e: e.T_plateaux_C == 170.0),
             ("humide H2 (calibré sur H0 + H1)", lambda e: e.H in ("H0", "H1")),
             ("secs H0 + H1 (calibré sur H2)", lambda e: e.H == "H2"),
             ("froides H0 (calibré sur H1 + H2, pièces à 95 °C)", lambda e: e.H in ("H1", "H2"))]
    if args.selection:
        tests = [t for t in tests if args.selection in t[0]]
    T = [f"# Tests d'extrapolation du v6 ({VERSION})", "",
         "Calibration sur une partie des conditions, prédiction des conditions jamais vues. Référence : validation "
         "croisée (nouvelles planches, conditions vues).", "",
         "| Condition prédite sans l'avoir vue | n | courbe RMS log10 | biais | maintiens | e_après (mm) | constantes en butée |",
         "|---|---|---|---|---|---|---|"]
    for nom, cal_f in tests:
        cal = [e for e in A if cal_f(e)]
        test = [e for e in A if not cal_f(e)]
        ex.journal(f"\n{nom} : calibration sur {len(cal)} pièces, test sur {len(test)}")
        R = idf.calibrer(cal, config, ex.journal)
        s = ev.synthese(ev.evaluer(test, config_avec(config, R["params"])))
        bute = sorted({b.split(".")[-1] for h in R["etapes"] for b in h.get("en_butee", [])})
        ligne = (f"| {nom} | {len(test)} | {s['courbe_rms_log']:.3f} | {s['courbe_biais_log']:+.3f} | "
                 f"{s['maintien_rms']:.3f} | {s['e_apres_rms_mm']:.2f} | {', '.join(bute) or '—'} |")
        T.append(ligne)
        ex.journal(ligne)
        (ex.dossier / "EXTRAPOLATION.md").write_text("\n".join(T), encoding="utf-8")


def cmd_externe(config, args, ex):
    """Validation externe : prédire, sans rien ajuster, des mesures publiées sur d'autres peupliers (≈ 20 s)."""
    from densif6.analyse import externe, figures as fg
    o = externe.comparer(config)
    t = f"# Validation externe du v6 ({VERSION})\n\nConstantes calibrées sur nos essais, rien n'est ajusté ici.\n\n" + externe.rapport(o)
    (ex.dossier / "EXTERNE.md").write_text(t, encoding="utf-8")
    fg.externe(o, ex.dossier)
    ex.journal(t)


def cmd_dimensions(config, args, ex):
    """Indépendance aux dimensions : la même pièce à plusieurs tailles (aucune constante ne dépend de la taille ;
    les dimensions n'entrent que par la conduction (e0) et la sortie de la vapeur (L, W)). Vérifie aussi que le
    résultat est convergé en maillage à chaque taille."""
    import copy as _c
    from densif6.resolution import simulation as sim
    E = _essais(config, ex)
    S = _selection(config, E, args.selection or "mini")
    T = [f"# Pièces virtuelles de tailles différentes ({VERSION})", "",
         "| Pièce (conditions) | e0 × L × W (mm) | σ(ε = 0.1) | σ(ε = 0.3) | σ(ε = 0.5) | e_après / e0 | écart 20/60 couches (log10) |",
         "|---|---|---|---|---|---|---|"]
    for e in S:
        for fe, fl in ((0.5, 1.0), (1.0, 1.0), (1.5, 1.0), (2.0, 1.0), (1.0, 0.5), (1.0, 2.0)):
            v = _c.copy(e)
            v.e0_mm, v.L0_mm, v.W0_mm = e.e0_mm * fe, e.L0_mm * fl, e.W0_mm * fl
            v.code = f"{e.code}_x{fe:g}_{fl:g}"
            r = sim.simuler(v, config)
            r2 = sim.simuler(v, config, n=60)
            ep, sp = r.charge
            e2, s2 = r2.charge
            g = np.linspace(0.005, min(ep[-1], e2[-1]) - 1e-3, 40)
            d = np.sqrt(np.mean(np.log10(np.interp(g, ep, sp) / np.interp(g, e2, s2)) ** 2))
            L = (f"| {e.etiquette(avec_code=False)} ({e.code}) | {v.e0_mm:.1f} × {v.L0_mm:.0f} × {v.W0_mm:.0f} | "
                 f"{np.interp(0.1, ep, sp):.2f} | {np.interp(0.3, ep, sp):.2f} | {np.interp(0.5, ep, sp):.2f} | "
                 f"{r.epaisseur_apres_mm / v.e0_mm:.3f} | {d:.3f} |")
            T.append(L)
            ex.journal(L)
    (ex.dossier / "DIMENSIONS.md").write_text("\n".join(T), encoding="utf-8")


def cmd_intervalles(config, args, ex):
    """Épaisseur après sortie en plage (prévue ± 0.25 mm) et sa couverture, depuis la dernière validation croisée."""
    from densif6.analyse import figures as fg
    from densif6.analyse import intervalles as iv
    racine = RACINE / "resultats"
    if args.fichier:
        dv = Path(args.fichier)
    else:
        cands = sorted(d for d in racine.glob("*_valider*") if (d / "validation.json").exists())
        if not cands:
            ex.journal("Aucune validation croisée trouvée : lancer d'abord  python main.py valider")
            return
        dv = cands[-1]
    V = json.loads((dv / "validation.json").read_text(encoding="utf-8"))
    E = _essais(config, ex)
    par = {e.code: e for e in E}
    I = iv.construire(V, par, config["projet"], source=dv.name)
    iv.ecrire(I, RACINE / "config" / "intervalles.json")
    texte = iv.rapport(I)
    (ex.dossier / "INTERVALLES.md").write_text(texte, encoding="utf-8")
    ex.journal(texte)
    LA = [o for p in V["plis"][:3] for o in p["lignes"]]
    lots = [("phase A", LA)]
    if len(V["plis"]) > 3:
        lots.append(("autres planches", V["plis"][3]["lignes"]))
    if V.get("autres_vitesses"):
        lots.append(("autres vitesses", V["autres_vitesses"]))
    fg.epaisseur_intervalles(lots, I, par, ex.dossier)
    ex.journal(f"plage d'épaisseur écrite dans config/intervalles.json ; figure dans {ex.dossier}")


def cmd_tout(config, args, ex):
    """Toutes les figures du modèle en un seul dossier, comme le v5 : chaque pièce simulée avec les constantes
    ACTUELLES (config/materiau_v6.json), sans calibration ni validation croisée (≈ 2–5 min). -s : sélection
    (défaut : toutes les pièces utilisables)."""
    from densif6.analyse import comparaison as cp
    from densif6.analyse import evaluation as ev
    from densif6.analyse import figures as fg
    from densif6.analyse import intervalles as iv
    from densif6.analyse import plancher as pc
    from densif6.analyse import rapport_complet as rc
    from densif6.avancement import Avancement
    from densif6.resolution import simulation as sim
    from densif6.configuration import parcourir
    E = _essais(config, ex)
    par = {e.code: e for e in E}
    pieces = _selection(config, E, args.selection) if args.selection else [e for e in E if e.utilisable]
    ex.journal(f"\n{len(pieces)} pièces simulées avec les constantes actuelles (aucune calibration)")
    av = Avancement(len(pieces), "simulation des pièces", ex.journal)
    L = ev.evaluer(pieces, config, avancement=av)
    for o in L:
        o["M0"] = par[o["code"]].M0_pct
        e = par[o["code"]]
        o["pli"] = ("autres vitesses" if e.v_mm_min != 20.0 else "phase A" if e.phase == "A" else "autres planches")
    lots = [(n, [o for o in L if o["pli"] == n]) for n in ("phase A", "autres planches", "autres vitesses")]
    lots = [(n, v) for n, v in lots if v]
    LA = dict(lots).get("phase A", [])
    LV = dict(lots).get("autres vitesses", [])
    v5 = cp.charger_v5()
    I = iv.lire(RACINE / "config" / "intervalles.json") or {
        "epaisseur_mm": {"demi_largeur": float(config["projet"].get("intervalles", {}).get("epaisseur_demi_largeur_mm", 0.25))}}
    d = I["epaisseur_mm"]["demi_largeur"]
    ref = LA or L
    s6 = ev.synthese(ref)
    l5 = cp.lignes_v5([o["code"] for o in ref], par)
    s5 = ev.synthese(l5) if l5 else None
    plan = pc.planchers(E, config["projet"])
    t = "constantes actuelles"
    ex.journal("\nFigures d'ensemble")
    F = [fg.barres(s6, s5, plan, ex.dossier),
         fg.courbes(ref, v5, par, config["projet"], ex.dossier, nom="01_courbes.png",
                    titre=f"Chargement : mesuré, v5 et v6 ({t})"),
         fg.maintiens(ref, v5, ex.dossier, nom="02_maintiens.png", titre=f"Maintiens (5 et 10 min) : mesuré, v5 et v6 ({t})"),
         fg.epaisseurs(ref, v5, ex.dossier, titre=f"Épaisseur 10 s après la sortie de presse\n(v6 : {t})"),
         fg.ouverture(ref, par, ex.dossier)]
    choix, vus = [], set()
    for e in sorted([par[o["code"]] for o in ref], key=lambda e: (e.T_plateaux_C, e.H, abs(e.t_maintien_min - 5))):
        if (e.H, e.T_plateaux_C) not in vus and e.e_apres_mm:
            vus.add((e.H, e.T_plateaux_C))
            choix.append((e, sim.simuler(e, config)))
    F.append(fg.profils(choix, ex.dossier))
    F.append(rc.courbes_debut(ref, v5, par, config["projet"], ex.dossier))
    F.append(fg.epaisseur_intervalles(lots, I, par, ex.dossier, nom="07_epaisseur_plage.png",
                                      titre=f"Épaisseur après sortie : plage prévue ± {d:g} mm ({t})"))
    F.append(rc.courbes_par_planche(ref, par, config["projet"], ex.dossier))
    F.append(rc.courbes_moyennes_v5_v6(ref, v5, par, config["projet"], ex.dossier))
    F.append(rc.essais_entiers(choix, ex.dossier))
    f11 = rc.autres_vitesses(LV, par, config["projet"], ex.dossier)
    if f11:
        F.append(f11)
    ex.journal("Une figure par pièce")
    n_fig = 0
    for o in L:
        if "eps" in o:
            rc.figure_piece(o, par[o["code"]], v5, I, config["projet"], ex.dossier)
            n_fig += 1
    n_csv = rc.tableau_pieces(lots, par, v5, I, ex.dossier / "resultats_par_piece.csv")
    # rapport
    desc = {"00": "écarts v6 / v5 / plancher (phase A)", "01": "courbes de charge, chaque pièce", "02": "maintiens r(t)",
            "03": "épaisseur après sortie prévue contre mesurée",
            "04": "ouverture : épaisseur reprise pendant la remontée et le suivi",
            "05": "profils de T, M et densité en fin de charge", "06": "début de courbe (élastique et coude)",
            "07": f"épaisseur en plage ± {d:g} mm", "08": "courbes moyennes par planche",
            "09": "moyenne de chaque condition : mesure, v5, v6", "10": "essais entiers, force et épaisseur",
            "11": "autres vitesses"}
    figs = sorted(p.name for p in ex.dossier.glob("[0-9][0-9]_*.png"))
    T = [f"# Figures du modèle v6 ({VERSION}) — {dt.datetime.now():%d/%m/%Y %H:%M}", "",
         "Chaque pièce est simulée depuis ses seules conditions initiales avec les constantes ACTUELLES de "
         "`config/materiau_v6.json` (aucune calibration ici). Ces constantes ont été calibrées sur la phase A : pour la "
         "phase A, les écarts ci-dessous sont donc des écarts d'ajustement, pas de prédiction. Les erreurs de "
         "prédiction (pièces jamais vues) sont celles de `python main.py valider`. v5 : prédictions E14 (validation "
         "croisée).", "", "## Contenu du dossier", "",
         f"- `pieces/` : {n_fig} figures, une par pièce (courbe, maintien, épaisseur en plage ; mesuré, v5, v6)",
         f"- `resultats_par_piece.csv` : {n_csv} pièces, une ligne chacune (séparateur ;, décimales en point)"]
    T += [f"- `{f}` : {desc.get(f[:2], '')}" for f in figs]
    T += ["", "## Écarts par lot (v6, constantes actuelles)", "",
          "| Lot | n | courbe RMS log10 σ | biais | maintiens RMS r | e_après RMS (mm) | e_après dans la plage |",
          "|---|---|---|---|---|---|---|"]
    for n, v in lots:
        s = ev.synthese(v)
        r = [abs(o["e_apres_mesure_mm"] - o["e_apres_prevu_mm"]) for o in v if o.get("ecart_mm") is not None]
        T.append(f"| {n} | {len(v)} | {s['courbe_rms_log']:.3f} | {s['courbe_biais_log']:+.3f} | {s['maintien_rms']:.3f} | "
                 f"{s['e_apres_rms_mm']:.2f} | {100 * np.mean([x <= d for x in r]) if r else float('nan'):.0f} % |")
    T += ["", "## Phase A : v6 (constantes actuelles), v5 (validation croisée), plancher", "", cp.tableau(s6, s5, plan),
          "", "## Critères de forme (phase A)", "", cp.tableau_forme(s6.get("forme"), s5.get("forme") if s5 else None),
          "", "## Par condition (phase A, v6)", "",
          "| Condition | n | biais log10 σ | RMS log10 σ | RMS maintien | biais e_après (mm) |", "|---|---|---|---|---|---|"]
    from collections import defaultdict
    G = defaultdict(list)
    for o in ref:
        G[(o["H"], o["T"], o["t_maintien_min"])].append(o)
    for g, v in sorted(G.items()):
        mr = [o["maintien_rms"] for o in v if "maintien_rms" in o]
        ea = [o["ecart_mm"] for o in v if o.get("ecart_mm") is not None]
        T.append(f"| {g[0]} · {g[1]:.0f} °C · maintien {g[2]:g} min | {len(v)} | {np.mean([o['biais_log'] for o in v]):+.3f} | "
                 f"{ev.rms([o['rms_log'] for o in v]):.3f} | {(np.mean(mr) if mr else float('nan')):.3f} | "
                 f"{(np.mean(ea) if ea else float('nan')):+.2f} |")
    T += ["", "## Constantes utilisées (étiquette CAL)", "", "| Constante | Valeur |", "|---|---|"]
    for ch, e in parcourir(config["materiau"]):
        if e.get("etiquette") == "CAL" and not e.get("inactive"):
            T.append(f"| {ch} | {e['valeur']:.4g} |")
    texte = "\n".join(T).replace("(pièces jamais vues)", "(phase A)").replace("| nan |", "| — |").replace("| nan % |", "| — |")
    (ex.dossier / "RAPPORT.md").write_text(texte, encoding="utf-8")
    ex.journal(f"\n{n_fig} figures par pièce dans pieces/, {len(figs)} figures d'ensemble, "
               f"resultats_par_piece.csv ({n_csv} pièces) ; rapport : {ex.dossier / 'RAPPORT.md'}")


def cmd_ablation(config, args, ex):
    """Retirer une brique, garder le reste (analyse/ablation.py)."""
    from densif6.analyse import ablation as ab
    noms = [b[0] for b in ab.BRIQUES]
    choix = [x.strip() for x in args.selection.split(",")] if args.selection else None
    inconnues = {k for x in choix or [] for k in x.split("+")} - set(noms)
    if inconnues:
        raise ErreurConfiguration(f"brique inconnue : {', '.join(sorted(inconnues))} ; briques : {', '.join(noms)}")
    config = copy.deepcopy(config)
    n = config["projet"]["numerique"]["n_couches"] = 20      # 2 fois plus rapide ; toutes les variantes au même maillage
    E = [e for e in _essais(config, ex) if e.utilisable]
    A = [e for e in E if e.phase == "A" and e.v_mm_min == 20.0]
    planche = {e.code: e.echantillon for e in A}
    if args.fichier:                                         # repartir des résultats d'un dossier précédent
        shutil.copy2(Path(args.fichier) / "ablation.json", ex.dossier / "ablation.json")
    ex.journal(f"{len(A)} pièces, {len(choix or noms)} briques, {n} couches")
    D = ab.lancer(A, config, ex.dossier, choix, args.recalibrer or args.extrapoler, (choix or noms) if args.extrapoler else None,
                  [e for e in E if e.v_mm_min != 20.0], ex.journal)
    txt = ab.rapport(D, planche, VERSION, n)
    (ex.dossier / "ABLATION.md").write_text(txt, encoding="utf-8")
    ab.figure(D, planche, ex.dossier / "ablation.png")
    ex.journal("\n" + txt)


COMMANDES = {"ablation": cmd_ablation, "tout": cmd_tout, "intervalles": cmd_intervalles, "controle": cmd_controle, "simuler": cmd_simuler, "niveau0": cmd_niveau0, "calibrer": cmd_calibrer,
             "valider": cmd_valider, "identifiabilite": cmd_identifiabilite, "convergence": cmd_convergence,
             "extrapoler": cmd_extrapoler, "externe": cmd_externe, "dimensions": cmd_dimensions}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=f"densif6 {VERSION} — densification du peuplier, modèle 1D physique",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("commande", nargs="?", choices=sorted(COMMANDES))
    p.add_argument("-s", "--selection", default=None, help="sélection de config/projet.json ou codes séparés par des virgules")
    p.add_argument("-f", "--fichier", default=None,
                   help="simuler : fichier JSON de conditions initiales ; intervalles : dossier d'une validation ; ablation : dossier d'un calcul à reprendre")
    p.add_argument("--ecrire", action="store_true", help="calibrer : écrit les constantes dans la configuration")
    p.add_argument("--recalibrer", action="store_true", help="ablation : recalibre les constantes sans la brique")
    p.add_argument("--extrapoler", action="store_true", help="ablation : 7 tests dans des conditions jamais vues, par brique")
    p.add_argument("--humidite-echantillon", action="store_true",
                   help="variante : humidité H1/H2 = moyenne de l'échantillon (choix du v5) au lieu de la valeur de chaque pièce")
    args = p.parse_args(argv)
    if args.commande is None:
        p.print_help()
        return 0
    try:
        config = charger_tout()
        if args.humidite_echantillon:
            config["projet"]["entrees"]["humidite_par_echantillon"] = True
        ex = Execution(args.commande + ("_humidite_echantillon" if args.humidite_echantillon else ""))
        try:
            COMMANDES[args.commande](config, args, ex)
        finally:
            ex.fermer()
    except ErreurConfiguration as err:
        print(f"ERREUR de configuration : {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
