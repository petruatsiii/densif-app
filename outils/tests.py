#!/usr/bin/env python3
"""Lance TOUS les tests du v6 et écrit resultats/tests_<date>/RAPPORT_TESTS.md.

  python outils/tests.py                 # tout, tests lents compris
  python outils/tests.py --rapide        # sans les tests lents (validation croisée complète, référence Python)
  python outils/tests.py --famille cpp   # une seule famille : cpp, application, croisement, contenu, reference
  python outils/tests.py --qt /chemin/vers/Qt/6.8.x/<compilateur>   # si CMake ne trouve pas Qt tout seul

Familles :
  cpp          construction CMake (moteur6 + application6), tests C++ du moteur (tests_moteur6)
  application  tests Qt Test (tests_application) et Qt Quick Test (tests_qml), sans écran
  croisement   moteur C++ (module densif6_core) contre reference_python_v6 (pytest, tests_croisement6)
  contenu      densif --verifier et densif --non-regression (72 pièces contre contenu6/references/)
  reference    les tests du modèle Python de référence (reference_python_v6/test.py), inchangés (lents)
Code de sortie 0 si tout passe. Qt est cherché dans --qt, puis dans les variables Qt6_DIR / CMAKE_PREFIX_PATH.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BUILD = RACINE / "build" / "tests"
BUILD_PY = RACINE / "build" / "module_python"
ENV_SANS_ECRAN = {"QT_QPA_PLATFORM": "offscreen", "PYTHONIOENCODING": "utf-8"}


QT_BIN: str | None = None   # dossier bin de Qt, ajouté au PATH des exécutables lancés (DLL sous Windows)


def lancer(cmd: list[str], cwd: Path, env: dict | None = None, delai: float | None = None) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    e = {**os.environ, **(env or {})}
    if QT_BIN:
        e["PATH"] = QT_BIN + os.pathsep + e.get("PATH", "")
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=e, timeout=delai)
        sortie = r.stdout + r.stderr
        if r.returncode:   # code de sortie lisible (sous Windows, 0xC0000135 = DLL introuvable)
            sortie += f"\n[{Path(cmd[0]).name} : code de sortie {r.returncode} (0x{r.returncode & 0xFFFFFFFF:08X})]"
        return r.returncode, sortie, time.perf_counter() - t0
    except subprocess.TimeoutExpired as e:
        return 124, f"délai dépassé ({delai} s)\n{e.stdout or ''}{e.stderr or ''}", time.perf_counter() - t0
    except FileNotFoundError as e:
        return 127, str(e), time.perf_counter() - t0


def options_cmake(qt: str | None) -> list[str]:
    o = ["-DCMAKE_BUILD_TYPE=Release", "-DDENSIF6_TESTS=ON"]
    if qt:
        o.append(f"-DCMAKE_PREFIX_PATH={qt}")
    if shutil.which("ninja"):
        o += ["-G", "Ninja"]
    return o


def executable(nom: str) -> Path | None:
    for p in (BUILD / nom, BUILD / f"{nom}.exe", BUILD / "Release" / f"{nom}.exe",
              BUILD / "moteur6" / nom, BUILD / "moteur6" / f"{nom}.exe", BUILD / "moteur6" / "Release" / f"{nom}.exe",
              BUILD / "application6" / nom, BUILD / "application6" / f"{nom}.exe",
              BUILD / "application6" / "Release" / f"{nom}.exe",
              BUILD / "application6" / "densif.app" / "Contents" / "MacOS" / nom):
        if p.exists():
            return p
    return None


def construire(qt: str | None) -> tuple[int, str, float]:
    t, sortie = 0.0, ""
    for cmd in (["cmake", "-S", str(RACINE), "-B", str(BUILD), *options_cmake(qt)],
                ["cmake", "--build", str(BUILD), "--config", "Release", "--parallel", str(os.cpu_count() or 2)]):
        code, out, dt = lancer(cmd, RACINE)
        t += dt
        sortie += out
        if code:
            return code, sortie, t
    return 0, sortie, t


def famille_cpp(a) -> tuple[int, str, str, float]:
    code, out, t = construire(a.qt)
    if code:
        return code, "construction impossible", out, t
    exe = executable("tests_moteur6")
    if exe is None:
        return 1, "tests_moteur6 introuvable", out, t
    code, o, dt = lancer([str(exe)], RACINE)
    return code, o.strip().splitlines()[-1] if o.strip() else "?", o, t + dt


def bilan_qttest(sortie: str) -> str:
    m = re.findall(r"Totals: (.*?),\s*\d+ blacklisted", sortie)
    return " ; ".join(m) if m else "?"


def famille_application(a) -> tuple[int, str, str, float]:
    if executable("tests_application") is None:
        code, out, t = construire(a.qt)
        if code:
            return code, "construction impossible", out, t
    codes, sorties, t = 0, "", 0.0
    for nom in ("tests_application", "tests_qml"):
        exe = executable(nom)
        if exe is None:
            return 1, f"{nom} introuvable (Qt Test et Qt Quick Test sont-ils installés ?)", sorties, t
        journal = BUILD / f"{nom}.txt"   # résultats écrits dans un fichier : ne dépend pas de la console
        journal.unlink(missing_ok=True)
        code, o, dt = lancer([str(exe), "-o", f"{journal},txt"], RACINE, ENV_SANS_ECRAN, 1800)
        if journal.exists():
            o = journal.read_text(encoding="utf-8", errors="replace") + o
        else:
            o += f"\n[{nom} : aucun fichier de résultats écrit]"
        codes |= code
        sorties += o
        t += dt
    bilan = bilan_qttest(sorties)
    if bilan == "?":
        bilan = (sorties.strip().splitlines() or ["aucune sortie"])[-1]
    return codes, bilan, sorties, t


def famille_croisement(a) -> tuple[int, str, str, float]:
    t, sortie = 0.0, ""
    try:
        import pybind11
        pyb = ["-Dpybind11_DIR=" + pybind11.get_cmake_dir()]
    except ImportError:
        return 1, "pybind11 manquant (pip install -r requirements-dev.txt)", "", 0.0
    for cmd in (["cmake", "-S", str(RACINE / "moteur6"), "-B", str(BUILD_PY), "-DCMAKE_BUILD_TYPE=Release",
                 "-DDENSIF6_PYTHON=ON", f"-DPython_EXECUTABLE={sys.executable}", *pyb]
                + (["-G", "Ninja"] if shutil.which("ninja") else []),
                ["cmake", "--build", str(BUILD_PY), "--config", "Release", "--parallel", str(os.cpu_count() or 2)]):
        code, out, dt = lancer(cmd, RACINE)
        t += dt
        sortie += out
        if code:
            return code, "construction du module densif6_core impossible", sortie, t
    dossiers = [str(BUILD_PY), str(BUILD_PY / "Release")]
    env = {"PYTHONPATH": os.pathsep.join(dossiers + [os.environ.get("PYTHONPATH", "")]),
           "DENSIF_TESTS_LENTS": "0" if a.rapide else "1", **ENV_SANS_ECRAN}
    code, out, dt = lancer([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests_croisement6"],
                           RACINE, env)
    m = re.findall(r"=+ (.*?) in [\d.]+s", out)
    return code, m[-1] if m else (out.strip().splitlines() or ["?"])[-1], sortie[-3000:] + out, t + dt


def famille_contenu(a) -> tuple[int, str, str, float]:
    exe = executable("densif")
    if exe is None:
        code, out, t = construire(a.qt)
        if code:
            return code, "construction impossible", out, t
        exe = executable("densif")
    if exe is None:
        return 1, "densif introuvable", "", 0.0
    contenu = str(RACINE / "contenu6")
    c1, o1, t1 = lancer([str(exe), "--verifier", "--contenu", contenu], RACINE, ENV_SANS_ECRAN, 600)
    c2, o2, t2 = lancer([str(exe), "--non-regression", "--contenu", contenu], RACINE, ENV_SANS_ECRAN, 1800)
    bilan = (o2.strip().splitlines() or ["?"])[-1]
    return c1 | c2, bilan, o1 + "\n" + o2, t1 + t2


def famille_reference(a) -> tuple[int, str, str, float]:
    code, out, dt = lancer([sys.executable, "test.py"], RACINE / "reference_python_v6", ENV_SANS_ECRAN)
    m = re.findall(r"=*\s*(\d+ passed.*?) in [\d.]+s", out)
    return code, m[-1] if m else (out.strip().splitlines() or ["?"])[-1], out, dt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rapide", action="store_true")
    ap.add_argument("--famille", choices=["cpp", "application", "croisement", "contenu", "reference"])
    ap.add_argument("--qt", help="dossier d'installation de Qt 6.8 (CMAKE_PREFIX_PATH)")
    a = ap.parse_args()
    a.qt = a.qt or os.environ.get("DENSIF_QT")
    global QT_BIN
    if a.qt and (Path(a.qt) / "bin").is_dir():
        QT_BIN = str(Path(a.qt) / "bin")
    familles = {"cpp": famille_cpp, "application": famille_application, "croisement": famille_croisement,
                "contenu": famille_contenu, "reference": famille_reference}
    choix = [a.famille] if a.famille else [f for f in familles if not (a.rapide and f == "reference")]
    dossier = RACINE / "resultats" / f"tests_{datetime.now():%Y%m%d_%H%M%S}"
    dossier.mkdir(parents=True, exist_ok=True)
    lignes, details, ok = [], [], True
    for nom in choix:
        print(f"[{nom}] …", flush=True)
        code, bilan, sortie, dt = familles[nom](a)
        etat = "OK" if code == 0 else "ÉCHEC"
        ok &= code == 0
        print(f"[{nom}] {etat} — {bilan} ({dt:.1f} s)", flush=True)
        if code:                       # cause visible dans le journal (CI : le rapport est un « artifact »)
            print("\n".join(sortie.strip().splitlines()[-80:]), flush=True)
        lignes.append(f"| {nom} | {etat} | {bilan} | {dt:.1f} |")
        details.append(f"## {nom}\n\n```\n{sortie[-20000:]}\n```\n")
    rapport = ["# Rapport des tests (v6)", "", f"Date : {datetime.now():%d/%m/%Y %H:%M} · Python {sys.version.split()[0]} · "
               f"{sys.platform}" + (" · mode rapide" if a.rapide else ""), "",
               "| famille | état | bilan | durée (s) |", "|---|---|---|---|", *lignes, "",
               f"**{'TOUT PASSE' if ok else 'AU MOINS UN ÉCHEC'}**", "", *details]
    (dossier / "RAPPORT_TESTS.md").write_text("\n".join(rapport), encoding="utf-8")
    print(f"\n{'TOUT PASSE' if ok else 'AU MOINS UN ÉCHEC'} — rapport : {dossier / 'RAPPORT_TESTS.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
