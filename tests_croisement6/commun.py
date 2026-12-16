"""Outils communs des tests de croisement : moteur C++ (densif6_core) contre reference_python_v6."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
REF = RACINE / "reference_python_v6"
CONTENU = RACINE / "contenu6"
if str(REF) not in sys.path:
    sys.path.insert(0, str(REF))

import densif6_core as cpp  # noqa: E402
from densif6.configuration import charger_tout  # noqa: E402
from densif6.donnees.essai import Essai  # noqa: E402

CHAMPS = [f for f in Essai.__dataclass_fields__ if f not in ("courbe",)]


@lru_cache(maxsize=1)
def config() -> dict:
    return charger_tout(CONTENU / "config")


def textes(cfg: dict | None = None) -> tuple[str, str, str]:
    cfg = cfg or config()
    return json.dumps(cfg["projet"]), json.dumps(cfg["materiau"]), json.dumps(cfg["modele"])


@lru_cache(maxsize=1)
def essais_json() -> dict:
    d = json.loads((CONTENU / "donnees" / "essais.json").read_text(encoding="utf-8"))
    return {e["code"]: e for e in d["essais"]}


def essai_py(code: str) -> Essai:
    j = essais_json()[code]
    kw = {k: j[k] for k in CHAMPS if k in j}
    if kw.get("historique_M") is not None:
        kw["historique_M"] = [tuple(h) for h in kw["historique_M"]]
    return Essai(**kw)


def essai_texte(code: str) -> str:
    j = dict(essais_json()[code])
    j.pop("courbe", None)
    j.pop("mesure", None)
    return json.dumps(j)


def ecart_relatif(a, b) -> float:
    import numpy as np
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    if a.shape != b.shape:
        raise AssertionError(f"formes différentes : {a.shape} / {b.shape}")
    d = np.abs(a - b)
    e = np.maximum(np.abs(b), 1e-300)
    return float(np.max(np.where(d == 0, 0.0, d / e))) if a.size else 0.0


@lru_cache(maxsize=1)
def _courbes():
    import numpy as np
    return np.fromfile(CONTENU / "donnees" / "courbes.bin", dtype="<f8")


def essai_complet(code: str) -> Essai:
    """Essai Python avec sa courbe de presse (tableaux exportés : mêmes nombres que la lecture Python)."""
    from densif6.donnees.essai import Courbe
    e = essai_py(code)
    c = essais_json()[code].get("courbe")
    if c:
        b = _courbes()
        t = lambda r: b[r[0]:r[0] + r[1]].copy()
        e.courbe = Courbe(fichier=c["fichier"], t=t(c["t"]), d=t(c["d"]), F=t(c["F"]),
                          d_bois=t(c["d_bois"]) if c.get("d_bois") else None, i_fin_charge=c["i_fin_charge"],
                          i_ouverture=c["i_ouverture"], i_suivi=c["i_suivi"], suivi_valide=c["suivi_valide"],
                          raideur_machine_kN_mm=c.get("raideur_machine_kN_mm"))
    return e
