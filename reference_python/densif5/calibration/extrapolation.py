"""E10 : tests d'extrapolation — prédire une condition ENTIÈRE jamais vue pendant la calibration.

Chaque test : calibration complète (mêmes paramètres que « calibrer ») sur les pièces de la phase A qui ne sont PAS
dans la condition testée, puis prédiction de la condition testée (courbes, maintiens, épaisseur après ouverture,
critères de forme). Option « fixes » : constantes prises dans la littérature (ou mesurées) au lieu d'être calibrées
— utile quand les essais de calibration ne contiennent pas l'information (ex. l'effet de l'eau sans H2).
Point de reprise par test (une calibration dure 20 à 40 min). Plafond de 250 évaluations par test : quand les
pièces de calibration ne déterminent pas tous les paramètres (ex. H2 seul), la calibration erre dans des directions
plates sans fin ; le plafond garde le meilleur point trouvé (c'est en soi un résultat : non identifiable).
"""
from __future__ import annotations

import collections
import copy
import json
from pathlib import Path

import numpy as np

from ..analyse import forme
from ..configuration import entree
from . import courbes, maintien as MT, ouverture

# tests par défaut (projet.json → "extrapolation" les remplace)
TESTS = [
    {"nom": "plateaux 170 °C depuis 130 °C", "test": {"T_plateaux_C": [170.0]}},
    {"nom": "pièces froides H0 depuis les pièces à 95 °C", "test": {"H": ["H0"]}},
    {"nom": "humide H2 depuis H0 + H1", "test": {"H": ["H2"]}},
    {"nom": "humide H2 depuis H0 + H1, eau de la littérature", "test": {"H": ["H2"]},
     "fixes": {"k_lig": 10.0, "Tg_sec_C": 205.0, "s_r": 0.035}},
    {"nom": "sec H0 + H1 depuis H2", "test": {"H": ["H0", "H1"]}},
    {"nom": "sec H0 + H1 depuis H2, eau de la littérature", "test": {"H": ["H0", "H1"]},
     "fixes": {"k_lig": 10.0, "Tg_sec_C": 205.0, "s_r": 0.035}},
]


def _dans(e, test: dict) -> bool:
    return all(getattr(e, k) in v for k, v in test.items())


def executer(t: dict, lignes: list[dict], config: dict, dossier: Path, journal=print) -> dict:
    A = [l for l in lignes if l["essai"].phase == "A" and l["v_mm_min"] == 20 and l["essai"].courbe is not None
         and not l["essai"].exclu]
    test = [l for l in A if _dans(l["essai"], t["test"])]
    cal = [l for l in A if not _dans(l["essai"], t["test"])]
    C = copy.deepcopy(config)
    noms = list(C["projet"]["calibration_courbes"]["parametres"])
    for k, v in (t.get("fixes") or {}).items():
        entree(C["materiau"], courbes.CHEMINS[k])["valeur"] = float(v)
        noms = [n for n in noms if n != k]
    journal(f"  {t['nom']} : calibration sur {len(cal)} pièces, prédiction de {len(test)} pièces jamais vues"
            + (f" ; fixés : {t['fixes']}" if t.get("fixes") else ""))
    cle = "".join(ch for ch in t["nom"] if ch.isalnum())[:40]
    c = courbes.calibrer(cal, C, noms, journal=journal, point_de_reprise=dossier.parent / f"extrapolation_{cle}.json",
                         reprendre=True, max_evaluations=t.get("max_evaluations", 250))
    cfg = courbes._cfg_params(C, c["params"])
    ev = courbes.evaluer(test, C, c["params"])
    em = MT.evaluer(test, cfg)
    lam = ouverture.calibrer(cal, cfg)["lambda"]
    eo = ouverture.evaluer(test, cfg, lam)
    cfgi = C["projet"]["indicateurs"]
    tot, par = collections.defaultdict(list), collections.defaultdict(list)
    E = {l["code"]: l["essai"] for l in test}
    for o in ev["lignes"]:
        r = o["resultat"]
        for k, v in forme.ecarts_forme(r.eps_bois, r.sigma_MPa, o["eps_mes"], o["sig_mes"], cfgi).items():
            tot[k].append(v)
        e = E[o["code"]]
        par[f"{e.H} {e.T_plateaux_C:.0f} °C"].append((o["rms_log"], o["biais_log"]))
    return {"nom": t["nom"], "n_cal": len(cal), "n_test": len(test), "fixes": t.get("fixes") or {}, "params": c["params"],
            "courbe": ev["rms_log_moyen"], "biais": ev["biais_log_moyen"], "maintiens": em["rms_moyen"],
            "e_apres_mm": eo["rms_mm"],
            "forme": {k: float(np.sqrt(np.nanmean(np.square(v)))) for k, v in tot.items()},
            "groupes": {k: (float(np.sqrt(np.mean([x[0] ** 2 for x in v]))), float(np.mean([x[1] for x in v])))
                        for k, v in par.items()}}
