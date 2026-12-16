"""Pièces décrites par leurs seules conditions initiales (fichier JSON), sans essai : prédiction pure.

Format (config/exemple_simulation.json) :
  {"pieces": [{"nom": "...", "e0_mm": 20, "L0_mm": 83, "W0_mm": 31, "masse_volumique_anhydre_kg_m3": 375,
               "humidite_pct": 12, "T_initiale_C": 95, "T_plateaux_C": 150, "vitesse_mm_min": 20,
               "maintien_min": 5, "taux_compression": 0.6,
               "segments": [...]   (facultatif : protocole libre, voir resolution/simulation.py)}]}
"""
from __future__ import annotations

import json
from pathlib import Path

from ..donnees.essai import Essai
from .simulation import protocole_standard


def essais_libres(chemin: Path, config: dict):
    d = json.loads(Path(chemin).read_text(encoding="utf-8"))
    out = []
    for k, c in enumerate(d["pieces"]):
        e = Essai(code=c.get("nom", f"libre{k + 1}"), echantillon="libre", phase="libre", replicat=None, H="—",
                  T_niv="", v_niv="", t_niv="", T_plateaux_C=float(c["T_plateaux_C"]),
                  T_initiale_C=float(c["T_initiale_C"]), v_mm_min=float(c["vitesse_mm_min"]),
                  t_maintien_min=float(c.get("maintien_min", 0.0)), e0_mm=float(c["e0_mm"]), L0_mm=float(c["L0_mm"]),
                  W0_mm=float(c["W0_mm"]), m_avant_g=None, m0_g=None, M0_pct=float(c["humidite_pct"]),
                  rho0=float(c["masse_volumique_anhydre_kg_m3"]), M0_source="données libres",
                  taux_compression=c.get("taux_compression", 0.60))
        segs = c.get("segments") or protocole_standard(e, config["projet"])
        out.append((e, segs))
    return out
