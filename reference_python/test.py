#!/usr/bin/env python3
"""Batterie de tests du projet (seul autre fichier exécutable avec main.py).

    python test.py                       tous les tests
    python test.py --rapide              sans les tests lents (moins d'une minute)
    python test.py --niveau physique     une seule famille
    python test.py --nouvelle-reference  réenregistre la référence de non-régression
                                         (SEULEMENT après un changement voulu, à noter dans JOURNAL_V5.md)

Familles (préfixe des fichiers de tests/) :
    numerique, physique, coherence, donnees, validation, nonregression
Rapport : resultats/tests_<date>/RAPPORT_TESTS.md (OK / ÉCHEC / IGNORÉ par test).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))

FAMILLES = {
    "numerique": "Numériques (solutions analytiques, convergence)",
    "physique": "Physiques (cas limites, monotonie)",
    "coherence": "Cohérence (indicateurs sur courbes connues)",
    "donnees": "Données (Excel, courbes, corrections)",
    "validation": "Validation contre les mesures",
    "nonregression": "Non-régression",
}


class Collecteur:
    def __init__(self):
        self.res = []

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
            fam = Path(report.location[0]).name.split("_")[1]
            etat = {"passed": "OK", "failed": "ÉCHEC", "skipped": "IGNORÉ"}[report.outcome]
            msg = ""
            if report.outcome == "failed":
                lignes = str(report.longrepr).strip().splitlines()
                erreurs = [l[1:].strip() for l in lignes if l.startswith("E ")]
                msg = (" ".join(erreurs) if erreurs else lignes[-1])[:600]
            elif report.outcome == "skipped" and isinstance(report.longrepr, tuple):
                msg = report.longrepr[2]
            self.res.append((fam, report.location[2], etat, report.duration, msg))


def nouvelle_reference() -> None:
    from densif5.analyse import exploration
    from densif5.configuration import charger_tout
    from tests.test_nonregression_e0 import REF, chiffres_cles
    R = exploration.explorer(charger_tout(), journal=lambda *a: None)
    REF.write_text(json.dumps(chiffres_cles(R), indent=2), encoding="utf-8")
    print(f"Référence de non-régression réenregistrée : {REF}")


def main() -> int:
    p = argparse.ArgumentParser(description="Tests du modèle de densification v5")
    p.add_argument("--rapide", action="store_true", help="sans les tests marqués lents")
    p.add_argument("--niveau", choices=sorted(FAMILLES), help="une seule famille de tests")
    p.add_argument("--nouvelle-reference", action="store_true")
    a = p.parse_args()
    if a.nouvelle_reference:
        nouvelle_reference()
        return 0
    import pytest
    args = [str(RACINE / "tests"), "-q", "-p", "no:cacheprovider", "-W", "ignore::DeprecationWarning",
            "-o", "markers=lent: test long (exploration complète)"]
    if a.rapide:
        args += ["-m", "not lent"]
    if a.niveau:
        args += ["-k", f"test_{a.niveau}_"]
        args[0] = str(RACINE / "tests")
    col = Collecteur()
    code = pytest.main(args, plugins=[col])
    if a.niveau:
        col.res = [r for r in col.res if r[0] == a.niveau]

    horo = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    dossier = RACINE / "resultats" / f"tests_{horo}"
    dossier.mkdir(parents=True, exist_ok=True)
    n = {e: sum(r[2] == e for r in col.res) for e in ("OK", "ÉCHEC", "IGNORÉ")}
    lignes = [f"# Rapport des tests — {horo}\n\n",
              f"**{n['OK']} OK, {n['ÉCHEC']} ÉCHEC, {n['IGNORÉ']} IGNORÉ**"
              + (" (mode rapide : tests lents non lancés)" if a.rapide else "") + "\n"]
    for fam, titre in FAMILLES.items():
        rs = [r for r in col.res if r[0] == fam]
        if not rs:
            continue
        lignes.append(f"\n## {titre}\n\n| test | résultat | durée (s) | détail |\n|---|---|---|---|\n")
        lignes += [f"| {nom} | {etat} | {d:.2f} | {msg.replace('|', '/')} |\n" for _, nom, etat, d, msg in rs]
    (dossier / "RAPPORT_TESTS.md").write_text("".join(lignes), encoding="utf-8")
    print(f"\n{n['OK']} OK, {n['ÉCHEC']} ÉCHEC, {n['IGNORÉ']} IGNORÉ — rapport : {dossier / 'RAPPORT_TESTS.md'}")
    return int(code)


if __name__ == "__main__":
    sys.exit(main())
