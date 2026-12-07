"""Grand schéma interactif (J7). Description lue dans contenu/schema/graphe.json (blocs, sous-blocs, flèches,
grandeurs échangées, constantes) ; textes des fiches repris tels quels de la documentation de la référence
(moteurs.extrait). Zoom à la molette, déplacement en glissant, sous-blocs visibles en zoomant, fiche au clic,
recherche qui surligne, légende, export en image haute résolution. Un calcul C++ peut être déroulé bloc par bloc
(Simulation.sous_calcul) : le bloc calculé s'allume et la fiche montre ses valeurs à l'instant atteint.
Affichage seulement : aucun calcul physique ici."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QComboBox, QFileDialog, QGraphicsItem, QGraphicsPathItem, QGraphicsRectItem,
                               QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsTextItem, QGraphicsView, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QTextBrowser,
                               QVBoxLayout, QWidget)

from .. import moteurs

COULEURS = {"ordre": QColor("#1f4e9c"), "retroaction": QColor("#d9822b")}
FOND = {0: QColor("#eef3fa"), 1: QColor("#ffffff")}
ACTIF = QColor("#ffd54f")
SURLIGNE = QColor("#e53935")
ECHELLE_SOUS_BLOCS = 0.9          # au-delà de ce zoom, les sous-blocs apparaissent (mode automatique)
COULEURS_STATUT = {"LIT": "#1e88e5", "DER": "#8e24aa", "CAL": "#43a047", "PROP": "#fb8c00", "HYP": "#9e9e9e",
                   "MES": "#795548"}


class BlocItem(QGraphicsRectItem):
    def __init__(self, b: dict, page: "PageSchema"):
        super().__init__(0, 0, b["l"], b["h"])
        self.b, self.page = b, page
        self.setPos(b["x"], b["y"])
        self.conteneur = bool(b.get("conteneur"))
        self.setBrush(QBrush(QColor("#fafafa") if self.conteneur else FOND[b["niveau"]]))
        self.setZValue(b["niveau"] * 10 + (0 if self.conteneur else 1))
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(b["calcule"])
        t = QGraphicsTextItem(self)
        t.setTextWidth(b["l"] - 16)
        taille = 16 if b["niveau"] == 0 else 10
        t.setFont(QFont("Sans", taille, QFont.Bold if b["niveau"] == 0 else QFont.Normal))
        t.setPlainText(b["titre"])
        t.setPos(8, 6)
        self.titre = t
        if b["niveau"] == 0 and not self.conteneur and not any(x.get("parent") == b["id"]
                                                                  for x in page.donnees["blocs"]):
            d = QGraphicsTextItem(self)                      # bloc sans sous-blocs : résumé lisible de loin
            d.setTextWidth(b["l"] - 16)
            d.setFont(QFont("Sans", 10))
            d.setPlainText(b["calcule"])
            d.setDefaultTextColor(QColor("#444"))
            d.setPos(8, 40)
        self.actif = self.surligne = False
        self.appliquer_style()

    def appliquer_style(self) -> None:
        pen = QPen(QColor("#37474f"), 2 if self.b["niveau"] == 0 else 1.2)
        if self.conteneur:
            pen.setStyle(Qt.DashLine)
        if self.surligne:
            pen = QPen(SURLIGNE, 4)
        self.setPen(pen)
        if self.actif:
            self.setBrush(QBrush(ACTIF))
        else:
            self.setBrush(QBrush(QColor("#fafafa") if self.conteneur else FOND[self.b["niveau"]]))

    def paint(self, painter, option, widget=None):            # coins arrondis, sans cadre de sélection
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(self.pen())
        painter.setBrush(self.brush())
        painter.drawRoundedRect(self.rect(), 10, 10)

    def mousePressEvent(self, ev):
        self.page.choisir(self.b["id"])
        ev.accept()

    def mouseDoubleClickEvent(self, ev):
        self.page.zoomer_sur(self.b["id"])
        ev.accept()

    def centre(self) -> QPointF:
        return self.sceneBoundingRect().center()


class FlecheItem(QGraphicsPathItem):
    def __init__(self, f: dict, a: BlocItem, b: BlocItem, decalage: float, frac: float = 0.5):
        super().__init__()
        self.f = f
        coul = COULEURS[f["type"]]
        pen = QPen(coul, 3 if f["type"] == "ordre" else 2.5)
        if f["type"] == "retroaction":
            pen.setStyle(Qt.DashLine)
        self.setPen(pen)
        self.setZValue(30)
        ra, rb = a.sceneBoundingRect(), b.sceneBoundingRect()
        p0, p1 = ra.center(), rb.center()
        d = p1 - p0
        n = math.hypot(d.x(), d.y()) or 1.0
        nx, ny = -d.y() / n, d.x() / n                       # décalage perpendiculaire (flèches parallèles)
        p0 = QPointF(p0.x() + nx * decalage, p0.y() + ny * decalage)
        p1 = QPointF(p1.x() + nx * decalage, p1.y() + ny * decalage)
        p0, p1 = _bord(ra, p0, p1), _bord(rb, p1, p0)
        path = QPainterPath(p0)
        path.lineTo(p1)
        ux, uy = (p1.x() - p0.x()) / n, (p1.y() - p0.y()) / n
        L = 16.0
        tete = QPolygonF([p1, QPointF(p1.x() - L * ux + 0.5 * L * uy, p1.y() - L * uy - 0.5 * L * ux),
                          QPointF(p1.x() - L * ux - 0.5 * L * uy, p1.y() - L * uy + 0.5 * L * ux), p1])
        path.addPolygon(tete)
        self.setPath(path)
        self.tete = QGraphicsPathItem(self)
        pt = QPainterPath()
        pt.addPolygon(tete)
        self.tete.setPath(pt)
        self.tete.setBrush(QBrush(coul))
        self.tete.setPen(QPen(coul, 1))
        lab = QGraphicsSimpleTextItem(f["grandeur"], self)
        lab.setFont(QFont("Sans", 10))
        lab.setBrush(QBrush(coul.darker(130)))
        m = QPointF(p0.x() + frac * (p1.x() - p0.x()), p0.y() + frac * (p1.y() - p0.y()))
        br = lab.boundingRect()
        fond = QGraphicsRectItem(br.adjusted(-3, -1, 3, 1), self)
        fond.setBrush(QBrush(QColor(255, 255, 255, 225)))
        fond.setPen(QPen(Qt.NoPen))
        pos = QPointF(m.x() - br.width() / 2 + nx * 4, m.y() - br.height() / 2 + ny * 4)
        fond.setPos(pos)
        lab.setPos(pos)
        lab.setZValue(1)
        self.setToolTip(f"{'Ordre des calculs' if f['type'] == 'ordre' else 'Rétroaction'} : {f['grandeur']}")


def _bord(r: QRectF, depuis: QPointF, vers: QPointF) -> QPointF:
    """Point où le segment depuis → vers sort du rectangle r (depuis est dans r)."""
    dx, dy = vers.x() - depuis.x(), vers.y() - depuis.y()
    ts = []
    for t in ((r.left() - depuis.x()) / dx if dx else None, (r.right() - depuis.x()) / dx if dx else None,
              (r.top() - depuis.y()) / dy if dy else None, (r.bottom() - depuis.y()) / dy if dy else None):
        if t is not None and t > 0:
            x, y = depuis.x() + t * dx, depuis.y() + t * dy
            if r.left() - 1e-6 <= x <= r.right() + 1e-6 and r.top() - 1e-6 <= y <= r.bottom() + 1e-6:
                ts.append(t)
    t = min(ts) if ts else 0.0
    return QPointF(depuis.x() + t * dx, depuis.y() + t * dy)


class Vue(QGraphicsView):
    zoom_change = Signal(float)

    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

    def wheelEvent(self, ev):
        f = 1.15 if ev.angleDelta().y() > 0 else 1 / 1.15
        self.zoomer(f)

    def zoomer(self, f: float) -> None:
        s = self.transform().m11() * f
        if 0.05 <= s <= 8.0:
            self.scale(f, f)
            self.zoom_change.emit(self.transform().m11())

    def echelle(self) -> float:
        return self.transform().m11()


class _Effet(QThread):
    fini = Signal(object, str, object)
    erreur = Signal(str)

    def __init__(self, essai, chemin):
        super().__init__()
        self.essai, self.chemin = essai, chemin

    def run(self):
        try:
            r = moteurs.effet_variation(self.essai, self.chemin, 0.10)
            courbes = [moteurs.prediction(self.essai, moteurs.config_modifiee({self.chemin: x})) for x in
                       (r["x"][0], r["x"][2])]
            self.fini.emit(r, self.chemin, courbes)
        except Exception as exc:
            self.erreur.emit(str(exc))


class PageSchema(QWidget):
    ouvrir_constante = Signal(str)            # « modifier » depuis la fiche → page Constantes
    ouvrir_animation = Signal(str)            # « voir l'animation » depuis la fiche → page Animations

    def __init__(self, essais=None):
        super().__init__()
        self.donnees = moteurs.schema()
        self._essais = essais
        self.blocs: dict[str, BlocItem] = {}
        self.fleches: list[FlecheItem] = []
        self.courant = None
        self.sim = None
        self.instant = None
        self._effet = None
        self._constantes = {c["chemin"]: c for c in moteurs.constantes()}
        lay = QVBoxLayout(self)
        haut = QHBoxLayout()
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("rechercher une grandeur, une constante, un bloc… (surligne les blocs)")
        self.recherche.textChanged.connect(self.rechercher)
        self.trouves = QLabel("")
        self.detail = QComboBox()
        self.detail.addItems(["détail : automatique (selon le zoom)", "vue d'ensemble", "sous-blocs"])
        self.detail.currentIndexChanged.connect(lambda *_: self.niveau_de_detail())
        b_tout = QPushButton("Tout voir")
        b_tout.clicked.connect(self.tout_voir)
        b_export = QPushButton("Exporter l'image…")
        b_export.clicked.connect(self._exporter_dialogue)
        for w in (self.recherche, self.trouves, self.detail, b_tout, b_export):
            haut.addWidget(w)
        haut.setStretch(0, 1)
        lay.addLayout(haut)
        calc = QHBoxLayout()
        calc.addWidget(QLabel("Calcul C++ bloc par bloc :"))
        self.piece = QComboBox()
        self.piece.currentIndexChanged.connect(self._nouvelle_piece)
        calc.addWidget(self.piece, 1)
        self.b_lancer = QPushButton("Lancer")
        self.b_lancer.clicked.connect(self.lancer)
        self.b_pause = QPushButton("Pause")
        self.b_pause.clicked.connect(self.pause)
        self.b_suivant = QPushButton("Bloc suivant")
        self.b_suivant.clicked.connect(self.bloc_suivant)
        self.etat_calcul = QLabel("")
        for w in (self.b_lancer, self.b_pause, self.b_suivant, self.etat_calcul):
            calc.addWidget(w)
        lay.addLayout(calc)

        sp = QSplitter(Qt.Horizontal)
        self.scene = QGraphicsScene(self)
        self.scene.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.vue = Vue(self.scene)
        self.vue.zoom_change.connect(lambda *_: self.niveau_de_detail())
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        lg.setContentsMargins(0, 0, 0, 0)
        lg.addWidget(self.vue, 1)
        self.legende = QLabel(self._texte_legende())
        self.legende.setWordWrap(True)
        lg.addWidget(self.legende)
        sp.addWidget(gauche)
        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.fiche = QTextBrowser()
        self.fiche.setOpenLinks(False)
        self.fiche.anchorClicked.connect(self._lien)
        ld.addWidget(self.fiche, 3)
        self.t_const = QTableWidget(0, 4)
        self.t_const.setHorizontalHeaderLabels(["constante", "valeur", "unité", "statut"])
        self.t_const.verticalHeader().setVisible(False)
        self.t_const.setEditTriggers(QTableWidget.NoEditTriggers)
        self.t_const.setSelectionBehavior(QTableWidget.SelectRows)
        self.t_const.horizontalHeader().setStretchLastSection(True)
        ld.addWidget(self.t_const, 1)
        bc = QHBoxLayout()
        self.b_modifier = QPushButton("Modifier dans la page Constantes")
        self.b_modifier.clicked.connect(self._modifier)
        self.b_effet = QPushButton("Effet de ±10 % (C++)")
        self.b_effet.clicked.connect(self.effet_constante)
        self.b_animation = QPushButton("Voir l'animation")
        self.b_animation.clicked.connect(lambda: self.courant and self.blocs[self.courant].b.get("animation")
                                         and self.ouvrir_animation.emit(self.blocs[self.courant].b["animation"]))
        bc.addWidget(self.b_modifier)
        bc.addWidget(self.b_effet)
        bc.addWidget(self.b_animation)
        ld.addLayout(bc)
        import pyqtgraph as pg
        pg.setConfigOptions(background="w", foreground="k", antialias=True)
        self.g = pg.PlotWidget(title="Effet de la constante : −10 % (bleu), référence (noir), +10 % (rouge)")
        self.g.setLabel("bottom", "ε")
        self.g.setLabel("left", "σ (MPa)")
        self.g.getAxis("bottom").enableAutoSIPrefix(False)
        self.g.setMinimumHeight(160)
        ld.addWidget(self.g, 2)
        self.effet = QLabel("")
        self.effet.setWordWrap(True)
        ld.addWidget(self.effet)
        sp.addWidget(droite)
        sp.setSizes([820, 430])
        lay.addWidget(sp, 1)
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(40)
        self.minuteur.timeout.connect(self._tic)
        self.construire()
        self.choisir("boucle")

    # -- construction ------------------------------------------------------------------------------------------
    def construire(self) -> None:
        for b in sorted(self.donnees["blocs"], key=lambda b: b["niveau"]):
            it = BlocItem(b, self)
            self.scene.addItem(it)
            self.blocs[b["id"]] = it
        paires: dict = {}
        for f in self.donnees["fleches"]:
            cle = frozenset((f["de"], f["vers"]))
            k = paires.get(cle, 0)
            paires[cle] = k + 1
            dec = (0, 30, -30, 60, -60)[k % 5]
            frac = (0.5, 0.28, 0.72, 0.4, 0.6)[k % 5] if f["type"] == "ordre" else (0.32, 0.68, 0.5)[k % 3]
            it = FlecheItem(f, self.blocs[f["de"]], self.blocs[f["vers"]], dec, f.get("position", frac))
            self.scene.addItem(it)
            self.fleches.append(it)
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-40, -40, 40, 40))
        self.niveau_de_detail()

    def showEvent(self, ev):
        super().showEvent(ev)
        if self.piece.count() == 0:
            self.remplir()
            QTimer.singleShot(0, self.tout_voir)

    def remplir(self) -> None:
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        self.piece.blockSignals(True)
        self.piece.clear()
        for e in self._essais:
            self.piece.addItem(moteurs.libelle_essai(e))
        self.piece.blockSignals(False)

    def _nouvelle_piece(self, *_) -> None:
        self.minuteur.stop()
        self.sim, self.instant = None, None
        self.allumer(None)
        self.etat_calcul.setText("")

    def tout_voir(self) -> None:
        self.vue.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)
        self.niveau_de_detail()

    def zoomer_sur(self, ident: str) -> None:
        self.vue.fitInView(self.blocs[ident].sceneBoundingRect().adjusted(-30, -30, 30, 30), Qt.KeepAspectRatio)
        self.niveau_de_detail()

    def sous_blocs_visibles(self) -> bool:
        i = self.detail.currentIndex()
        return i == 2 or (i == 0 and self.vue.echelle() >= ECHELLE_SOUS_BLOCS)

    def niveau_de_detail(self) -> None:
        v = self.sous_blocs_visibles()
        for it in self.blocs.values():
            if it.b["niveau"] == 1:
                it.setVisible(v)

    # -- fiche ---------------------------------------------------------------------------------------------------
    def choisir(self, ident: str) -> None:
        self.courant = ident
        b = self.blocs[ident].b
        for it in self.blocs.values():
            it.setSelected(it.b["id"] == ident)
        md = [f"# {b['titre']}", "", f"**Ce qu'il calcule** : {b['calcule']}", ""]
        if b.get("entrees"):
            md.append("**Entrées** : " + ", ".join(b["entrees"]))
        if b.get("sorties"):
            md.append("\n**Sorties** : " + ", ".join(b["sorties"]))
        if b.get("code"):
            md.append(f"\n**Code de la référence** : `{b['code']}`")
        enfants = [x for x in self.donnees["blocs"] if x.get("parent") == ident]
        if enfants:
            md.append("\n**Sous-blocs** : " + ", ".join(f"[{x['titre']}](bloc:{x['id']})" for x in enfants))
        if b.get("parent"):
            p = self.blocs[b["parent"]].b
            md.append(f"\n**Fait partie de** : [{p['titre']}](bloc:{p['id']})")
        fl = [f for f in self.donnees["fleches"] if ident in (f["de"], f["vers"])]
        if fl:
            md.append("\n**Flèches** :\n")
            for f in fl:
                autre = f["vers"] if f["de"] == ident else f["de"]
                sens = "→" if f["de"] == ident else "←"
                md.append(f"- {'ordre' if f['type'] == 'ordre' else 'rétroaction'} {sens} "
                          f"{self.blocs[autre].b['titre']} : {f['grandeur']}")
        for ex in b.get("extraits", []):
            md += ["", f"### Équations et explication — `{ex['fichier']}`, « {ex['section'].lstrip('# ')} »", "",
                   _citation(moteurs.extrait(ex))]
        if not b.get("extraits"):
            md += ["", "*Source : à compléter.*"] if b["niveau"] == 1 else []
        if self.instant is not None and b.get("valeurs"):
            md += ["", f"### Valeurs à t = {self.instant['t_s']:.2f} s ({self.instant['phase']})", ""]
            md += self._valeurs(b)
        self.fiche.setMarkdown("\n".join(md))
        cs = b.get("constantes", [])
        self.t_const.setRowCount(len(cs))
        for i, c in enumerate(cs):
            d = self._constantes.get(c, {})
            for j, x in enumerate((c, f"{d.get('valeur', float('nan')):.6g}" if isinstance(d.get("valeur"), (int, float))
                                   else str(d.get("valeur", "")), d.get("unite", ""), d.get("statut", ""))):
                it = QTableWidgetItem(x)
                if j == 3 and x in COULEURS_STATUT:
                    it.setForeground(QBrush(QColor(COULEURS_STATUT[x])))
                it.setToolTip(d.get("note", ""))
                self.t_const.setItem(i, j, it)
        self.t_const.resizeColumnToContents(0)
        if cs:
            self.t_const.setCurrentCell(0, 0)
        self.b_modifier.setEnabled(bool(cs))
        self.b_effet.setEnabled(bool(cs))
        self.b_animation.setEnabled(bool(b.get("animation")))

    def _valeurs(self, b: dict) -> list[str]:
        noms = {k: (lib, u) for k, lib, u in moteurs.GRANDEURS_COUCHES}
        noms.update({"Tg_C": ("transition vitreuse Tg", "°C"), "sc_MPa": ("seuil d'effondrement σ_c", "MPa"),
                     "eD": ("début de densification ε_D", "—"), "sigma_MPa": ("contrainte σ", "MPa")})
        out = ["| grandeur | face basse | cœur | face haute | min | max |", "|---|---|---|---|---|---|"]
        for k in b["valeurs"]:
            v = self.instant.get(k)
            lib, u = noms.get(k, (k, ""))
            u = "" if u == "—" else f" ({u})"
            if v is None:
                out.append(f"| {lib}{u} | — | — | — | — | — |")
            elif np.ndim(v) == 0:
                out.append(f"| {lib}{u} | {float(v):.4g} | | | | |")
            else:
                a = np.asarray(v, float)
                out.append(f"| {lib}{u} | {a[0]:.4g} | {a[len(a) // 2]:.4g} | {a[-1]:.4g} | {a.min():.4g} | "
                           f"{a.max():.4g} |")
        return out

    def _lien(self, url) -> None:
        t = url.toString()
        if t.startswith("bloc:") and t[5:] in self.blocs:
            self.choisir(t[5:])

    def constante_choisie(self) -> str | None:
        r = self.t_const.currentRow()
        it = self.t_const.item(r, 0) if r >= 0 else None
        return it.text() if it else None

    def _modifier(self) -> None:
        c = self.constante_choisie()
        if c:
            self.ouvrir_constante.emit(c)

    def effet_constante(self) -> None:
        c = self.constante_choisie()
        if self.piece.count() == 0:
            self.remplir()
        if not c or self._effet is not None or not self._essais:
            return
        e = self._essais[max(self.piece.currentIndex(), 0)]
        self._effet = _Effet(e, c)
        self._effet.fini.connect(self._effet_fini)
        self._effet.erreur.connect(self._effet_erreur)
        self.effet.setText("mesure en cours (moteur C++)…")
        self._effet.start()

    def _effet_fini(self, r, chemin, courbes) -> None:
        import pyqtgraph as pg
        self._effet.wait()
        self._effet = None
        e = self._essais[max(self.piece.currentIndex(), 0)]
        ref = moteurs.prediction(e)
        self.g.clear()
        for d, coul in ((courbes[0], "#1f77b4"), (ref, "k"), (courbes[1], "#c0392b")):
            self.g.plot(d["eps"], d["sigma_MPa"], pen=pg.mkPen(coul, width=2))
        from ..constantes.page import texte_variation
        self.derniere_variation = r
        self.effet.setText(f"{chemin} — " + texte_variation(r))

    def _effet_erreur(self, t: str) -> None:
        self._effet.wait()
        self._effet = None
        self.effet.setText(f"<span style='color:#b00'>{t}</span>")

    # -- recherche, légende, export ------------------------------------------------------------------------------
    def rechercher(self, texte: str) -> list[str]:
        t = _sans_accents(texte.strip())
        trouves = []
        for ident, it in self.blocs.items():
            b = it.b
            champ = " ".join([b["titre"], b["calcule"], " ".join(b.get("entrees", [])), " ".join(b.get("sorties", [])),
                              " ".join(b.get("constantes", [])), " ".join(b.get("valeurs", []))]).lower()
            champ += " " + " ".join(f["grandeur"].lower() for f in self.donnees["fleches"] if ident in (f["de"], f["vers"]))
            it.surligne = bool(t) and t in _sans_accents(champ)
            it.appliquer_style()
            if it.surligne:
                trouves.append(ident)
        if t and any(self.blocs[i].b["niveau"] == 1 for i in trouves) and self.detail.currentIndex() == 0:
            self.detail.setCurrentIndex(2)                  # montrer les sous-blocs trouvés
        self.trouves.setText(f"{len(trouves)} bloc(s)" if t else "")
        return trouves

    @staticmethod
    def _texte_legende() -> str:
        st = " ".join(f"<span style='color:{c}'>■ {k}</span>" for k, c in COULEURS_STATUT.items())
        return ("<b>Légende</b> : <span style='color:#1f4e9c'>━━ ordre des calculs</span> · "
                "<span style='color:#d9822b'>╍╍ rétroaction</span> (chaque flèche porte la grandeur échangée) · "
                "<span style='background:#ffd54f'>&nbsp;bloc en cours de calcul&nbsp;</span> · "
                "<span style='color:#e53935'>□ trouvé par la recherche</span> · statut des constantes : " + st +
                " · molette : zoom, glisser : déplacer, double-clic : zoomer sur un bloc.")

    def exporter(self, chemin, echelle: float = 3.0) -> "QImage":
        """Image du schéma entier (sous-blocs compris), echelle × la taille de la scène."""
        avant = {i: it.isVisible() for i, it in self.blocs.items()}
        for it in self.blocs.values():
            it.setVisible(True)
        r = self.scene.sceneRect()
        img = QImage(int(r.width() * echelle), int(r.height() * echelle), QImage.Format_ARGB32)
        img.fill(QColor("white"))
        p = QPainter(img)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.scene.render(p, QRectF(0, 0, img.width(), img.height()), r)
        p.end()
        for i, v in avant.items():
            self.blocs[i].setVisible(v)
        if chemin:
            img.save(str(chemin))
        return img

    def _exporter_dialogue(self) -> None:
        f, _ = QFileDialog.getSaveFileName(self, "Exporter le schéma", "grand_schema.png", "Image PNG (*.png)")
        if f:
            self.exporter(f)

    # -- calcul bloc par bloc ------------------------------------------------------------------------------------
    def _simulation(self):
        if self.piece.count() == 0:
            self.remplir()
        if self.sim is None:
            e = self._essais[max(self.piece.currentIndex(), 0)]
            self.sim = moteurs.simulation(e)
        return self.sim

    def lancer(self) -> None:
        if self.sim is not None and not self.sim.prochain_bloc:
            self.sim = None                                  # calcul terminé : on recommence
        self._simulation()
        self.minuteur.start()

    def pause(self) -> None:
        self.minuteur.stop()
        self._releve()

    def bloc_suivant(self) -> str | None:
        self.minuteur.stop()
        b = self._un_bloc()
        self._releve()
        return b

    def _un_bloc(self) -> str | None:
        sim = self._simulation()
        if not sim.prochain_bloc:
            self.minuteur.stop()
            self.etat_calcul.setText("calcul terminé")
            return None
        b = sim.sous_calcul()
        self.allumer(b)
        return b

    def _tic(self) -> None:
        for _ in range(4):                                   # 4 blocs = un pas de temps par tic
            if self._un_bloc() is None:
                break
        et = self.sim.etat()
        self.etat_calcul.setText(f"t = {et['t_s']:.1f} s ({et['phase']}), σ = {et['sigma_MPa']:.3f} MPa")

    def allumer(self, bloc_calcul: str | None) -> None:
        for it in self.blocs.values():
            a = bloc_calcul is not None and it.b.get("bloc_calcul") == bloc_calcul
            if a != it.actif:
                it.actif = a
                it.appliquer_style()

    def _releve(self) -> None:
        if self.sim is None:
            return
        self.instant = self.sim.etat()
        self.etat_calcul.setText(f"pause à t = {self.instant['t_s']:.2f} s ({self.instant['phase']}) : cliquer sur un "
                                 "bloc pour voir ses valeurs")
        if self.courant:
            self.choisir(self.courant)

    def fermer(self) -> None:
        self.minuteur.stop()
        if self._effet is not None:
            self._effet.wait()


def _sans_accents(t: str) -> str:
    """Recherche insensible à la casse et aux accents (« mecanosorption » trouve « mécanosorptif »)."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _citation(t: str) -> str:
    """Texte repris tel quel, en citation Markdown (lignes d'équation conservées)."""
    return "\n".join("> " + (l if l.strip() else "") for l in t.splitlines())
