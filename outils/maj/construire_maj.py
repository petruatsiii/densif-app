#!/usr/bin/env python3
"""Construit un paquet de mise à jour du modèle Python en comparant deux versions du projet.

  python construire_maj.py ANCIEN NOUVEAU SORTIE --description "texte"

Écrit SORTIE/ (appliquer_maj.py, MANIFESTE.json, fichiers/, LISEZMOI_MAJ.md) et SORTIE.zip. Les dossiers
resultats/, __pycache__/, .pytest_cache/ et les fichiers *.avant_maj sont ignorés ; donnees/ est refusé.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import json
from pathlib import Path

IGNORES = ("resultats", "__pycache__", ".pytest_cache", ".git")


def version(p: Path) -> str:
    return re.search(r'VERSION\s*=\s*"([^"]+)"', (p / "densif5" / "__init__.py").read_text(encoding="utf-8")).group(1)


def fichiers(p: Path) -> dict[str, Path]:
    out = {}
    for f in p.rglob("*"):
        rel = f.relative_to(p).as_posix()
        if f.is_file() and not any(x in rel.split("/") for x in IGNORES) and not rel.endswith((".avant_maj", ".pyc")) \
                and rel != "MAJ_HISTORIQUE.json":
            out[rel] = f
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ancien", type=Path)
    ap.add_argument("nouveau", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--description", default="")
    a = ap.parse_args()
    A, N = fichiers(a.ancien), fichiers(a.nouveau)
    liste = []
    for rel in sorted(set(A) | set(N)):
        if rel in N and rel in A and N[rel].read_bytes() == A[rel].read_bytes():
            continue
        if rel.startswith("donnees/"):
            raise SystemExit(f"refus : {rel} est une donnée (jamais modifiée par une mise à jour)")
        action = "supprimer" if rel not in N else ("remplacer" if rel in A else "ajouter")
        sha = hashlib.sha256(N[rel].read_bytes()).hexdigest() if rel in N else ""
        liste.append({"chemin": rel, "action": action, "sha256": sha})
    if a.sortie.exists():
        shutil.rmtree(a.sortie)
    (a.sortie / "fichiers").mkdir(parents=True)
    for o in liste:
        if o["action"] != "supprimer":
            d = a.sortie / "fichiers" / o["chemin"]
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(N[o["chemin"]], d)
    m = {"version_depart": version(a.ancien), "version_arrivee": version(a.nouveau), "description": a.description,
         "fichiers": liste}
    (a.sortie / "MANIFESTE.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy2(Path(__file__).with_name("appliquer_maj.py"), a.sortie / "appliquer_maj.py")
    lignes = "\n".join(f"- {o['action']} `{o['chemin']}`" for o in liste)
    (a.sortie / "LISEZMOI_MAJ.md").write_text(
        f"# Mise à jour {m['version_depart']} → {m['version_arrivee']}\n\n{a.description}\n\n"
        "## Appliquer\nDéposer ce dossier (dézippé) dans le dossier du projet, ou juste à côté, puis double-cliquer sur "
        "`appliquer_maj.py` (ou `python appliquer_maj.py` dans un terminal). Aucun chemin à taper. Les fichiers "
        "remplacés sont gardés en `.avant_maj` ; les tests rapides sont lancés à la fin.\n\n"
        "## Revenir en arrière\n`python appliquer_maj.py --annuler`\n\n"
        f"## Fichiers\n{lignes}\n", encoding="utf-8")
    shutil.make_archive(str(a.sortie), "zip", a.sortie.parent, a.sortie.name)
    print(f"{a.sortie}.zip : {len(liste)} fichier(s), {m['version_depart']} → {m['version_arrivee']}")


if __name__ == "__main__":
    main()
