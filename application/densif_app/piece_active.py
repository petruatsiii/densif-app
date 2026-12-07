"""Pièce active (refonte R1) : une seule pièce, choisie en haut de la fenêtre, suivie par toutes les pages.

Le relevé couche par couche de cette pièce (moteurs.releve_interieur : Simulation.etat() après chaque pas, calcul
C++) est fait une fois, dans un fil, et partagé : le parcours du modèle et l'intérieur de la pièce s'en servent.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal

from . import moteurs


class _Releve(QThread):
    fini = Signal(str, object)
    erreur = Signal(str, str)

    def __init__(self, essai):
        super().__init__()
        self.essai = essai

    def run(self):
        try:
            self.fini.emit(self.essai.code, moteurs.releve_interieur(self.essai, avec_maintien=True))
        except Exception as exc:                     # message du moteur affiché par les pages
            self.erreur.emit(self.essai.code, f"{type(exc).__name__} : {exc}")


class PieceActive(QObject):
    changee = Signal(object)          # essai
    releve_pret = Signal(object)      # dict du relevé (pièce active)
    releve_erreur = Signal(str)

    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self.index = 0
        self._releves: dict[str, dict] = {}
        self._fils: dict[str, _Releve] = {}

    def essais(self) -> list:
        """Pièces proposées : phase A (54 pièces), sinon toutes."""
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        return self._essais

    def essai(self):
        return self.essais()[self.index]

    def choisir(self, i: int) -> None:
        if not 0 <= i < len(self.essais()) or i == self.index:
            return
        self.index = i
        self.changee.emit(self.essai())
        if self.essai().code in self._releves:
            self.releve_pret.emit(self._releves[self.essai().code])

    def choisir_code(self, code: str) -> bool:
        for i, e in enumerate(self.essais()):
            if e.code == code:
                self.choisir(i)
                return True
        return False

    def releve(self) -> dict | None:
        """Relevé de la pièce active s'il est prêt ; sinon lance le calcul (signal releve_pret) et renvoie None."""
        e = self.essai()
        if e.code in self._releves:
            return self._releves[e.code]
        if e.code not in self._fils:
            f = _Releve(e)
            f.fini.connect(self._fini)
            f.erreur.connect(self._erreur)
            self._fils[e.code] = f
            f.start()
        return None

    def releve_bloquant(self) -> dict:
        """Relevé calculé tout de suite (tests, contrôles)."""
        e = self.essai()
        if e.code not in self._releves:
            f = self._fils.get(e.code)
            if f is not None:
                f.wait()
                from PySide6.QtCore import QCoreApplication
                QCoreApplication.processEvents()
            if e.code not in self._releves:
                self._releves[e.code] = moteurs.releve_interieur(e, avec_maintien=True)
        return self._releves[e.code]

    def _fini(self, code: str, d) -> None:
        f = self._fils.pop(code, None)
        if f is not None:
            f.wait()
        self._releves[code] = d
        if code == self.essai().code:
            self.releve_pret.emit(d)

    def _erreur(self, code: str, texte: str) -> None:
        f = self._fils.pop(code, None)
        if f is not None:
            f.wait()
        if code == self.essai().code:
            self.releve_erreur.emit(texte)

    def fermer(self) -> None:
        for f in list(self._fils.values()):
            f.wait()
        self._fils.clear()


_PIECE: PieceActive | None = None


def piece_active() -> PieceActive:
    """Pièce active partagée par toute l'application."""
    global _PIECE
    if _PIECE is None:
        _PIECE = PieceActive()
    return _PIECE
