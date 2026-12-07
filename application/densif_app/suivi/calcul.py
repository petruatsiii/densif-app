"""Pilotage d'une simulation C++ hors du fil de l'interface (QThread).

Le Controleur (fil principal) envoie des ordres au Travailleur (fil de calcul) par des signaux ; le Travailleur
calcule par tranches courtes et renvoie après chaque tranche un instantané (état des couches, chronos, bloc), si
bien que l'interface reste réactive et que « Pause » prend effet entre deux tranches. Aucun calcul physique ici :
seulement Simulation.pas(), .sous_calcul(), .etat(), .chronos() du moteur C++.
"""
from __future__ import annotations

import threading
import time

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

BLOCS = ("modules", "mecanique", "thermique", "sechage")
NOMS_BLOCS = {"modules": "Modules et seuils des couches", "mecanique": "Mécanique (Newton)",
              "thermique": "Thermique (conduction)", "sechage": "Séchage"}


def instantane(sim, bloc: str = "") -> dict:
    """Copie de ce que l'interface affiche (lue dans le fil de calcul, entre deux calculs)."""
    return {"etat": sim.etat(), "chronos": sim.chronos(), "bloc": bloc, "phase": sim.phase, "t_s": sim.t_s,
            "termine": sim.termine}


class Travailleur(QObject):
    instantane = Signal(dict)
    fini = Signal(dict)
    erreur = Signal(str)

    def __init__(self, sim, tranche_s: float = 0.05):
        super().__init__()
        self.sim = sim
        self.tranche_s = tranche_s
        self._pause = threading.Event()
        self._continu = False
        self.duree_s = 0.0          # temps de calcul C++ cumulé (mur)

    def pause(self) -> None:
        self._pause.set()

    @Slot()
    def continuer(self) -> None:
        """Calcul continu par tranches (≈ tranche_s chacune) jusqu'à la fin ou à la pause."""
        self._pause.clear()
        self._continu = True
        self._tranche()

    def _tranche(self) -> None:
        try:
            if self._pause.is_set() or self.sim.termine:
                self._continu = False
                self._emettre("")
                return
            t0 = time.perf_counter()
            while not self.sim.termine and time.perf_counter() - t0 < self.tranche_s:
                self.sim.pas()
            self.duree_s += time.perf_counter() - t0
            self._emettre("")
            if self.sim.termine:
                self._continu = False
            else:
                QTimer.singleShot(0, self._tranche)      # rend la main à la boucle d'événements du fil de calcul
        except Exception as exc:                          # pragma: no cover - affiché à l'utilisateur
            self._continu = False
            self.erreur.emit(str(exc))

    @Slot()
    def pas_suivant(self) -> None:
        self._pas(lambda: self.sim.pas(), "")

    @Slot()
    def sous_calcul_suivant(self) -> None:
        self._pas(lambda: self.sim.sous_calcul(), None)

    def _pas(self, f, bloc) -> None:
        try:
            if self.sim.termine:
                self._emettre("")
                return
            t0 = time.perf_counter()
            b = f()
            self.duree_s += time.perf_counter() - t0
            self._emettre(b if bloc is None else bloc)
        except Exception as exc:                          # pragma: no cover
            self.erreur.emit(str(exc))

    def _emettre(self, bloc: str) -> None:
        d = instantane(self.sim, bloc)
        d["duree_s"] = self.duree_s
        self.instantane.emit(d)
        if self.sim.termine:
            self.fini.emit(d)


class Controleur(QObject):
    """Possède le fil de calcul. Ordres : lancer, pause, pas_suivant, sous_calcul_suivant, arreter."""
    _continuer = Signal()
    _pas = Signal()
    _sous_calcul = Signal()

    def __init__(self, sim, parent=None):
        super().__init__(parent)
        self.sim = sim
        self.fil = QThread()
        self.travailleur = Travailleur(sim)
        self.travailleur.moveToThread(self.fil)
        self._continuer.connect(self.travailleur.continuer)
        self._pas.connect(self.travailleur.pas_suivant)
        self._sous_calcul.connect(self.travailleur.sous_calcul_suivant)
        self.instantane, self.fini, self.erreur = (self.travailleur.instantane, self.travailleur.fini,
                                                    self.travailleur.erreur)
        self.fil.start()

    def lancer(self) -> None:
        self._continuer.emit()

    def pause(self) -> None:
        self.travailleur.pause()

    def pas_suivant(self) -> None:
        self.travailleur.pause()
        self._pas.emit()

    def sous_calcul_suivant(self) -> None:
        self.travailleur.pause()
        self._sous_calcul.emit()

    def arreter(self) -> None:
        self.travailleur.pause()
        self.fil.quit()
        self.fil.wait(5000)
