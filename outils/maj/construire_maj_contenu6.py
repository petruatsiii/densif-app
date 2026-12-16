#!/usr/bin/env python3
"""Construit un paquet de mise à jour du CONTENU de l'application v6 (menu Réglages → « Choisir un paquet… »).

  python outils/maj/construire_maj_contenu6.py ANCIEN_contenu6 NOUVEAU_contenu6 SORTIE.zip --description "texte"

ANCIEN et NOUVEAU sont deux dossiers contenu6/ (celui livré avec l'application installée, et le nouveau, régénéré
par outils/exporter_donnees.py, outils/contenu.py et outils/references_v6.py). Le paquet contient les fichiers
nouveaux ou changés, sous contenu6/, et MANIFESTE_CONTENU.json (de, vers, modele, description, empreintes SHA-256).
L'application vérifie les empreintes, refuse tout fichier de donnees/ (les mesures ne changent jamais par un paquet),
applique le paquet dans une copie, relance la non-régression sur la copie, puis seulement remplace son contenu.
Archive ZIP « stockée » (sans compression) : l'application la lit sans bibliothèque supplémentaire.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path


def version(dossier: Path) -> dict:
    return json.loads((dossier / "version.json").read_text(encoding="utf-8"))


def empreintes(dossier: Path) -> dict[str, str]:
    out = {}
    for f in sorted(dossier.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            out[f.relative_to(dossier).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ancien", type=Path)
    p.add_argument("nouveau", type=Path)
    p.add_argument("sortie", type=Path)
    p.add_argument("--description", required=True)
    a = p.parse_args()

    va, vn = version(a.ancien), version(a.nouveau)
    if va["contenu"] == vn["contenu"]:
        print(f"Le nouveau contenu a la même version ({vn['contenu']}) : changer version.json d'abord.")
        return 1
    ea, en = empreintes(a.ancien), empreintes(a.nouveau)
    changes = sorted(k for k, h in en.items() if ea.get(k) != h)
    donnees = [k for k in changes if k.startswith("donnees/")]
    if donnees:
        print("Refusé : un paquet de contenu ne modifie jamais les données mesurées :", ", ".join(donnees))
        return 1
    supprimes = sorted(set(ea) - set(en))
    if supprimes:
        print("Attention : fichiers supprimés dans le nouveau contenu (le paquet ne les retire pas) :", ", ".join(supprimes))
    manifeste = {
        "de": va["contenu"], "vers": vn["contenu"], "modele": vn.get("modele", ""),
        "description": a.description, "fichiers": {k: en[k] for k in changes},
    }
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.sortie, "w", compression=zipfile.ZIP_STORED) as z:
        z.writestr("MANIFESTE_CONTENU.json", json.dumps(manifeste, ensure_ascii=False, indent=1))
        for k in changes:
            z.write(a.nouveau / k, "contenu6/" + k)
    print(f"{a.sortie} : contenu {va['contenu']} → {vn['contenu']}, {len(changes)} fichier(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
