#!/usr/bin/env python3
"""Applique un paquet de mise à jour au projet densif (modèle Python), SANS chemin à taper.

Utilisation (au choix) :
  * double-cliquer sur ce fichier, ou
  * dans un terminal : python appliquer_maj.py            (applique)
                       python appliquer_maj.py --annuler  (remet la version précédente)
                       python appliquer_maj.py --sans-tests --sans-pause

Le projet est trouvé seul : le premier dossier qui contient `main.py` et `densif5/` parmi
  1. le dossier de ce script et ses parents (paquet déposé DANS le projet),
  2. le dossier courant et ses parents,
  3. les dossiers voisins du paquet (paquet déposé À CÔTÉ du projet).
Étapes : vérification de la version de départ (MANIFESTE.json), liste de ce qui va changer, copie de chaque
fichier remplacé en `<fichier>.avant_maj`, application, contrôle des empreintes, tests rapides (`python test.py
--rapide`). Rien n'est touché dans `donnees/` (l'Excel et les courbes ne sont jamais modifiés).
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ICI = Path(__file__).resolve().parent
MANIFESTE = ICI / "MANIFESTE.json"
FICHIERS = ICI / "fichiers"
HISTORIQUE = "MAJ_HISTORIQUE.json"
INTERDITS = ("donnees/",)          # jamais modifiés par une mise à jour


def est_projet(d: Path) -> bool:
    return (d / "main.py").is_file() and (d / "densif5").is_dir()


def trouver_projet() -> Path | None:
    vus = []
    for base in (ICI, Path.cwd().resolve()):
        for d in (base, *base.parents):
            if d not in vus:
                vus.append(d)
    for d in vus:
        if est_projet(d):
            return d
    for d in sorted(ICI.parent.iterdir()) if ICI.parent.is_dir() else []:
        if d.is_dir() and d != ICI and est_projet(d):
            return d
    return None


def version_projet(p: Path) -> str | None:
    f = p / "densif5" / "__init__.py"
    m = re.search(r'VERSION\s*=\s*"([^"]+)"', f.read_text(encoding="utf-8")) if f.exists() else None
    return m.group(1) if m else None


def empreinte(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def lire_historique(p: Path) -> list:
    f = p / HISTORIQUE
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def ecrire_historique(p: Path, h: list) -> None:
    (p / HISTORIQUE).write_text(json.dumps(h, indent=2, ensure_ascii=False), encoding="utf-8")


def appliquer(p: Path, m: dict, tests: bool) -> int:
    v = version_projet(p)
    print(f"Projet trouvé : {p}\nVersion installée : {v}")
    print(f"Mise à jour : {m['version_depart']} → {m['version_arrivee']}\n  {m.get('description', '')}")
    if v == m["version_arrivee"]:
        print("Cette mise à jour est déjà appliquée : rien à faire.")
        return 0
    if v != m["version_depart"]:
        print(f"ARRÊT : ce paquet part de la version {m['version_depart']}, le projet est en {v}. "
              f"Appliquer d'abord les mises à jour intermédiaires.")
        return 2
    for o in m["fichiers"]:
        if any(o["chemin"].startswith(x) for x in INTERDITS):
            print(f"ARRÊT : le paquet voudrait modifier {o['chemin']} (données : interdit).")
            return 2
        if not (FICHIERS / o["chemin"]).is_file() and o["action"] != "supprimer":
            print(f"ARRÊT : fichier manquant dans le paquet : {o['chemin']}")
            return 2
    print("\nCe qui va changer :")
    for o in m["fichiers"]:
        print(f"  {o['action']:<10} {o['chemin']}")
    sauves = []
    for o in m["fichiers"]:
        cible = p / o["chemin"]
        if cible.exists():
            sv = cible.with_name(cible.name + ".avant_maj")
            shutil.copy2(cible, sv)
            sauves.append(o["chemin"])
        if o["action"] == "supprimer":
            cible.unlink(missing_ok=True)
            continue
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FICHIERS / o["chemin"], cible)
        if empreinte(cible) != o["sha256"]:
            print(f"ARRÊT : empreinte incorrecte après copie de {o['chemin']} — lancer --annuler.")
            return 3
    h = lire_historique(p)
    h.append({"de": m["version_depart"], "vers": m["version_arrivee"], "date": datetime.now().isoformat(timespec="seconds"),
              "fichiers": m["fichiers"], "sauvegardes": sauves})
    ecrire_historique(p, h)
    print(f"\nAppliqué : version {version_projet(p)}. Anciennes versions gardées en *.avant_maj.")
    if not tests:
        return 0
    print("\nTests rapides (python test.py --rapide)…")
    r = subprocess.run([sys.executable, "test.py", "--rapide"], cwd=p)
    if r.returncode != 0:
        print("\nDES TESTS ÉCHOUENT. Pour revenir à la version précédente : python appliquer_maj.py --annuler")
        return 4
    print("\nTous les tests rapides passent.")
    return 0


def annuler(p: Path) -> int:
    h = lire_historique(p)
    if not h:
        print("Aucune mise à jour enregistrée dans ce projet : rien à annuler.")
        return 1
    d = h.pop()
    for o in d["fichiers"]:
        cible = p / o["chemin"]
        sv = cible.with_name(cible.name + ".avant_maj")
        if o["chemin"] in d["sauvegardes"] and sv.exists():
            shutil.copy2(sv, cible)
            sv.unlink()
        elif o["action"] == "ajouter":
            cible.unlink(missing_ok=True)
    ecrire_historique(p, h)
    print(f"Annulé : retour de {d['vers']} à {d['de']} (version actuelle : {version_projet(p)}).")
    return 0


def main() -> int:
    a = sys.argv[1:]
    p = trouver_projet()
    if p is None:
        print("Projet introuvable : déposer ce dossier dans le dossier du projet (celui qui contient main.py et "
              "densif5/), ou juste à côté, puis relancer.")
        return 1
    if "--annuler" in a:
        return annuler(p)
    return appliquer(p, json.loads(MANIFESTE.read_text(encoding="utf-8")), tests="--sans-tests" not in a)


if __name__ == "__main__":
    code = main()
    if "--sans-pause" not in sys.argv and sys.stdin is not None and sys.stdin.isatty():
        try:
            input("\nAppuyer sur Entrée pour fermer.")
        except EOFError:
            pass
    sys.exit(code)
