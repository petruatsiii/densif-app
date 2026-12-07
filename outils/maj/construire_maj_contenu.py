#!/usr/bin/env python3
"""Construit un paquet de mise à jour du CONTENU de l'application (installé par le menu « Mises à jour »).

  python construire_maj_contenu.py ANCIENNE_RACINE NOUVELLE_RACINE SORTIE --description "texte"

Chaque racine contient contenu/ (avec contenu/version.json, clé « contenu ») et reference_python/. Seuls contenu/
et reference_python/config/ sont comparés : le code du modèle passe par construire_maj.py, les données
(reference_python/donnees/) ne sont jamais livrées. Écrit SORTIE/ (MANIFESTE.json de type « contenu », fichiers/,
LISEZMOI_MAJ.md) et SORTIE.zip.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

IGNORES = ("resultats", "__pycache__", ".pytest_cache", ".git")
PARTIES = ("contenu", "reference_python/config")


def version(r: Path) -> str:
    return json.loads((r / "contenu" / "version.json").read_text(encoding="utf-8"))["contenu"]


def fichiers(r: Path) -> dict[str, Path]:
    out = {}
    for partie in PARTIES:
        for f in (r / partie).rglob("*"):
            rel = f.relative_to(r).as_posix()
            if f.is_file() and not any(x in rel.split("/") for x in IGNORES) and not rel.endswith(".pyc"):
                out[rel] = f
    return out


def construire(ancien: Path, nouveau: Path, sortie: Path, description: str = "") -> dict:
    A, N = fichiers(ancien), fichiers(nouveau)
    if version(ancien) == version(nouveau):
        raise SystemExit("contenu/version.json : la version (« contenu ») doit changer")
    liste = []
    for rel in sorted(set(A) | set(N)):
        if rel in N and rel in A and N[rel].read_bytes() == A[rel].read_bytes():
            continue
        action = "supprimer" if rel not in N else ("remplacer" if rel in A else "ajouter")
        sha = hashlib.sha256(N[rel].read_bytes()).hexdigest() if rel in N else ""
        liste.append({"chemin": rel, "action": action, "sha256": sha})
    if sortie.exists():
        shutil.rmtree(sortie)
    (sortie / "fichiers").mkdir(parents=True)
    for o in liste:
        if o["action"] != "supprimer":
            d = sortie / "fichiers" / o["chemin"]
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(N[o["chemin"]], d)
    m = {"type": "contenu", "version_depart": version(ancien), "version_arrivee": version(nouveau),
         "description": description, "fichiers": liste}
    (sortie / "MANIFESTE.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    lignes = "\n".join(f"- {o['action']} `{o['chemin']}`" for o in liste)
    (sortie / "LISEZMOI_MAJ.md").write_text(
        f"# Mise à jour du contenu {m['version_depart']} → {m['version_arrivee']}\n\n{description}\n\n"
        "## Appliquer\nDans l'application : menu « Mises à jour » → « Installer une mise à jour… » et choisir ce .zip "
        "(ou le glisser dans la fenêtre, ou le déposer dans le dossier « mises_a_jour » ouvert par le menu). "
        "L'application montre ce qui change, teste, puis propose de redémarrer. Retour arrière par le même menu.\n\n"
        f"## Fichiers\n{lignes}\n", encoding="utf-8")
    shutil.make_archive(str(sortie), "zip", sortie.parent, sortie.name)
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ancien", type=Path)
    ap.add_argument("nouveau", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--description", default="")
    a = ap.parse_args()
    m = construire(a.ancien, a.nouveau, a.sortie, a.description)
    print(f"{a.sortie}.zip : {len(m['fichiers'])} fichier(s), contenu {m['version_depart']} → {m['version_arrivee']}")


if __name__ == "__main__":
    main()
