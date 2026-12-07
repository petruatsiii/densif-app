"""Fenêtre principale : navigation à gauche, pages à droite."""
from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QMainWindow, QMessageBox, QStackedWidget, QWidget

from . import VERSION, moteurs
from .pages import PAGES, PageAPropos, PageAVenir


class FenetrePrincipale(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Densification du peuplier — {VERSION}")
        self.resize(1200, 780)
        centre = QWidget()
        lay = QHBoxLayout(centre)
        self.navigation = QListWidget()
        self.navigation.setFixedWidth(210)
        self.pile = QStackedWidget()
        self.pages = {}
        for ident, titre, etape, desc in PAGES:
            self.navigation.addItem(titre)
            page = self._page(ident) or PageAVenir(titre, etape, desc)
            self.pages[ident] = page
            self.pile.addWidget(page)
        self.navigation.addItem("À propos")
        self.a_propos = PageAPropos()
        self.pile.addWidget(self.a_propos)
        self.navigation.currentRowChanged.connect(self.pile.setCurrentIndex)
        lay.addWidget(self.navigation)
        lay.addWidget(self.pile, 1)
        self.setCentralWidget(centre)
        self._menus()
        v = moteurs.versions()
        self.statusBar().showMessage(
            f"Moteur C++ {v.moteur_cpp or 'absent'} · modèle {v.modele_cpp or '—'} · référence Python "
            f"{v.reference_python or 'absente'}")
        self.navigation.setCurrentRow(len(PAGES))
        sc, co = self.pages.get("schema"), self.pages.get("constantes")
        if hasattr(sc, "ouvrir_constante") and hasattr(co, "montrer"):
            sc.ouvrir_constante.connect(self.montrer_constante)
        an = self.pages.get("animations")
        if hasattr(sc, "ouvrir_animation") and hasattr(an, "montrer_bloc"):
            sc.ouvrir_animation.connect(self.montrer_animation)
        su = self.pages.get("suivi")
        if hasattr(sc, "allumer") and hasattr(su, "bloc_actif"):        # suivi du calcul → bloc allumé du schéma
            su.bloc_actif.connect(lambda b: sc.allumer(b or None))

    def montrer_animation(self, bloc: str) -> None:
        """Depuis le grand schéma : ouvre l'animation attachée au bloc."""
        ids = [i for i, *_ in PAGES]
        self.navigation.setCurrentRow(ids.index("animations"))
        self.pages["animations"].montrer_bloc(bloc)

    def montrer_constante(self, chemin: str) -> None:
        """Depuis le grand schéma : ouvre la page Constantes sur la constante demandée."""
        ids = [i for i, *_ in PAGES]
        self.navigation.setCurrentRow(ids.index("constantes"))
        self.pages["constantes"].montrer(chemin)

    @staticmethod
    def _page(ident: str):
        """Pages réalisées (les autres affichent l'étape du plan où elles arrivent)."""
        if ident == "suivi":
            from .suivi import PageSuivi
            return PageSuivi()
        if ident == "simulateur":
            from .simulateur import PageSimulateur
            return PageSimulateur()
        if ident == "interieur":
            from .interieur import PageInterieur
            return PageInterieur()
        if ident == "constantes":
            from .constantes import PageConstantes
            return PageConstantes()
        if ident == "validation":
            from .validation import PageValidation
            return PageValidation()
        if ident == "schema":
            from .schema import PageSchema
            return PageSchema()
        if ident == "animations":
            from .animations import PageAnimations
            return PageAnimations()
        if ident == "donnees":
            from .donnees import PageDonnees
            return PageDonnees()
        return None

    def closeEvent(self, ev):
        for p in self.pages.values():
            if hasattr(p, "fermer"):
                p.fermer()
        super().closeEvent(ev)

    def _menus(self) -> None:
        m = self.menuBar().addMenu("&Fichier")
        q = QAction("Quitter", self)
        q.triggered.connect(self.close)
        m.addAction(q)
        maj = self.menuBar().addMenu("&Mises à jour")
        inst = QAction("Installer une mise à jour…", self)
        inst.setEnabled(False)          # J11
        inst.setToolTip("Disponible à l'étape J11")
        maj.addAction(inst)
        aide = self.menuBar().addMenu("&Aide")
        ap = QAction("À propos", self)
        ap.triggered.connect(lambda: self.navigation.setCurrentRow(len(PAGES)))
        aide.addAction(ap)

    def erreur(self, texte: str) -> None:
        QMessageBox.critical(self, "Erreur", texte)
