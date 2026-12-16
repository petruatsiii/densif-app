"""Sorties de référence du modèle Python v6 (reference_python_v6, Numba) pour la non-régression du moteur C++.

    python outils/references_v6.py            écrit contenu6/references/references.json
    python outils/references_v6.py --verifier vérifie que le fichier est à jour (recalcule le Python)

Pour chaque pièce simulable : σ(t) de toute la simulation (protocole standard), l'épaisseur après sortie et les
recouvrances instantanée et différée. L'application les compare à son moteur (densif --non-regression) avec les
tolérances de PLAN_V6.md, section 2.2 : max |Δσ| ≤ 0.1 % de σ max par pièce ; épaisseurs ≤ 1e-3 mm.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tests_croisement6"))
SORTIE = RACINE / "contenu6" / "references" / "references.json"


def calculer() -> dict:
    from commun import config, essai_py, essais_json  # noqa: E402
    from densif6 import VERSION
    from densif6.resolution.simulation import simuler
    cfg = config()
    pieces = []
    for code, j in essais_json().items():
        if j.get("rho0") is None or j.get("M0_pct") is None:
            continue
        e = essai_py(code)
        r = simuler(e, cfg)
        ov = r.ouverture(e.L0_mm * e.W0_mm)
        pieces.append({"code": code, "t": [float(f"{x:.9g}") for x in r.t],
                       "sigma": [float(f"{x:.9g}") for x in r.sigma_MPa],
                       "e_apres_mm": r.epaisseur_apres_mm, "instantane_mm": ov["instantane_mm"],
                       "differe_mm": ov["differe_mm"]})
        print(code, len(r.t), flush=True)
    src = (RACINE / "contenu6" / "config" / "materiau_v6.json").read_bytes() + \
        (RACINE / "contenu6" / "config" / "modele.json").read_bytes() + \
        (RACINE / "contenu6" / "config" / "projet.json").read_bytes()
    return {"_aide": "Sorties du modèle Python de référence (protocole standard, constantes de contenu6/config). "
                     "Produit par outils/references_v6.py ; lu par densif --non-regression.",
            "version_reference": VERSION, "empreinte_config": hashlib.sha256(src).hexdigest(),
            "tolerances": {"sigma_relative_au_max": 1e-3, "epaisseur_mm": 1e-3}, "pieces": pieces}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--verifier", action="store_true")
    args = a.parse_args()
    d = calculer()
    texte = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    if args.verifier:
        ancien = SORTIE.read_text(encoding="utf-8") if SORTIE.exists() else ""
        if ancien != texte:
            print("références périmées : relancer python outils/references_v6.py")
            return 1
        print("références à jour")
        return 0
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(texte, encoding="utf-8")
    print(f"{len(d['pieces'])} pièces écrites dans {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
