"""Écarts par condition d'une variante déjà calibrée (resultats/essais_v65/NOM.json) : biais de courbe par bande, r(t) du maintien,
recouvrances. Usage : python outils/voir_variante.py NOM [NOM2 ...]"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE)); sys.path.insert(0, str(RACINE / "outils"))
from essai_variante import configurer  # noqa: E402
from densif6.analyse import evaluation as ev  # noqa: E402
from densif6.donnees.chargement import charger_essais  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402

for nom in sys.argv[1:]:
    if nom == "ref":
        c = configurer({})
    else:
        d = json.loads((RACINE / "resultats/essais_v65" / f"{nom}.json").read_text())
        c = config_avec(configurer(d["options"]), d["params"])
    E = [e for e in charger_essais(c, lambda *a: None) if e.utilisable and e.phase == "A" and e.v_mm_min == 20.0]
    L = ev.evaluer(E, c)
    print("=====", nom)
    G = defaultdict(list)
    for o in L:
        G[(o["H"], o["T"])].append(o)
    print("biais log10 : ε 0.005-0.05 | 0.05-0.2 | 0.2-0.4 | 0.4-0.55")
    for g, v in sorted(G.items()):
        D = np.array([o["ecarts_courbe"] for o in v]).mean(0)
        k = 28 // 3
        print(" ", g, np.round([D[:k].mean(), D[k:k + 6].mean(), D[k + 6:k + 13].mean(), D[k + 13:].mean()], 3))
    G = defaultdict(list)
    for o in L:
        if "r_prevu" in o:
            G[(o["H"], o["T"], o["t_maintien_min"])].append(o)
    print("maintien r à 1, 5, 20, 60, 200 s, fin : prévu / mesuré")
    for g, v in sorted(G.items()):
        t = v[0]["t_maintien"]
        p, m = np.mean([o["r_prevu"] for o in v], 0), np.mean([o["r_mesure"] for o in v], 0)
        q = [1, 5, 20, 60, 200, t[-1]]
        print(" ", g, np.round(np.interp(q, t, p), 2), np.round(np.interp(q, t, m), 2))
    G = defaultdict(list)
    for o in L:
        if "instantane_mesure_mm" in o:
            G[(o["H"], o["T"], o["t_maintien_min"])].append([o["instantane_prevu_mm"], o["instantane_mesure_mm"], o["differe_prevu_mm"], o["differe_mesure_mm"], o["ecart_mm"] or 0, o.get("eau_prevue_pts", np.nan), o.get("eau_mesuree_pts", np.nan)])
    print("inst prévu/mes | différé prévu/mes | écart e | eau prévue/mes")
    for g, v in sorted(G.items()):
        print(" ", g, np.round(np.mean(v, 0), 2))
