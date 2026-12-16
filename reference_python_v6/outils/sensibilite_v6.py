"""Sensibilité du v6 aux constantes non calibrées (LIT, DER, HYP), sans recalibration.

Chaque constante est déplacée vers le bas puis vers le haut (plage plausible de la littérature) ; on note l'effet
sur les écarts de la phase A et des autres lots. Une constante à fort effet et mal connue est une candidate à la
mesure. Usage : python outils/sensibilite_v6.py SORTIE.json
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6 as au  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402
from densif6.configuration import entree  # noqa: E402

# (chemin, bas, haut, mode) ; mode « f » : facteur multiplicatif ; « a » : décalage additif
PLAN = [
    ("transition_vitreuse.lignine_Tg_sec_C", -15, 15, "a"),
    ("transition_vitreuse.hemicelluloses_Tg_sec_C", -15, 15, "a"),
    ("transition_vitreuse.hemicelluloses_k", 0.7, 1.3, "f"),
    ("paroi.E_cellulose_MPa", 0.8, 1.2, "f"),
    ("paroi.E_lignine_vitreux_MPa", 0.8, 1.2, "f"),
    ("paroi.E_hemicelluloses_vitreux_MPa", 0.8, 1.2, "f"),
    ("paroi.pente_vitreuse_module_par_C", 0.5, 1.5, "f"),
    ("paroi.rapport_caoutchouc_hemicelluloses", 0.5, 2.0, "f"),
    ("cellules.C_flambement", 0.8, 1.2, "f"),
    ("cellules.D_densification", 0.8, 1.2, "f"),
    ("cellules.alpha_compaction", 0.95, 1.05, "f"),
    ("cellules.exposant_min", 0.75, 1.5, "f"),
    ("memoire.rapport_sec_vapeur", 0.5, 2.0, "f"),
    ("memoire.Ea_fixation_kJ_mol", 0.8, 1.2, "f"),
    ("mecanosorption.mu", 0.5, 2.0, "f"),
    ("eau.permeabilite_longitudinale_m2", 0.1, 10.0, "f"),
    ("eau.facteur_transverse", 0.5, 2.0, "f"),
    ("eau.exposant_fermeture", 0.67, 1.33, "f"),
    ("anatomie.fraction_vaisseaux", 0.8, 1.2, "f"),
    ("mobilite.tau_Tg_s", 0.1, 10.0, "f"),
    ("mobilite.C1_WLF", 0.8, 1.2, "f"),
    ("mobilite.C2_WLF_K", 0.8, 1.2, "f"),
    ("mobilite.Ea_sous_Tg_kJ_mol", 0.8, 1.2, "f"),
    ("mobilite.temps_effondrement_s", 0.5, 2.0, "f"),
    ("mobilite.temps_elastique_s", 0.5, 2.0, "f"),
    ("projet:h_air_W_m2K", 0.5, 2.0, "f"),
    ("projet:mise_en_place_s", 0.857, 1.143, "f"),
]


def resume(L):
    rms = lambda x: float(np.sqrt(np.nanmean(np.asarray(x, float) ** 2))) if len(x) else float("nan")
    out = {}
    for lot, f in (("A", lambda o: o["v"] == 20 and o["phase"] == "A"), ("autres", lambda o: o["v"] == 20 and o["phase"] != "A"),
                   ("vitesses", lambda o: o["v"] != 20)):
        V = [o for o in L if f(o) and "rms_log" in o]
        out[lot] = {"courbe": rms([o["rms_log"] for o in V]), "biais": float(np.mean([o["biais_log"] for o in V])),
                    "maintien": float(np.mean([o["maintien_rms"] for o in V if "maintien_rms" in o] or [np.nan])),
                    "e_apres": rms([o["ecart_mm"] for o in V if o.get("ecart_mm") is not None]),
                    "e_biais": float(np.mean([o["ecart_mm"] for o in V if o.get("ecart_mm") is not None])),
                    "eau_biais": float(np.mean([o["dM_prevu_pts"] - o["dM_mesure_pts"] for o in V if o.get("dM_mesure_pts") is not None]))}
    return out


if __name__ == "__main__":
    sortie = Path(sys.argv[1])
    cfg0, E = au.charger()
    R = {"base": resume(au.lancer(E, cfg0))}
    for ch, bas, haut, mode in PLAN:
        for nom, k in (("bas", bas), ("haut", haut)):
            cfg = copy.deepcopy(cfg0)
            if ch.startswith("projet:"):
                c = ch.split(":")[1]
                v0 = cfg["projet"]["protocole"][c]
                cfg["projet"]["protocole"][c] = v0 * k if mode == "f" else v0 + k
            else:
                v0 = entree(cfg["materiau"], ch)["valeur"]
                cfg = config_avec(cfg, {ch: v0 * k if mode == "f" else v0 + k})
            R[f"{ch}|{nom}"] = resume(au.lancer(E, cfg))
            print(ch, nom, round(R[f"{ch}|{nom}"]["A"]["courbe"], 4), flush=True)
            sortie.write_text(json.dumps(R, indent=1), encoding="utf-8")
    print("fini")
