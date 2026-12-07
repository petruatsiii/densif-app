"""Histoire du modèle et glossaire (refonte R4, ancien J9). L'histoire reprend TELS QUELS les textes du journal du
modèle (reference_python/documentation/JOURNAL_V5.md) et de MODELE_PHYSIQUE.md : rien n'est réécrit, aucun chiffre
n'est ajouté."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QTabWidget, QTextBrowser, QVBoxLayout, QWidget

from .. import moteurs
from ..ui import carte, texte


def _navigateur(markdown: str) -> QTextBrowser:
    t = QTextBrowser()
    t.setOpenExternalLinks(False)
    t.setMarkdown(markdown)
    t.document().setDocumentMargin(14)
    return t


class PageHistoire(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 26, 36, 26)
        lay.setSpacing(10)
        lay.addWidget(texte("Histoire du modèle", "titre"))
        lay.addWidget(texte("Le modèle a été construit par étapes, de E0 à E14 : à chaque étape, ce qui a été essayé, "
                            "ce qui a été gardé et ce qui a été rejeté, avec les chiffres obtenus. Les textes sont "
                            "ceux du journal du modèle, repris tels quels.", "discret"))
        self.onglets = QTabWidget()
        # étapes
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(10, 10, 10, 10)
        self.etapes = QListWidget()
        self.etapes.setFixedWidth(330)
        self.sections = moteurs.sections_journal()
        for court, ligne in self.sections:
            self.etapes.addItem(ligne[3:])
        self.texte_etape = QTextBrowser()
        self.texte_etape.document().setDocumentMargin(14)
        self.etapes.currentRowChanged.connect(self.montrer)
        l.addWidget(self.etapes)
        l.addWidget(self.texte_etape, 1)
        self.onglets.addTab(w, "Étapes E0 → E14")
        self.onglets.addTab(_navigateur(moteurs.section_documentation("MODELE_PHYSIQUE.md", "## État actuel (E14)")),
                            "Où en est le modèle")
        self.onglets.addTab(_navigateur(moteurs.section_documentation("MODELE_PHYSIQUE.md", "## 5c. Domaine de validité")),
                            "Domaine de validité")
        self.onglets.addTab(_navigateur(moteurs.section_documentation("MODELE_PHYSIQUE.md",
                                                                      "## 0. Ce que les données ont montré")),
                            "Ce que les données ont montré")
        lay.addWidget(self.onglets, 1)
        lay.addWidget(texte("Source : reference_python/documentation/JOURNAL_V5.md et MODELE_PHYSIQUE.md.", "etiquette"))
        self.etapes.setCurrentRow(len(self.sections) - 1)

    def montrer(self, i: int) -> None:
        if 0 <= i < len(self.sections):
            ligne = self.sections[i][1]
            self.texte_etape.setMarkdown(f"## {ligne[3:]}\n\n" + moteurs.section_documentation("JOURNAL_V5.md", ligne))


class PageGlossaire(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 26, 36, 26)
        lay.setSpacing(10)
        lay.addWidget(texte("Glossaire", "titre"))
        lay.addWidget(texte("Les mots du modèle, en clair. Dans le parcours, un terme souligné en pointillé montre sa "
                            "définition quand on le survole.", "discret"))
        f, lf = carte()
        self.texte = QTextBrowser()
        self.texte.setFrameShape(QTextBrowser.NoFrame)
        h = []
        for t in sorted(moteurs.glossaire(), key=lambda t: t["terme"].lower()):
            h.append(f"<p style='margin-bottom:12px'><b style='font-size:11pt'>{t['terme']}</b><br>{t['definition']}</p>")
        self.texte.setHtml("".join(h))
        lf.addWidget(self.texte)
        lay.addWidget(f, 1)
        self.texte.setAlignment(Qt.AlignLeft)
