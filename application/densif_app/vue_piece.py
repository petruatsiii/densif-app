"""Dessin de la pièce entre les plateaux (refonte) : chaque couche à l'échelle de son épaisseur actuelle, colorée
par une grandeur du relevé C++ (température, humidité, écrasement…). Le dessin ne calcule rien : il reçoit les
épaisseurs h et les valeurs de chaque couche."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import theme


def _melange(a: QColor, b: QColor, x: float) -> QColor:
    x = min(max(x, 0.0), 1.0)
    return QColor(round(a.red() + (b.red() - a.red()) * x), round(a.green() + (b.green() - a.green()) * x),
                  round(a.blue() + (b.blue() - a.blue()) * x))


# échelles de couleur par domaine : du clair au soutenu
ECHELLES = {"chaleur": ("#f3e3c8", theme.CHALEUR), "eau": ("#e6d7c0", theme.EAU), "bois": ("#efe2cf", theme.BOIS),
            "meca": ("#ece6dc", theme.MECA)}


class VuePiece(QWidget):
    def __init__(self, hauteur_min: int = 180):
        super().__init__()
        self.setMinimumHeight(hauteur_min)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.h = None                 # épaisseurs des couches (mm)
        self.v = None                 # valeur de chaque couche
        self.e0 = None                # épaisseur initiale (mm) : échelle verticale fixe
        self.lo, self.hi = 0.0, 1.0
        self.echelle = "chaleur"
        self.legende = ""
        self.plateaux_chauds = True
        self.plateau_haut = True      # absent pendant la mise en place
        self.note = ""

    def regler(self, h, v, e0: float, lo: float, hi: float, echelle: str = "chaleur", legende: str = "",
               plateau_haut: bool = True, note: str = "") -> None:
        self.h = None if h is None else np.asarray(h, float)
        self.v = None if v is None else np.asarray(v, float)
        self.e0, self.lo, self.hi = float(e0), float(lo), float(hi)
        self.echelle, self.legende, self.plateau_haut, self.note = echelle, legende, plateau_haut, note
        self.update()

    def couleur(self, x: float) -> QColor:
        a, b = ECHELLES.get(self.echelle, ECHELLES["chaleur"])
        if not np.isfinite(x):
            return QColor("#ddd6cb")
        t = 0.0 if self.hi <= self.lo else (x - self.lo) / (self.hi - self.lo)
        return _melange(QColor(a), QColor(b), t)

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        W, H = self.width(), self.height()
        marge_d = 120 if W > 420 else 12
        x0, x1 = 24, W - marge_d
        ep_plateau = max(14, H * 0.09)
        haut_dispo = H - 2 * ep_plateau - 34
        e0 = self.e0 or 1.0
        echelle = haut_dispo / e0
        total = float(np.sum(self.h)) if self.h is not None else e0
        y_bas = H - 20 - ep_plateau
        y_haut = y_bas - total * echelle
        chaud = QColor(theme.CHALEUR)
        # plateau inférieur (fixe)
        g = QLinearGradient(0, y_bas, 0, y_bas + ep_plateau)
        g.setColorAt(0, chaud)
        g.setColorAt(1, chaud.darker(130))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(x0 - 14, y_bas, x1 - x0 + 28, ep_plateau), 3, 3)
        # couches (de bas en haut)
        if self.h is not None:
            y = y_bas
            for i in range(len(self.h)):
                hh = self.h[i] * echelle
                c = self.couleur(self.v[i]) if self.v is not None else QColor(theme.BOIS).lighter(160)
                p.setBrush(c)
                p.drawRect(QRectF(x0, y - hh, x1 - x0, hh + 0.6))
                y -= hh
        else:
            p.setBrush(QColor("#ece3d6"))
            p.drawRect(QRectF(x0, y_haut, x1 - x0, total * echelle))
        p.setPen(QPen(QColor(theme.ENCRE).lighter(250), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(x0, y_haut, x1 - x0, y_bas - y_haut))
        # plateau supérieur (mobile)
        if self.plateau_haut:
            g2 = QLinearGradient(0, y_haut - ep_plateau, 0, y_haut)
            g2.setColorAt(0, chaud.darker(130))
            g2.setColorAt(1, chaud)
            p.setPen(Qt.NoPen)
            p.setBrush(g2)
            p.drawRoundedRect(QRectF(x0 - 14, y_haut - ep_plateau, x1 - x0 + 28, ep_plateau), 3, 3)
            # tige de la traverse
            p.setBrush(QColor(theme.MECA))
            p.drawRect(QRectF((x0 + x1) / 2 - 7, 0, 14, max(0.0, y_haut - ep_plateau)))
        # légende : barre de couleur et bornes
        if marge_d > 20:
            f = QFont(self.font())
            f.setPointSizeF(8.5)
            p.setFont(f)
            bx, by, bh = x1 + 34, ep_plateau + 18, max(60.0, H - 2 * ep_plateau - 60)
            gl = QLinearGradient(0, by + bh, 0, by)
            a, b = ECHELLES.get(self.echelle, ECHELLES["chaleur"])
            gl.setColorAt(0, QColor(a))
            gl.setColorAt(1, QColor(b))
            p.setPen(Qt.NoPen)
            p.setBrush(gl)
            p.drawRoundedRect(QRectF(bx, by, 10, bh), 3, 3)
            p.setPen(QColor(theme.DISCRET))
            p.drawText(QRectF(bx + 14, by - 6, 80, 14), Qt.AlignLeft, _fmt(self.hi))
            p.drawText(QRectF(bx + 14, by + bh - 8, 80, 14), Qt.AlignLeft, _fmt(self.lo))
            p.drawText(QRectF(x1 + 20, 2, marge_d - 22, ep_plateau + 14), Qt.AlignLeft | Qt.TextWordWrap, self.legende)
        if self.note:
            p.setPen(QColor(theme.DISCRET))
            p.drawText(QRectF(x0, H - 18, x1 - x0, 16), Qt.AlignCenter, self.note)
        p.end()


def _fmt(x: float) -> str:
    if not np.isfinite(x):
        return ""
    a = abs(x)
    return f"{x:.0f}" if a >= 100 else f"{x:.1f}" if a >= 10 else f"{x:.2f}"
