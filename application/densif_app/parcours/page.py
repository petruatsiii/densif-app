"""Le parcours du modèle (refonte R2, remplace le grand schéma J7).

Un pas de temps raconté station par station (contenu/parcours/stations.json) : pour chaque station, la question
qu'elle résout, ce qu'elle reçoit (et de quelle station), ce qu'elle calcule, ce qu'elle transmet, avec les valeurs
de la pièce suivie à l'instant choisi. Toutes les valeurs viennent du relevé C++ (Simulation.etat() après chaque
pas, moteurs.releve_interieur), de l'ouverture C++ (etat_ouverture, ouverture_complete) ou de la prévision C++ ;
l'interface ne fait que les montrer. Les détails (extraits de MODELE_PHYSIQUE.md, constantes, code) sont repliés."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QSizePolicy, QSlider, QTableWidget, QTableWidgetItem,
                               QTextBrowser, QToolButton, QVBoxLayout, QWidget)

from .. import moteurs, theme
from ..explications import enrichir, relier_infobulles
from ..piece_active import piece_active
from ..ui import bouton, carte, page_defilante, texte
from ..vue_piece import VuePiece

COULEUR_DOMAINE = {"chaleur": theme.CHALEUR, "eau": theme.EAU, "bois": theme.BOIS, "meca": theme.MECA}

# libellé court et unité des grandeurs du relevé
GRANDEURS = {k: (lib, u) for k, lib, u in moteurs.GRANDEURS_COUCHES}
GRANDEURS.update({"Tg_C": ("transition vitreuse Tg", "°C"), "sc_MPa": ("contrainte d'effondrement σ_c", "MPa"),
                  "eD": ("début de la densification ε_D", "—"), "sigma_MPa": ("contrainte σ", "MPa")})
PAR_COUCHE = set(GRANDEURS) - {"sigma_MPa"}


def _fmt(x: float, unite: str = "") -> str:
    if x is None or not np.isfinite(x):
        return "—"
    a = abs(x)
    s = f"{x:.0f}" if a >= 100 else f"{x:.1f}" if a >= 10 else f"{x:.2f}" if a >= 0.1 else f"{x:.3f}"
    return s if unite in ("", "—") else f"{s} {unite}"


class LigneStations(QWidget):
    """Les stations sur une ligne verticale (comme un plan de métro), la boucle 1 → 7 dessinée à gauche."""
    choisie = Signal(int)

    def __init__(self, stations: list[dict]):
        super().__init__()
        self.stations = stations
        self.courante = 0
        self.setFixedWidth(250)
        self.setMinimumHeight(60 + 46 * len(stations))
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def _y(self, i: int) -> float:
        return 34 + i * 46

    def mousePressEvent(self, ev):
        i = int(round((ev.position().y() - 34) / 46))
        if 0 <= i < len(self.stations):
            self.choisie.emit(i)

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        x = 46
        # ligne et boucle d'un pas de temps (stations 1 à 7)
        p.setPen(QPen(QColor(theme.LIGNE), 3))
        p.drawLine(x, int(self._y(0)), x, int(self._y(len(self.stations) - 1)))
        y1, y7 = self._y(1), self._y(7)
        p.setPen(QPen(QColor(theme.DISCRET), 1.4, Qt.DashLine))
        p.drawLine(18, int(y1), x - 12, int(y1))
        p.drawLine(18, int(y1), 18, int(y7))
        p.drawLine(18, int(y7), x - 12, int(y7))
        p.setPen(QPen(QColor(theme.DISCRET), 1.4))
        p.drawLine(x - 16, int(y1) - 4, x - 12, int(y1))
        p.drawLine(x - 16, int(y1) + 4, x - 12, int(y1))
        f = QFont(self.font())
        f.setPointSizeF(8)
        p.setFont(f)
        p.save()
        p.translate(11, (y1 + y7) / 2)
        p.rotate(-90)
        p.drawText(QRectF(-70, -6, 140, 12), Qt.AlignCenter, "un pas de temps, répété")
        p.restore()
        for i, s in enumerate(self.stations):
            y = self._y(i)
            c = QColor(COULEUR_DOMAINE.get(s["domaine"], theme.MECA))
            actif = i == self.courante
            r = 13 if actif else 10
            p.setPen(QPen(c, 2.5))
            p.setBrush(c if actif else QColor(theme.SURFACE))
            p.drawEllipse(QRectF(x - r, y - r, 2 * r, 2 * r))
            f.setPointSizeF(8.5 if not actif else 9)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor("#ffffff") if actif else c)
            p.drawText(QRectF(x - r, y - r, 2 * r, 2 * r), Qt.AlignCenter, str(s["numero"]))
            f.setPointSizeF(10.5 if actif else 10)
            f.setBold(actif)
            p.setFont(f)
            p.setPen(QColor(theme.ENCRE) if actif else QColor(theme.DISCRET))
            p.drawText(QRectF(x + 22, y - 10, self.width() - x - 26, 20), Qt.AlignVCenter | Qt.AlignLeft, s["titre"])
        p.end()


class PageParcours(QWidget):
    ouvrir_animation = Signal(str)
    ouvrir_constante = Signal(str)

    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self.contenu_parcours = moteurs.parcours()
        self.stations = self.contenu_parcours["stations"]
        self.d = None                  # relevé C++ de la pièce suivie
        self.i_t = 0                   # instant choisi (indice du relevé)
        self.courante = 0
        self.valeurs_affichees: dict = {}     # (station, clé, position) → valeur montrée (tests)
        self._ouverture = None
        self._prevision = None

        racine = QHBoxLayout(self)
        racine.setContentsMargins(0, 0, 0, 0)
        racine.setSpacing(0)
        gauche = QWidget()
        gauche.setStyleSheet(f"background: {theme.SURFACE}; border-right: 1px solid {theme.LIGNE};")
        lg = QVBoxLayout(gauche)
        lg.setContentsMargins(10, 18, 10, 14)
        t = texte("Le parcours du modèle", "sous_titre")
        t.setStyleSheet("border: none; padding-left: 8px;")
        lg.addWidget(t)
        self.ligne = LigneStations(self.stations)
        self.ligne.setStyleSheet("border: none;")
        self.ligne.choisie.connect(self.choisir)
        lg.addWidget(self.ligne, 1)
        note = texte(self.contenu_parcours["ordre_cpp"], "etiquette")
        note.setStyleSheet("border: none; padding: 0 8px;")
        lg.addWidget(note)
        racine.addWidget(gauche)

        droite = QWidget()
        ld = QVBoxLayout(droite)
        ld.setContentsMargins(0, 0, 0, 0)
        ld.setSpacing(0)
        ld.addWidget(self._barre_temps())
        corps = QWidget()
        self.corps = QVBoxLayout(corps)
        self.corps.setContentsMargins(32, 22, 32, 26)
        self.corps.setSpacing(14)
        self._construire_station()
        ld.addWidget(page_defilante(corps), 1)
        racine.addWidget(droite, 1)

        self.piece.releve_pret.connect(self._releve)
        self.piece.changee.connect(self._piece_changee)
        self.piece.releve_erreur.connect(lambda t: self.etat_calcul.setText(f"erreur du moteur : {t}"))

    # -- barre du temps --------------------------------------------------------------------------------------------
    def _barre_temps(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background: {theme.SURFACE_DOUCE}; border-bottom: 1px solid {theme.LIGNE};")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(32, 8, 32, 8)
        lay.addWidget(texte("Instant :", retour=False))
        self.b_moins = bouton("◂", action=lambda: self.regler_instant(self.i_t - 1))
        self.curseur = QSlider(Qt.Horizontal)
        self.curseur.valueChanged.connect(self.regler_instant)
        self.b_plus = bouton("▸", action=lambda: self.regler_instant(self.i_t + 1))
        self.texte_t = texte("", retour=False)
        self.texte_t.setMinimumWidth(170)
        self.reperes = {}
        for k, lib in (("mise_en_place", "fin de la pose"), ("charge", "fin de charge"), ("maintien", "fin du maintien")):
            b = bouton(lib, action=lambda _=False, k=k: self.aller_fin_phase(k))
            self.reperes[k] = b
        self.etat_calcul = texte("", "etiquette", retour=False)
        for x in (self.b_moins, self.curseur, self.b_plus, self.texte_t, *self.reperes.values(), self.etat_calcul):
            lay.addWidget(x)
        lay.setStretch(2, 1)
        return w

    # -- squelette d'une station --------------------------------------------------------------------------------
    def _construire_station(self) -> None:
        c = self.corps
        self.surtitre = texte("", "etiquette", retour=False)
        c.addWidget(self.surtitre)
        self.question = texte("", "question")
        c.addWidget(self.question)
        self.simple = texte("", riche=True)
        self.simple.setStyleSheet("font-size: 11pt;")
        relier_infobulles(self.simple)
        c.addWidget(self.simple)

        grille = QGridLayout()
        grille.setHorizontalSpacing(14)
        self.cartes = {}
        for j, (cle, titre) in enumerate((("recu", "Ce qu'elle reçoit"), ("calcule", "Ce qu'elle calcule"),
                                          ("transmis", "Ce qu'elle transmet"))):
            f, l = carte()
            l.addWidget(texte(titre.upper(), "etiquette", retour=False))
            zone = QVBoxLayout()
            zone.setSpacing(8)
            l.addLayout(zone)
            l.addStretch(1)
            self.cartes[cle] = zone
            grille.addWidget(f, 0, j)
        c.addLayout(grille)

        # équations de la station, chaque terme expliqué (demande de l'utilisateur, 07/12/2026)
        self.titre_eq = texte("LES ÉQUATIONS DE CETTE STATION", "etiquette", retour=False)
        c.addWidget(self.titre_eq)
        self.zone_eq = QVBoxLayout()
        self.zone_eq.setSpacing(12)
        c.addLayout(self.zone_eq)

        graphes = QHBoxLayout()
        graphes.setSpacing(14)
        fg, lg = carte()
        import pyqtgraph as pg
        theme.options_graphes()
        self.graphe = pg.PlotWidget()
        theme.styler_graphe(self.graphe, "")
        self.graphe.setMinimumHeight(290)
        self.graphe.getAxis("bottom").enableAutoSIPrefix(False)
        self.graphe.getAxis("left").enableAutoSIPrefix(False)
        lg.addWidget(self.graphe)
        self.lecture_graphe = texte("", "etiquette")
        lg.addWidget(self.lecture_graphe)
        graphes.addWidget(fg, 3)
        fv, lv = carte()
        lv.addWidget(texte("La pièce à cet instant", "etiquette", retour=False))
        self.vue = VuePiece(250)
        lv.addWidget(self.vue, 1)
        self.carte_vue = fv
        graphes.addWidget(fv, 2)
        c.addLayout(graphes)

        nav = QHBoxLayout()
        self.b_prec = bouton("◂ station précédente", action=lambda: self.choisir(self.courante - 1))
        self.zone_anim = QHBoxLayout()
        self.b_suiv = bouton("station suivante ▸", "primaire", lambda: self.choisir(self.courante + 1))
        nav.addWidget(self.b_prec)
        nav.addStretch(1)
        nav.addLayout(self.zone_anim)
        nav.addWidget(self.b_suiv)
        c.addLayout(nav)

        self.b_details = QToolButton()
        self.b_details.setText("▸ Pour aller plus loin : texte complet de la documentation, constantes, code")
        self.b_details.setCheckable(True)
        self.b_details.toggled.connect(self._details)
        c.addWidget(self.b_details)
        self.details = QWidget()
        ld = QVBoxLayout(self.details)
        ld.setContentsMargins(0, 0, 0, 0)
        self.extraits = QTextBrowser()
        self.extraits.setMinimumHeight(260)
        self.extraits.document().setDocumentMargin(12)
        ld.addWidget(texte("Équations et explication (repris tels quels de MODELE_PHYSIQUE.md)", "etiquette"))
        ld.addWidget(self.extraits)
        ld.addWidget(texte("Constantes de la station (double-clic : ouvrir dans « Constantes et briques »)", "etiquette"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["constante", "valeur", "unité", "statut"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setMinimumHeight(180)
        self.table.cellDoubleClicked.connect(self._constante)
        ld.addWidget(self.table)
        self.code = texte("", "etiquette")
        ld.addWidget(self.code)
        self.details.setVisible(False)
        c.addWidget(self.details)
        c.addStretch(1)

    # -- données ---------------------------------------------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if self.d is None:
            d = self.piece.releve()
            if d is not None:
                self._releve(d)
            else:
                self.etat_calcul.setText("calcul de la pièce suivie (moteur C++)…")
                self.choisir(self.courante)

    def _piece_changee(self, _e) -> None:
        self.d, self._ouverture, self._prevision = None, None, None
        if self.isVisible():
            self.etat_calcul.setText("calcul de la pièce suivie (moteur C++)…")
            self.piece.releve()
        self.choisir(self.courante)

    def _releve(self, d) -> None:
        self.d = d
        self.etat_calcul.setText("")
        n = len(d["t_s"])
        self.curseur.blockSignals(True)
        self.curseur.setRange(0, n - 1)
        self.curseur.blockSignals(False)
        for k, b in self.reperes.items():
            b.setVisible(k in d["phase"])
        self.i_t = self._fin_phase("charge")
        self.curseur.blockSignals(True)
        self.curseur.setValue(self.i_t)
        self.curseur.blockSignals(False)
        self.choisir(self.courante)

    def charger_bloquant(self) -> None:
        """Pour les tests : relevé calculé tout de suite."""
        self._releve(self.piece.releve_bloquant())

    def _fin_phase(self, phase: str) -> int:
        idx = [i for i, p in enumerate(self.d["phase"]) if p == phase]
        return idx[-1] if idx else len(self.d["t_s"]) - 1

    def aller_fin_phase(self, phase: str) -> None:
        if self.d is not None:
            self.regler_instant(self._fin_phase(phase))

    def regler_instant(self, i: int) -> None:
        if self.d is None:
            return
        i = min(max(int(i), 0), len(self.d["t_s"]) - 1)
        self.i_t = i
        if self.curseur.value() != i:
            self.curseur.blockSignals(True)
            self.curseur.setValue(i)
            self.curseur.blockSignals(False)
        self.afficher()

    # -- navigation ------------------------------------------------------------------------------------------------
    def choisir(self, i: int) -> None:
        if not 0 <= i < len(self.stations):
            return
        self.courante = i
        self.ligne.courante = i
        self.ligne.update()
        self.afficher()

    def station(self) -> dict:
        return self.stations[self.courante]

    def boutons_animation(self) -> list:
        return [self.zone_anim.itemAt(i).widget() for i in range(self.zone_anim.count())]

    def _constante(self, ligne: int, _col: int) -> None:
        it = self.table.item(ligne, 0)
        if it is not None:
            self.ouvrir_constante.emit(it.data(Qt.UserRole))

    def _details(self, ouvert: bool) -> None:
        self.details.setVisible(ouvert)
        self.b_details.setText(("▾" if ouvert else "▸") + " Pour aller plus loin : texte complet de la documentation, "
                                                          "constantes, code")

    # -- affichage -------------------------------------------------------------------------------------------------
    def _valeur(self, cle: str, pos: str) -> float | None:
        """Valeur du relevé à l'instant choisi : pos = "bas" (couche 0, plateau fixe), "coeur", "haut", ou "" pour
        une grandeur globale (σ)."""
        if self.d is None or cle not in self.d:
            return None
        v = self.d[cle][self.i_t]
        if cle not in PAR_COUCHE:
            x = float(v)
        else:
            n = len(v)
            x = float(v[{"bas": 0, "coeur": n // 2, "haut": n - 1}[pos]])
        self.valeurs_affichees[(self.courante, cle, pos)] = x
        return x

    def _resume(self, cle: str | None) -> str:
        if cle is None or self.d is None or cle not in self.d:
            return ""
        lib, u = GRANDEURS.get(cle, (cle, ""))
        if cle not in PAR_COUCHE:
            return f"<b>{_fmt(self._valeur(cle, ''), u)}</b>"
        b, c, h = (self._valeur(cle, p) for p in ("bas", "coeur", "haut"))
        uu = "" if u in ("", "—") else f" {u}"
        return (f"face du bas <b>{_fmt(b)}</b> · cœur <b>{_fmt(c)}</b> · face du haut <b>{_fmt(h)}</b>{uu}")

    def _vider(self, zone) -> None:
        while zone.count():
            it = zone.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _element(self, zone, titre_html: str, valeur_html: str = "", vers: int | None = None,
                 fleche: str = "→") -> None:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(1)
        if vers is not None:
            s = self.stations[vers]
            b = bouton(f"{fleche} {s['numero']} · {s['titre']}", "lien",
                       lambda _=False, j=vers: self.choisir(j))
            b.setStyleSheet(f"color: {COULEUR_DOMAINE.get(s['domaine'], theme.MECA)}; font-weight: 600;")
            l.addWidget(b)
        t = texte(titre_html, riche=True)
        relier_infobulles(t)
        l.addWidget(t)
        if valeur_html:
            v = texte(valeur_html, riche=True)
            v.setStyleSheet(f"color: {theme.ENCRE};")
            l.addWidget(v)
        zone.addWidget(w)

    def afficher(self) -> None:
        s = self.station()
        coul = COULEUR_DOMAINE.get(s["domaine"], theme.MECA)
        self.surtitre.setText(f"STATION {s['numero']} · {s['titre'].upper()}")
        self.surtitre.setStyleSheet(f"color: {coul}; font-weight: 600; font-size: 9pt;")
        self.question.setText(s["question"])
        self.simple.setText(enrichir(s["simple"]))
        self.b_prec.setEnabled(self.courante > 0)
        self.b_suiv.setEnabled(self.courante < len(self.stations) - 1)
        self._vider(self.zone_anim)
        from ..animations import ANIMATIONS
        titres = {a.bloc: a.titre for a in ANIMATIONS}
        for a in s["animations"]:
            b = bouton(f"Animation : {titres.get(a, a).split(' : ')[0].split(',')[0]}",
                       action=lambda _=False, a=a: self.ouvrir_animation.emit(a))
            b.setToolTip(titres.get(a, a))
            self.zone_anim.addWidget(b)
        if self.d is not None:
            t, ph = self.d["t_s"][self.i_t], self.d["phase"][self.i_t]
            self.texte_t.setText(f"t = {t:.1f} s · {ph.replace('_', ' ')}")
        # cartes reçu / calculé / transmis
        for cle in ("recu", "calcule", "transmis"):
            self._vider(self.cartes[cle])
        for r in s["recu"]:
            self._element(self.cartes["recu"], enrichir(r["grandeur"]), self._resume(r.get("cle")), vers=r["de"],
                          fleche="←")
        for r in s["calcule"]:
            self._element(self.cartes["calcule"], enrichir(r["grandeur"]), self._resume(r.get("cle")))
        for r in s["transmis"]:
            self._element(self.cartes["transmis"], enrichir(r["grandeur"]), "", vers=r["vers"])
        if not s["recu"] and s["id"] != "piece":
            self._element(self.cartes["recu"], "<i>rien : c'est le point de départ</i>")
        if s["id"] == "piece":
            self._conditions()
        if not s["calcule"] and s["id"] != "piece":
            self._element(self.cartes["calcule"], "<i>rien : on compare</i>")
        if not s["transmis"]:
            self._element(self.cartes["transmis"], "<i>fin du parcours</i>")
        if s["id"] == "ouvrir":
            self._ouvrir()
        # équations, puis graphe et pièce
        self._equations(s)
        self._graphe(s)
        # détails
        ex = []
        for e in s["extraits"]:
            ex.append(f"**{e['section'].lstrip('# ')}**\n\n" + moteurs.extrait(e))
        self.extraits.setMarkdown("\n\n---\n\n".join(ex) if ex else "*Pas d'équation propre à cette station.*")
        cons = {c["chemin"]: c for c in moteurs.constantes()}
        self.table.setRowCount(0)
        for ch in s["constantes"]:
            c = cons.get(ch)
            if c is None:
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            it = QTableWidgetItem(moteurs.nom_constante(ch))
            it.setData(Qt.UserRole, ch)
            it.setToolTip(ch)
            self.table.setItem(r, 0, it)
            self.table.setItem(r, 1, QTableWidgetItem(f"{c['valeur']:g}" if isinstance(c["valeur"], (int, float))
                                                       else str(c["valeur"])))
            self.table.setItem(r, 2, QTableWidgetItem(c["unite"]))
            st = QTableWidgetItem(f"{c['statut']} · {moteurs.STATUTS.get(c['statut'], '')}")
            st.setForeground(QColor(theme.STATUT.get(c["statut"], theme.DISCRET)))
            self.table.setItem(r, 3, st)
        self.table.resizeColumnToContents(0)
        self.code.setText("Code de la référence : " + " ; ".join(s["code"]) if s["code"] else "")

    def _equations(self, s: dict) -> None:
        from ..equations import image
        self._vider(self.zone_eq)
        self.titre_eq.setVisible(bool(s["equations"]))
        cons = {c["chemin"]: c for c in moteurs.constantes()}
        coul = COULEUR_DOMAINE.get(s["domaine"], theme.MECA)
        for k, eq in enumerate(s["equations"]):
            f, l = carte()
            f.setObjectName("equation")
            haut = QHBoxLayout()
            num = texte(f"({s['numero']}.{k + 1})", "etiquette", retour=False)
            num.setStyleSheet(f"color: {coul}; font-weight: 600;")
            haut.addWidget(num)
            haut.addSpacing(8)
            rendu = texte("", retour=False)
            rendu.setPixmap(image(eq["latex"], 17))
            haut.addWidget(rendu)
            haut.addStretch(1)
            l.addLayout(haut)
            l.addWidget(texte(eq["lecture"]))
            g = QGridLayout()
            g.setHorizontalSpacing(14)
            g.setVerticalSpacing(5)
            for j, tete in enumerate(("terme", "ce que c'est", "valeur à cet instant", "vient de")):
                g.addWidget(texte(tete.upper(), "etiquette", retour=False), 0, j)
            for i, terme in enumerate(eq["termes"], start=1):
                sym = texte("", retour=False)
                sym.setPixmap(image(terme["symbole"], 12.5, coul))
                g.addWidget(sym, i, 0, Qt.AlignLeft | Qt.AlignVCenter)
                sens = texte(enrichir(terme["sens"]), riche=True)
                relier_infobulles(sens)
                g.addWidget(sens, i, 1)
                val = ""
                if terme.get("cle"):
                    val = self._resume(terme["cle"]) or "<i>calcul de la pièce…</i>"
                elif terme.get("constante") in cons:
                    c = cons[terme["constante"]]
                    v = c["valeur"]
                    self.valeurs_affichees[(self.courante, "constante:" + c["chemin"], "")] = v
                    u = "" if c["unite"] in ("", "-", "—") else f" {c['unite']}"
                    val = (f"<b>{v:g}{u}</b> <span style='color:{theme.STATUT.get(c['statut'], theme.DISCRET)}'>"
                           f"{c['statut']}</span>")
                g.addWidget(texte(val or "<span style='color:%s'>—</span>" % theme.DISCRET, riche=True), i, 2)
                if terme.get("de") is not None and terme["de"] != s["numero"]:
                    st = self.stations[terme["de"]]
                    b = bouton(f"← {st['numero']} · {st['titre']}", "lien",
                               lambda _=False, j=terme["de"]: self.choisir(j))
                    b.setStyleSheet(f"color: {COULEUR_DOMAINE.get(st['domaine'], theme.MECA)}; font-weight: 600;")
                    g.addWidget(b, i, 3)
                elif terme.get("constante") in cons:
                    b = bouton(moteurs.nom_constante(terme["constante"]), "lien",
                               lambda _=False, ch=terme["constante"]: self.ouvrir_constante.emit(ch))
                    b.setToolTip("Ouvrir dans « Constantes et briques » : source, statut, effet d'une variation")
                    g.addWidget(b, i, 3)
                elif terme.get("cle"):
                    g.addWidget(texte("calculé ici", "etiquette"), i, 3)
            g.setColumnStretch(1, 3)
            g.setColumnStretch(2, 2)
            g.setColumnStretch(3, 1)
            l.addLayout(g)
            src = moteurs.extrait(eq["source"]).strip()
            ou = eq["source"]["section"].lstrip("# ").split(" (")[0]
            pied = texte(f"Écrite ainsi dans {eq['source']['fichier']}, § {ou} : « {src} »", "etiquette")
            pied.setStyleSheet(f"color: {theme.DISCRET}; font-size: 8.5pt;")
            l.addWidget(pied)
            self.zone_eq.addWidget(f)

    def _conditions(self) -> None:
        e = self.piece.essai()
        zone = self.cartes["calcule"]
        lignes = []
        for k, lib, u in moteurs.CONDITIONS:
            v = moteurs.conditions_de(e)[k]
            uu = "" if u == "—" else f" {u}"
            lignes.append(f"{lib} : <b>{_fmt(float(v))}{uu}</b>")
        self._element(zone, "<i>rien : on part des mesures de la pièce et du protocole</i>")
        self._element(self.cartes["recu"], "<b>les mesures de la pièce et le protocole de la presse</b>")
        self._element(self.cartes["recu"], "<br>".join(lignes))

    def _ouvrir(self) -> None:
        import densif_core
        if self._ouverture is None:
            e, cfg = self.piece.essai(), moteurs.configuration()
            et = densif_core.etat_ouverture(e, cfg)
            self._ouverture = (et, densif_core.ouverture_complete(e, et, cfg))
        et, oc = self._ouverture
        z = self.cartes["calcule"]
        self._vider(z)
        for lib, v in (("recouvrance pendant la remontée (instantanée)", oc["instantane_mm"]),
                       ("recouvrance pendant le suivi (différée)", oc["differe_suivi_mm"]),
                       ("épaisseur après sortie", oc["epaisseur_apres_mm"])):
            self.valeurs_affichees[(self.courante, lib, "")] = float(v)
            self._element(z, lib, f"<b>{_fmt(float(v), 'mm')}</b>")
        self.valeurs_affichees[(self.courante, "sigma_ouv_MPa", "")] = float(et["sigma_ouv_MPa"])
        self._element(self.cartes["recu"], "contrainte à l'ouverture", f"<b>{_fmt(float(et['sigma_ouv_MPa']), 'MPa')}</b>")

    def _graphe(self, s: dict) -> None:
        import pyqtgraph as pg
        g = self.graphe
        g.clear()
        g.setTitle("")
        self._legende_vide()
        self.lecture_graphe.setText("")
        coul = COULEUR_DOMAINE.get(s["domaine"], theme.MECA)
        self.carte_vue.setVisible(bool(s["profil"]) or s["id"] in ("piece",))
        if s["id"] == "comparer":
            self._comparer()
            return
        if s["id"] == "ouvrir":
            if self._ouverture is not None:
                oc = self._ouverture[1]
                theme.styler_graphe(g, "Ce que le bois reprend pendant le suivi à 200 N")
                g.setLabel("bottom", "temps depuis le début du suivi (s)")
                g.setLabel("left", "recouvrance (mm)")
                g.plot(oc["suivi_t_s"], oc["suivi_delta_mm"], pen=pg.mkPen(coul, width=2.5))
            return
        if self.d is None:
            theme.styler_graphe(g, "calcul de la pièce suivie…")
            return
        z = np.asarray(self.d["z0_mm"])
        i = self.i_t
        if s["profil"]:
            k0 = s["profil"][0]
            lib, u = GRANDEURS.get(k0, (k0, ""))
            theme.styler_graphe(g, "Dans l'épaisseur de la pièce, à cet instant")
            g.setLabel("bottom", "position dans l'épaisseur initiale (mm, depuis le plateau du bas)")
            g.setLabel("left", lib if u in ("", "—") else f"{lib} ({u})")
            styles = [Qt.SolidLine, Qt.DashLine]
            for j, k in enumerate(s["profil"]):
                lib_k, u_k = GRANDEURS.get(k, (k, ""))
                g.plot(z, self.d[k][i], pen=pg.mkPen(coul if j == 0 else theme.DISCRET, width=2.5 - j,
                                                      style=styles[j % 2]), name=lib_k)
            if s["id"] == "cellules":
                sig = float(self.d["sigma_MPa"][i])
                g.addItem(pg.InfiniteLine(pos=sig, angle=0, pen=pg.mkPen(theme.MECA, width=1.5, style=Qt.DashLine),
                                          label=f"σ = {sig:.2f} MPa", labelOpts={"position": 0.1, "color": theme.MECA}))
                self.lecture_graphe.setText("Les couches dont σ_c est sous la contrainte σ (pointillés) s'effondrent.")
            if s["id"] == "ramollir":
                g.addItem(pg.InfiniteLine(pos=0, angle=0, pen=pg.mkPen(theme.DISCRET, width=1, style=Qt.DashLine)))
                self.lecture_graphe.setText("Au-dessus de zéro, la paroi est molle (caoutchoutique) ; en dessous, "
                                            "elle est vitreuse.")
            v = np.asarray(self.d[k0][i], float)
            tout = np.asarray(self.d[k0], float)
            lo, hi = (float(np.nanmin(tout)), float(np.nanmax(tout))) if np.isfinite(tout).any() else (0.0, 1.0)
            ech = {"chaleur": "chaleur", "eau": "eau", "bois": "bois"}.get(s["domaine"], "meca")
            self.vue.regler(self.d["h_mm"][i], v, self.d["e0_mm"], lo, hi, ech, f"{lib}" + ("" if u in ("", "—")
                            else f" ({u})"), plateau_haut=self.d["phase"][i] != "mise_en_place",
                            note=f"t = {self.d['t_s'][i]:.1f} s")
        else:
            theme.styler_graphe(g, "La contrainte pendant l'essai")
            g.setLabel("bottom", "temps (s)")
            g.setLabel("left", "σ (MPa)")
            g.plot(self.d["t_s"], self.d["sigma_MPa"], pen=pg.mkPen(theme.MECA, width=2))
            g.addItem(pg.InfiniteLine(pos=float(self.d["t_s"][i]), angle=90, pen=pg.mkPen(theme.ACCENT, width=1)))
            self.vue.regler(self.d["h_mm"][i], None, self.d["e0_mm"], 0, 1, "bois", "",
                            plateau_haut=self.d["phase"][i] != "mise_en_place", note=f"t = {self.d['t_s'][i]:.1f} s")

    def _legende_vide(self) -> None:
        """Une seule légende par graphique, vidée à chaque station (la retirer de la scène laissait sous Windows des
        objets Qt détruits que pyqtgraph réutilisait ensuite)."""
        lg = self.graphe.plotItem.legend
        if lg is None:
            self.graphe.addLegend(offset=(-10, 10))
        else:
            lg.clear()

    def _comparer(self) -> None:
        import pyqtgraph as pg
        e = self.piece.essai()
        if self._prevision is None:
            self._prevision = (moteurs.prediction(e), moteurs.mesures(e))
        p, m = self._prevision
        g = self.graphe
        theme.styler_graphe(g, "Courbe de charge : prévision et mesure")
        g.setLabel("bottom", "écrasement du bois ε")
        g.setLabel("left", "σ (MPa)")
        g.plot(p["eps"], p["sigma_MPa"], pen=pg.mkPen(theme.PREVISION, width=2.5), name="prévision du modèle")
        z = self.cartes["calcule"]
        self._vider(z)
        if m is not None:
            g.plot(m["eps"], m["sigma_MPa"], pen=pg.mkPen(theme.MESURE, width=2), name="mesure de la presse")
        lignes = [("contrainte en fin de charge, prévue", float(p["sigma_MPa"][-1]), "MPa"),
                  ("épaisseur après sortie, prévue", float(p["e_apres_mm"]), "mm")]
        if m is not None:
            lignes.insert(1, ("contrainte maximale, mesurée", float(np.max(m["sigma_MPa"])), "MPa"))
            if m["e_apres_mm"] is not None:
                lignes.append(("épaisseur après sortie, mesurée", float(m["e_apres_mm"]), "mm"))
        for lib, v, u in lignes:
            self.valeurs_affichees[(self.courante, lib, "")] = v
            self._element(z, lib, f"<b>{_fmt(v, u)}</b>")

    def fermer(self) -> None:
        pass


__all__ = ["PageParcours", "LigneStations"]
