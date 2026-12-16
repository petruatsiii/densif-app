"""Validation croisée d'une variante du modèle sans toucher aux fichiers de configuration.

Usage : python outils/valider_variante.py NOM '{"modele": {...}, "valeurs": {...}, "calibrer": {"ouverture": ["contacts.rugosite_paroi_um"]}}'
Les résultats vont dans resultats/<date>_valider_<NOM>/ comme ceux de `python main.py valider`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import main as m  # noqa: E402
from densif6.configuration import charger_tout, entree  # noqa: E402


def variante(nom: str, opts: dict):
    config = charger_tout()
    for k, v in opts.get("modele", {}).items():
        config["modele"][k] = v
    for ch, v in opts.get("valeurs", {}).items():
        entree(config["materiau"], ch)["valeur"] = float(v)
    for etape, chemins in opts.get("calibrer", {}).items():
        for et in config["projet"]["calibration"]["etapes"]:
            if et["nom"] == etape:
                for ch in chemins:
                    if ch not in et["parametres"]:
                        et["parametres"].append(ch)
                    entree(config["materiau"], ch)["etiquette"] = "CAL"
    args = argparse.Namespace(commande="valider", selection=None, fichier=None, ecrire=False, humidite_echantillon=False)
    ex = m.Execution("valider_" + nom)
    try:
        m.cmd_valider(config, args, ex)
    finally:
        ex.fermer()
    return ex.dossier


if __name__ == "__main__":
    d = variante(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
    print("dossier :", d)
