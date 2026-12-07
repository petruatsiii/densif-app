#!/usr/bin/env python3
"""Lance TOUS les tests de l'application et écrit resultats/tests_<date>/RAPPORT_TESTS.md.

  python outils/tests.py              # tout, tests lents de la référence compris
  python outils/tests.py --rapide     # sans les tests lents (référence Python, validation croisée complète)
  python outils/tests.py --famille croisement   # une seule famille : cpp, croisement, application, reference

Familles :
  cpp          tests unitaires du moteur C++ (compilés avec CMake, outil maison tests_cpp/verif.hpp)
  croisement   moteur C++ contre moteur Python de référence (tolérances : PLAN.md, « Tolérances »)
  application  démarrage de l'interface, pages, accès aux moteurs (sans écran : QT_QPA_PLATFORM=offscreen)
  reference    les tests du projet Python de référence (reference_python/test.py), inchangés
Code de sortie 0 si tout passe.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BUILD = RACINE / "build" / "tests_cpp"


def lancer(cmd: list[str], cwd: Path, env: dict | None = None) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, **(env or {})})
    return r.returncode, r.stdout + r.stderr, time.perf_counter() - t0


def bilan_pytest(sortie: str) -> str:
    m = re.findall(r"=+ (.*?) in [\d.]+s", sortie)
    return m[-1] if m else sortie.strip().splitlines()[-1] if sortie.strip() else "?"


def famille_cpp() -> tuple[int, str, str, float]:
    t = 0.0
    for cmd in (["cmake", "-S", str(RACINE / "moteur"), "-B", str(BUILD), "-DDENSIF_TESTS=ON", "-DDENSIF_PYTHON=OFF",
                 "-DCMAKE_BUILD_TYPE=Release"],
                ["cmake", "--build", str(BUILD), "--config", "Release", "-j", str(os.cpu_count() or 2)]):
        code, out, dt = lancer(cmd, RACINE)
        t += dt
        if code:
            return code, "compilation impossible", out, t
    exe = next((p for p in (BUILD / "tests_moteur", BUILD / "Release" / "tests_moteur.exe",
                            BUILD / "tests_moteur.exe") if p.exists()), None)
    if exe is None:
        return 1, "exécutable de test introuvable", "", t
    code, out, dt = lancer([str(exe)], RACINE)
    return code, out.strip().splitlines()[-1] if out.strip() else "?", out, t + dt


def famille_pytest(dossier: str, rapide: bool = True) -> tuple[int, str, str, float]:
    # DENSIF_TESTS_LENTS=1 : tests lents du croisement (validation croisée complète en C++, ≈ 10 min)
    code, out, dt = lancer([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", dossier], RACINE,
                           {"QT_QPA_PLATFORM": "offscreen", "DENSIF_TESTS_LENTS": "0" if rapide else "1"})
    return code, bilan_pytest(out), out, dt


def famille_reference(rapide: bool) -> tuple[int, str, str, float]:
    cmd = [sys.executable, "test.py"] + (["--rapide"] if rapide else [])
    code, out, dt = lancer(cmd, RACINE / "reference_python")
    lignes = [l for l in out.splitlines() if "OK," in l and "ÉCHEC" in l]
    return code, lignes[-1] if lignes else bilan_pytest(out), out, dt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapide", action="store_true")
    ap.add_argument("--famille", choices=["cpp", "croisement", "application", "reference"])
    a = ap.parse_args()
    familles = {
        "cpp": famille_cpp,
        "croisement": lambda: famille_pytest("tests_croisement", a.rapide),
        "application": lambda: famille_pytest("tests_application"),
        "reference": lambda: famille_reference(a.rapide),
    }
    choix = [a.famille] if a.famille else list(familles)
    dossier = RACINE / "resultats" / f"tests_{datetime.now():%Y%m%d_%H%M%S}"
    dossier.mkdir(parents=True, exist_ok=True)
    lignes, details, ok = [], [], True
    for nom in choix:
        print(f"[{nom}] …", flush=True)
        code, bilan, sortie, dt = familles[nom]()
        etat = "OK" if code == 0 else "ÉCHEC"
        ok &= code == 0
        print(f"[{nom}] {etat} — {bilan} ({dt:.1f} s)", flush=True)
        if code:                       # cause visible dans le journal (CI : le rapport est un « artifact »)
            print("\n".join(sortie.strip().splitlines()[-80:]), flush=True)
        lignes.append(f"| {nom} | {etat} | {bilan} | {dt:.1f} |")
        details.append(f"## {nom}\n\n```\n{sortie[-20000:]}\n```\n")
    rapport = ["# Rapport des tests", "", f"Date : {datetime.now():%d/%m/%Y %H:%M} · Python {sys.version.split()[0]} · "
               f"{sys.platform}" + (" · mode rapide" if a.rapide else ""), "",
               "| famille | état | bilan | durée (s) |", "|---|---|---|---|", *lignes, "",
               f"**{'TOUT PASSE' if ok else 'AU MOINS UN ÉCHEC'}**", "", *details]
    (dossier / "RAPPORT_TESTS.md").write_text("\n".join(rapport), encoding="utf-8")
    print(f"\n{'TOUT PASSE' if ok else 'AU MOINS UN ÉCHEC'} — rapport : {dossier / 'RAPPORT_TESTS.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
