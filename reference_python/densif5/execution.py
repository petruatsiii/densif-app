"""Reproductibilité : chaque commande crée resultats/<commande>_<date>/ avec
une copie de la configuration utilisée, la version du code et journal.log."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from . import VERSION
from .configuration import RACINE


class Execution:
    """Dossier de résultats + journal (écrit à l'écran et dans journal.log)."""

    def __init__(self, commande: str, dossier_resultats: Path, argv: list[str] | None = None):
        horo = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.dossier = dossier_resultats / f"{commande}_{horo}"
        self.dossier.mkdir(parents=True, exist_ok=True)
        self._log = (self.dossier / "journal.log").open("w", encoding="utf-8")
        shutil.copytree(RACINE / "config", self.dossier / "config_utilisee")
        meta = {"commande": commande, "date": horo, "version": VERSION,
                "python": sys.version.split()[0], "arguments": argv or sys.argv[1:]}
        (self.dossier / "version.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        self.journal(f"densif5 {VERSION} — commande « {commande} » — résultats : {self.dossier}")

    def journal(self, *morceaux: object) -> None:
        texte = " ".join(str(m) for m in morceaux)
        print(texte)
        self._log.write(texte + "\n")
        self._log.flush()

    def fermer(self) -> None:
        self._log.close()
