"""Fenêtre principale (refonte R1) : en-tête avec la pièce active, navigation en trois niveaux à gauche
(Découvrir, Comprendre, Approfondir), pages à droite. L'application s'ouvre sur l'Accueil."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
                               QStackedWidget, QVBoxLayout, QWidget)

from . import VERSION, moteurs
from .pages import NIVEAUX, PAGES, PageAPropos, PageAVenir
from .piece_active import piece_active


class FenetrePrincipale(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Densification du peuplier — {VERSION}")
        self.resize(1360, 860)
        self.piece = piece_active()
        centre = QWidget()
        centre.setObjectName("centre")
        racine = QHBoxLayout(centre)
        racine.setContentsMargins(0, 0, 0, 0)
        racine.setSpacing(0)

        # navigation
        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        self.navigation.setFixedWidth(230)
        self.navigation.setFocusPolicy(Qt.NoFocus)
        racine.addWidget(self.navigation)

        droite = QWidget()
        ld = QVBoxLayout(droite)
        ld.setContentsMargins(0, 0, 0, 0)
        ld.setSpacing(0)
        ld.addWidget(self._entete())
        self.pile = QStackedWidget()
        self.pile.setObjectName("pile")
        ld.addWidget(self.pile, 1)
        racine.addWidget(droite, 1)

        self.pages: dict[str, QWidget] = {}
        self._ligne_de: dict[str, int] = {}          # page → ligne de la navigation
        self._page_de_ligne: dict[int, str] = {}
        niveau_courant = None
        for ident, titre, niveau, etape, desc in PAGES:
            if niveau and niveau != niveau_courant:
                it = QListWidgetItem(niveau.upper())
                it.setFlags(Qt.NoItemFlags)
                self.navigation.addItem(it)
                niveau_courant = niveau
            self.navigation.addItem(titre)
            self._ligne_de[ident] = self.navigation.count() - 1
            self._page_de_ligne[self.navigation.count() - 1] = ident
            page = self._page(ident) or PageAVenir(titre, etape, desc)
            self.pages[ident] = page
            self.pile.addWidget(page)
        self.a_propos = PageAPropos()
        self.pages["a_propos"] = self.a_propos
        self.pile.addWidget(self.a_propos)
        self.navigation.currentRowChanged.connect(self._ligne_choisie)
        self.setCentralWidget(centre)
        self._menus()
        v = moteurs.versions()
        self.statusBar().showMessage(
            f"Moteur C++ {v.moteur_cpp or 'absent'} · modèle {v.modele_cpp or '—'} · référence Python "
            f"{v.reference_python or 'absente'}")
        self._relier()
        self.setAcceptDrops(True)                      # paquet de mise à jour glissé dans la fenêtre
        self.afficher("accueil")

    # -- en-tête et pièce active ---------------------------------------------------------------------------------
    def _entete(self) -> QWidget:
        w = QWidget()
        w.setObjectName("entete")
        w.setAttribute(Qt.WA_StyledBackground, True)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(22, 10, 22, 10)
        marque = QLabel("Densification du peuplier")
        marque.setObjectName("marque")
        sous = QLabel("modèle thermo-hydro-mécanique 1D · TFE UCLouvain")
        sous.setObjectName("sous_marque")
        lay.addWidget(marque)
        lay.addSpacing(10)
        lay.addWidget(sous)
        lay.addStretch(1)
        lab = QLabel("Pièce suivie :")
        lab.setObjectName("sous_marque")
        self.choix_piece = QComboBox()
        self.choix_piece.setMinimumWidth(420)
        self.choix_piece.setToolTip("Pièce suivie par toutes les pages (essais de la phase A). Elle est désignée par "
                                    "ses conditions ; son code est entre parenthèses.")
        lay.addWidget(lab)
        lay.addWidget(self.choix_piece)
        self._remplir_pieces()
        self.choix_piece.currentIndexChanged.connect(self.piece.choisir)
        self.piece.changee.connect(self._piece_changee)
        return w

    def _remplir_pieces(self) -> None:
        self.choix_piece.blockSignals(True)
        self.choix_piece.clear()
        for e in self.piece.essais():
            self.choix_piece.addItem(moteurs.libelle_essai(e))
        self.choix_piece.setCurrentIndex(self.piece.index)
        self.choix_piece.blockSignals(False)

    def _piece_changee(self, _e) -> None:
        if self.choix_piece.currentIndex() != self.piece.index:
            self.choix_piece.blockSignals(True)
            self.choix_piece.setCurrentIndex(self.piece.index)
            self.choix_piece.blockSignals(False)

    # -- navigation ----------------------------------------------------------------------------------------------
    def _ligne_choisie(self, ligne: int) -> None:
        ident = self._page_de_ligne.get(ligne)
        if ident is not None:
            self.pile.setCurrentWidget(self.pages[ident])

    def afficher(self, ident: str) -> None:
        """Montre la page demandée (et la sélectionne dans la navigation si elle y figure)."""
        if ident in self._ligne_de:
            self.navigation.setCurrentRow(self._ligne_de[ident])
        else:
            self.navigation.clearSelection()
        self.pile.setCurrentWidget(self.pages[ident])

    def identifiants(self) -> list[str]:
        return [i for i, *_ in PAGES]

    def _relier(self) -> None:
        """Liens entre pages : portes de l'accueil, animation et constantes depuis le parcours."""
        p = self.pages
        if hasattr(p.get("accueil"), "aller"):
            p["accueil"].aller.connect(self.afficher)
        pc = p.get("parcours")
        if hasattr(pc, "ouvrir_animation"):
            pc.ouvrir_animation.connect(self.montrer_animation)
        if hasattr(pc, "ouvrir_constante"):
            pc.ouvrir_constante.connect(self.montrer_constante)
        if hasattr(p.get("decouvrir"), "aller"):
            p["decouvrir"].aller.connect(self.afficher)
        for ident in ("interieur", "simulateur", "constantes", "donnees"):
            if hasattr(p.get(ident), "piece_changee"):
                self.piece.changee.connect(p[ident].piece_changee)

    def montrer_animation(self, bloc: str) -> None:
        self.afficher("animations")
        self.pages["animations"].montrer_bloc(bloc)

    def montrer_constante(self, chemin: str) -> None:
        self.afficher("constantes")
        self.pages["constantes"].montrer(chemin)

    @staticmethod
    def _page(ident: str):
        """Pages réalisées (les autres affichent l'étape du plan où elles arrivent)."""
        if ident == "accueil":
            from .accueil import PageAccueil
            return PageAccueil()
        if ident == "decouvrir":
            from .decouvrir import PageDecouvrir
            return PageDecouvrir()
        if ident == "parcours":
            from .parcours import PageParcours
            return PageParcours()
        if ident == "histoire":
            from .explications import PageHistoire
            return PageHistoire()
        if ident == "glossaire":
            from .explications import PageGlossaire
            return PageGlossaire()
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
        if ident == "animations":
            from .animations import PageAnimations
            return PageAnimations()
        if ident == "donnees":
            from .donnees import PageDonnees
            return PageDonnees()
        if ident == "outils":
            from .outils import PageOutils
            return PageOutils()
        return None

    def closeEvent(self, ev):
        for p in self.pages.values():
            if hasattr(p, "fermer"):
                p.fermer()
        self.piece.fermer()
        super().closeEvent(ev)

    def _menus(self) -> None:
        m = self.menuBar().addMenu("&Fichier")
        q = QAction("Quitter", self)
        q.triggered.connect(self.close)
        m.addAction(q)
        maj = self.menuBar().addMenu("&Mises à jour")
        for texte, action in (("Installer une mise à jour…", self.choisir_mise_a_jour),
                              ("Mises à jour du contenu, retour arrière…", self.historique_maj),
                              ("Nouvelle version de l'application…", self.nouvelle_version)):
            a = QAction(texte, self)
            a.triggered.connect(lambda _=False, f=action: f())
            maj.addAction(a)
        aide = self.menuBar().addMenu("&Aide")
        acc = QAction("Accueil", self)
        acc.triggered.connect(lambda: self.afficher("accueil"))
        aide.addAction(acc)
        glo = QAction("Glossaire", self)
        glo.triggered.connect(lambda: self.afficher("glossaire"))
        aide.addAction(glo)
        ap = QAction("À propos", self)
        ap.triggered.connect(lambda: self.afficher("a_propos"))
        aide.addAction(ap)

    # -- mises à jour (J11) : paquet choisi, glissé dans la fenêtre ou déposé dans le dossier mises_a_jour/
    def choisir_mise_a_jour(self) -> None:
        from PySide6.QtWidgets import QFileDialog
        f, _ = QFileDialog.getOpenFileName(self, "Paquet de mise à jour (.zip, ou MANIFESTE.json d'un dossier)", "",
                                           "Paquet de mise à jour (*.zip MANIFESTE.json)")
        if f:
            p = Path(f)
            self.installer_mise_a_jour(p.parent if p.name == "MANIFESTE.json" else p)

    def installer_mise_a_jour(self, source):
        """Reconnaît le paquet et ouvre l'aperçu (non bloquant). Renvoie le dialogue, ou None si ce n'est pas un paquet."""
        from . import mises_a_jour
        from .maj_interface import DialogueInstallation
        try:
            paquet = mises_a_jour.examiner(source)
        except Exception as exc:
            self.erreur(f"Ce n'est pas un paquet de mise à jour utilisable : {exc}")
            return None
        d = DialogueInstallation(paquet, self)
        d.open()
        return d

    def examiner_depot(self):
        """Au démarrage : un paquet applicable déposé dans mises_a_jour/ ouvre son aperçu."""
        from . import mises_a_jour
        try:
            ps = mises_a_jour.paquets_deposes()
        except OSError:
            return None
        if not ps:
            return None
        from .maj_interface import DialogueInstallation
        d = DialogueInstallation(ps[0], self)
        d.open()
        return d

    def historique_maj(self):
        from .maj_interface import DialogueHistorique
        d = DialogueHistorique(self)
        d.open()
        return d

    def nouvelle_version(self):
        from .maj_interface import DialogueNouvelleVersion
        d = DialogueNouvelleVersion(self)
        d.open()
        return d

    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev):
        for u in ev.mimeData().urls():
            p = Path(u.toLocalFile())
            if p.is_dir() or p.suffix.lower() == ".zip":
                self.installer_mise_a_jour(p)
                ev.acceptProposedAction()
                return

    def erreur(self, texte: str) -> None:
        QMessageBox.critical(self, "Erreur", texte)
