"""Petits éléments d'interface communs (refonte) : titres, cartes, boutons, dans le style de theme.py."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


def texte(t: str, role: str | None = None, retour: bool = True, riche: bool = False) -> QLabel:
    lab = QLabel(t)
    if role:
        lab.setProperty("role", role)
    lab.setWordWrap(retour)
    lab.setTextFormat(Qt.RichText if riche else Qt.AutoText)
    if riche:
        lab.setOpenExternalLinks(False)
    lab.setTextInteractionFlags(Qt.TextSelectableByMouse | (Qt.LinksAccessibleByMouse if riche else Qt.NoTextInteraction))
    return lab


def carte(douce: bool = False, marge: int = 16) -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setProperty("role", "carte_douce" if douce else "carte")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(marge, marge - 2, marge, marge)
    lay.setSpacing(6)
    return f, lay


def bouton(t: str, role: str | None = None, action=None) -> QPushButton:
    b = QPushButton(t)
    if role:
        b.setProperty("role", role)
    b.setCursor(Qt.PointingHandCursor)
    if action is not None:
        b.clicked.connect(action)
    return b


def pastille(couleur: str, taille: int = 10) -> QLabel:
    lab = QLabel()
    lab.setFixedSize(taille, taille)
    lab.setStyleSheet(f"background:{couleur}; border-radius:{taille // 2}px;")
    return lab


def ligne(*widgets, etirer: int | None = None, marge: int = 0, espace: int = 8) -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(marge, marge, marge, marge)
    lay.setSpacing(espace)
    for x in widgets:
        if x is None:
            lay.addStretch(1)
        else:
            lay.addWidget(x)
    if etirer is not None:
        lay.setStretch(etirer, 1)
    return w


def page_defilante(contenu: QWidget):
    """Contenu dans une zone qui défile verticalement (pages longues)."""
    from PySide6.QtWidgets import QScrollArea
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.NoFrame)
    s.setWidget(contenu)
    return s
