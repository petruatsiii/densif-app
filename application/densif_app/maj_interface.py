"""Fenêtres du menu « Mises à jour » (J11) : installer un paquet de contenu (aperçu, application, tests, redémarrage),
historique et retour arrière, recherche d'une nouvelle version de l'application. La logique est dans mises_a_jour."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QProgressBar,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from . import VERSION, mises_a_jour as mj, theme


class _Fil(QThread):
    fini = Signal(object)
    erreur = Signal(str)
    message = Signal(str)

    def __init__(self, fonction):
        super().__init__()
        self.fonction = fonction

    def run(self):
        try:
            self.fini.emit(self.fonction(self))
        except Exception as exc:
            self.erreur.emit(f"{type(exc).__name__} : {exc}")


def redemarrer() -> None:
    """Relance l'application (les ressources de la mise à jour sont lues au démarrage) puis quitte celle-ci."""
    from PySide6.QtCore import QProcess
    args = [] if getattr(sys, "frozen", False) else ["-m", "densif_app"]
    QProcess.startDetached(sys.executable, args)
    QApplication.quit()


def _etiquette(t: str, style: str = "") -> QLabel:
    l = QLabel(t)
    l.setWordWrap(True)
    if style:
        l.setStyleSheet(style)
    return l


class DialogueInstallation(QDialog):
    """Aperçu d'un paquet (ce qui va changer), puis application, tests de non-régression et redémarrage."""

    def __init__(self, paquet: mj.Paquet, parent=None):
        super().__init__(parent)
        self.paquet = paquet
        self.resultat = None
        self._fil = None
        self.setWindowTitle("Installer une mise à jour")
        self.resize(760, 520)
        lay = QVBoxLayout(self)
        lay.addWidget(_etiquette(paquet.resume(), "font-weight: 600; font-size: 15px;"))
        lay.addWidget(_etiquette(f"Paquet : {paquet.source}"))
        if paquet.description:
            lay.addWidget(_etiquette(paquet.description))
        if paquet.deja_applique:
            lay.addWidget(_etiquette("Cette mise à jour est déjà en service : rien à faire.", f"color: {theme.DISCRET};"))
        for p in paquet.problemes:
            lay.addWidget(_etiquette("⚠ " + p, f"color: {theme.CHALEUR};"))
        lay.addWidget(_etiquette(f"Ce qui va changer ({len(paquet.changements)} fichier(s)) :"))
        self.table = QTableWidget(len(paquet.changements), 2)
        self.table.setHorizontalHeaderLabels(["action", "fichier"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        for i, c in enumerate(paquet.changements):
            self.table.setItem(i, 0, QTableWidgetItem(c["action"]))
            self.table.setItem(i, 1, QTableWidgetItem(c["chemin"]))
        self.table.resizeColumnToContents(0)
        lay.addWidget(self.table, 1)
        lay.addWidget(_etiquette("Le contenu installé n'est pas modifié : la mise à jour est appliquée sur une copie dans "
                                 "votre dossier utilisateur, testée (moteur C++ contre le modèle de référence), puis mise "
                                 "en service au redémarrage. Retour arrière par le menu « Mises à jour ».",
                                 f"color: {theme.DISCRET};"))
        self.barre = QProgressBar()
        self.barre.setRange(0, 0)
        self.barre.hide()
        lay.addWidget(self.barre)
        self.etat = _etiquette("")
        lay.addWidget(self.etat)
        b = QHBoxLayout()
        b.addStretch(1)
        self.b_appliquer = QPushButton("Appliquer")
        self.b_appliquer.setObjectName("primaire")
        self.b_appliquer.setEnabled(paquet.applicable)
        self.b_appliquer.clicked.connect(lambda: self.appliquer())
        self.b_redemarrer = QPushButton("Redémarrer maintenant")
        self.b_redemarrer.hide()
        self.b_redemarrer.clicked.connect(redemarrer)
        self.b_fermer = QPushButton("Fermer")
        self.b_fermer.clicked.connect(self.reject)
        for w in (self.b_appliquer, self.b_redemarrer, self.b_fermer):
            b.addWidget(w)
        lay.addLayout(b)

    def appliquer(self, bloquant: bool = False) -> None:
        self.b_appliquer.setEnabled(False)
        self.b_fermer.setEnabled(False)
        self.barre.show()
        if bloquant:
            self._fini(mj.appliquer(self.paquet))
            return
        self._fil = _Fil(lambda f: mj.appliquer(self.paquet, journal=f.message.emit))
        self._fil.message.connect(self.etat.setText)
        self._fil.fini.connect(self._fini)
        self._fil.erreur.connect(lambda t: self._fini({"ok": False, "tests": [], "message": t}))
        self._fil.start()

    def _fini(self, r: dict) -> None:
        if self._fil is not None:
            self._fil.wait()
            self._fil = None
        self.resultat = r
        self.barre.hide()
        self.b_fermer.setEnabled(True)
        lignes = [("✔ " if t["ok"] else "✘ ") + f"{t['nom']} : {t['detail']}" for t in r.get("tests", [])]
        self.etat.setText("\n".join([r["message"]] + lignes))
        self.etat.setStyleSheet(f"color: {theme.ENCRE if r['ok'] else theme.CHALEUR};")
        if r["ok"]:
            self.b_redemarrer.show()

    def done(self, r):
        if self._fil is not None:
            self._fil.wait()
        super().done(r)


class DialogueHistorique(QDialog):
    """Ce qui est en service, mises à jour appliquées, retour arrière."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Mises à jour du contenu")
        self.resize(720, 420)
        lay = QVBoxLayout(self)
        self.etat = _etiquette("")
        lay.addWidget(self.etat)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["date", "sorte", "versions", "description"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.table, 1)
        self.message = _etiquette("")
        lay.addWidget(self.message)
        b = QHBoxLayout()
        self.b_arriere = QPushButton("Revenir à la version précédente")
        self.b_arriere.clicked.connect(self.retour_arriere)
        self.b_installe = QPushButton("Revenir au contenu installé")
        self.b_installe.clicked.connect(self.contenu_installe)
        dossier = QPushButton("Ouvrir le dossier « mises_a_jour »")
        dossier.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(mj.dossier_depot()))))
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.accept)
        for w in (self.b_arriere, self.b_installe, dossier):
            b.addWidget(w)
        b.addStretch(1)
        b.addWidget(fermer)
        lay.addLayout(b)
        self.remplir()

    def remplir(self) -> None:
        e = mj.etat()
        h = mj.historique()
        self.etat.setText(f"En service : contenu {e['contenu']}, modèle de référence {e['modele']} — "
                          + (f"mise à jour « {e['actif']} »" if e["actif"] else "contenu installé")
                          + f"\nRessources lues : {e['racine']}")
        self.table.setRowCount(len(h))
        for i, d in enumerate(reversed(h)):
            for j, x in enumerate((d["date"].replace("T", " "), "modèle" if d["type"] == "modele" else "contenu",
                                   f"{d['de']} → {d['vers']}", d.get("description", ""))):
                self.table.setItem(i, j, QTableWidgetItem(x))
        self.table.resizeColumnsToContents()
        self.b_arriere.setEnabled(bool(h))
        self.b_installe.setEnabled(bool(e["actif"]))

    def retour_arriere(self) -> None:
        d = mj.retour_arriere()
        if d:
            self.message.setText(f"Retour de {d['vers']} à {d['de']} : en service au redémarrage.")
        self.remplir()

    def contenu_installe(self) -> None:
        mj.revenir_a_l_installe()
        self.message.setText("Le contenu installé sera en service au redémarrage.")
        self.remplir()


class DialogueNouvelleVersion(QDialog):
    """Nouvelle version de l'application (code compilé) : Releases GitHub, téléchargement et lancement de
    l'installateur ; sans accès (dépôt privé sans jeton), la page des Releases s'ouvre dans le navigateur."""

    def __init__(self, parent=None, verifier: bool = True):
        super().__init__(parent)
        self.setWindowTitle("Nouvelle version de l'application")
        self.resize(620, 260)
        self.info = None
        self._fil = None
        lay = QVBoxLayout(self)
        lay.addWidget(_etiquette(f"Version installée : {VERSION}. Le moteur C++ et l'interface se mettent à jour par un "
                                 "nouvel installateur (publié dans les « Releases » du dépôt GitHub)."))
        self.etat = _etiquette("recherche de la dernière version publiée…")
        lay.addWidget(self.etat)
        self.barre = QProgressBar()
        self.barre.hide()
        lay.addWidget(self.barre)
        lay.addWidget(_etiquette("Dépôt privé : l'application lit les versions publiées avec un jeton d'accès GitHub "
                                 "(lecture seule) placé dans le fichier « jeton_github.txt » du dossier utilisateur, "
                                 "ou dans la variable DENSIF_JETON_GITHUB.", f"color: {theme.DISCRET};"))
        b = QHBoxLayout()
        b.addStretch(1)
        self.b_installer = QPushButton("Télécharger et installer")
        self.b_installer.setObjectName("primaire")
        self.b_installer.setEnabled(False)
        self.b_installer.clicked.connect(self.installer)
        page = QPushButton("Ouvrir la page des Releases")
        page.clicked.connect(lambda: QDesktopServices.openUrl(QUrl((self.info or {}).get("page", mj.PAGE_RELEASES))))
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.reject)
        for w in (self.b_installer, page, fermer):
            b.addWidget(w)
        lay.addLayout(b)
        if verifier:
            self._lancer(lambda f: mj.derniere_version(), self.montrer)

    def _lancer(self, f, suite) -> None:
        self._fil = _Fil(f)
        self._fil.fini.connect(lambda r: (self._liberer(), suite(r)))
        self._fil.erreur.connect(lambda t: (self._liberer(), self.etat.setText(t)))
        self._fil.start()

    def _liberer(self) -> None:
        if self._fil is not None:
            self._fil.wait()
            self._fil = None

    def montrer(self, info: dict) -> None:
        self.info = info
        t = info["message"]
        if info.get("ok") and info.get("plus_recente") and not info.get("installateur"):
            t += " ; aucun installateur pour ce système dans cette version"
        self.etat.setText(t)
        self.b_installer.setEnabled(bool(info.get("ok") and info.get("plus_recente") and info.get("installateur")))

    def installer(self) -> None:
        a = self.info["installateur"]
        choix = QFileDialog.getExistingDirectory(self, "Dossier où télécharger l'installateur")
        if not choix:
            return
        dossier = Path(choix)
        self.b_installer.setEnabled(False)
        self.barre.show()
        self.barre.setRange(0, max(1, int(a.get("size") or 0)))
        self.etat.setText(f"téléchargement de {a['name']}…")

        def travail(fil):
            return mj.telecharger(a, dossier)
        self._lancer(travail, self._telecharge)

    def _telecharge(self, chemin: Path) -> None:
        self.barre.hide()
        self.etat.setText(f"Installateur téléchargé : {chemin}. Il va s'ouvrir ; fermer l'application avant d'installer.")
        mj.lancer_installateur(chemin)
        if QMessageBox.question(self, "Installer", "Fermer l'application maintenant pour installer la nouvelle "
                                "version ?") == QMessageBox.Yes:
            QApplication.quit()

    def done(self, r):
        self._liberer()
        super().done(r)


__all__ = ["DialogueInstallation", "DialogueHistorique", "DialogueNouvelleVersion", "redemarrer"]
