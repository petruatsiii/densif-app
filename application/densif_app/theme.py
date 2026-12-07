"""Direction artistique de l'application : palette, typographie, feuille de style Qt, graphiques pyqtgraph.

Les couleurs ont un sens fixe partout (PLAN.md, refonte) : chaleur en orange, eau en bleu, matériau (bois) en
brun, mécanique en gris ardoise. Police : Inter (contenu/polices, licence OFL), embarquée pour un rendu identique
sous Windows, macOS et Linux.
"""
from __future__ import annotations

# -- palette ---------------------------------------------------------------------------------------------------
FOND = "#f6f3ee"          # papier chaud
SURFACE = "#ffffff"
SURFACE_DOUCE = "#fbf9f6"
ENCRE = "#1c1915"
DISCRET = "#6e685f"
LIGNE = "#e4ded4"
NAV = "#1f1b17"            # barre de navigation : bois sombre
NAV_TEXTE = "#d8d0c4"
NAV_TITRE = "#8f8578"
NAV_CHOIX = "#352d25"

CHALEUR = "#d9541e"
EAU = "#2563c9"
BOIS = "#8a5a2b"
MECA = "#46505c"
ACCENT = CHALEUR          # marque de sélection, bouton principal survolé
MESURE = "#2563c9"        # courbes mesurées (bleu, comme avant)
PREVISION = ENCRE         # prévisions du modèle

# couleur de chaque grandeur par couche (domaine physique)
COULEUR_GRANDEUR = {"T_C": CHALEUR, "T_moins_Tg": BOIS, "Tg_C": BOIS, "M": EAU, "pores_ouverts": EAU,
                    "E_MPa": BOIS, "E_r_MPa": BOIS, "sc_MPa": BOIS, "eD": BOIS, "eps": MECA, "eps_p": MECA,
                    "h_mm": MECA, "rho_kg_m3": MECA, "sigma_MPa": MECA}

# couleurs des statuts des constantes (inchangées depuis J6, reprises ici)
STATUT = {"LIT": "#1f77b4", "DER": "#8e44ad", "CAL": "#2e8b57", "PROP": "#e67e22", "HYP": "#7f8c8d",
          "MES": "#6d4c41"}

POLICE = "Inter"
_polices_chargees = False


def charger_polices() -> str:
    """Charge Inter depuis contenu/polices ; renvoie la famille à utiliser (repli : police du système)."""
    global _polices_chargees, POLICE
    if _polices_chargees:
        return POLICE
    from PySide6.QtGui import QFontDatabase
    from . import chemins
    familles = set()
    for f in sorted((chemins.dossier_contenu() / "polices").glob("*.otf")):
        i = QFontDatabase.addApplicationFont(str(f))
        if i >= 0:
            familles.update(QFontDatabase.applicationFontFamilies(i))
    POLICE = "Inter" if "Inter" in familles else ""
    _polices_chargees = True
    return POLICE


def feuille_de_style() -> str:
    p = f'"{POLICE}", ' if POLICE else ""
    return f"""
* {{ font-family: {p}"Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 10pt; color: {ENCRE}; }}
QMainWindow, QDialog {{ background: {FOND}; }}
QWidget#centre, QStackedWidget#pile {{ background: {FOND}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QToolTip {{ background: {ENCRE}; color: #ffffff; border: none; padding: 6px 8px; border-radius: 4px; }}

/* barre du haut */
QWidget#entete {{ background: {SURFACE}; border-bottom: 1px solid {LIGNE}; }}
QLabel#marque {{ font-size: 13pt; font-weight: 600; }}
QLabel#sous_marque {{ color: {DISCRET}; }}

/* navigation */
QListWidget#navigation {{ background: {NAV}; border: none; padding: 10px 0; outline: 0; }}
QListWidget#navigation::item {{ color: {NAV_TEXTE}; padding: 7px 18px; border-left: 3px solid transparent; }}
QListWidget#navigation::item:hover {{ background: #2a241e; }}
QListWidget#navigation::item:selected {{ background: {NAV_CHOIX}; color: #ffffff; border-left: 3px solid {ACCENT}; }}
QListWidget#navigation::item:disabled {{ color: {NAV_TITRE}; font-size: 8.5pt; font-weight: 600;
    padding: 16px 18px 4px 18px; }}

/* titres */
QLabel[role="titre"] {{ font-size: 20pt; font-weight: 600; }}
QLabel[role="sous_titre"] {{ font-size: 13pt; font-weight: 600; }}
QLabel[role="question"] {{ font-size: 17pt; font-weight: 600; }}
QLabel[role="discret"] {{ color: {DISCRET}; }}
QLabel[role="grand_chiffre"] {{ font-size: 22pt; font-weight: 600; }}
QLabel[role="etiquette"] {{ color: {DISCRET}; font-size: 9pt; }}

/* cartes */
QFrame[role="carte"] {{ background: {SURFACE}; border: 1px solid {LIGNE}; border-radius: 10px; }}
QFrame[role="carte_douce"] {{ background: {SURFACE_DOUCE}; border: 1px solid {LIGNE}; border-radius: 8px; }}

/* boutons */
QPushButton {{ background: {SURFACE}; border: 1px solid #cfc7bb; border-radius: 6px; padding: 6px 14px; }}
QPushButton:hover {{ border-color: {ENCRE}; }}
QPushButton:pressed {{ background: {FOND}; }}
QPushButton:disabled {{ color: #b1aaa0; border-color: {LIGNE}; }}
QPushButton:checked {{ background: {ENCRE}; color: #ffffff; border-color: {ENCRE}; }}
QPushButton[role="primaire"] {{ background: {ENCRE}; color: #ffffff; border-color: {ENCRE}; font-weight: 600; }}
QPushButton[role="primaire"]:hover {{ background: #3a342c; }}
QPushButton[role="lien"] {{ background: transparent; border: none; color: {ACCENT}; padding: 2px 0; text-align: left; }}
QPushButton[role="lien"]:hover {{ text-decoration: underline; }}
QToolButton {{ border: none; color: {ACCENT}; padding: 4px 0; }}

/* champs */
QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {{ background: {SURFACE}; border: 1px solid #cfc7bb; border-radius: 6px;
    padding: 4px 8px; min-height: 20px; }}
QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover, QLineEdit:hover {{ border-color: {ENCRE}; }}
QComboBox QAbstractItemView {{ background: {SURFACE}; selection-background-color: {FOND}; selection-color: {ENCRE};
    border: 1px solid {LIGNE}; }}
QCheckBox, QRadioButton {{ spacing: 6px; }}
QSlider::groove:horizontal {{ height: 4px; background: {LIGNE}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ENCRE}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {SURFACE}; border: 2px solid {ENCRE}; width: 14px; height: 14px;
    margin: -7px 0; border-radius: 9px; }}

/* conteneurs */
QGroupBox {{ background: {SURFACE}; border: 1px solid {LIGNE}; border-radius: 8px; margin-top: 18px; padding: 10px 8px 8px 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; font-weight: 600; }}
QTabWidget::pane {{ border: 1px solid {LIGNE}; border-radius: 8px; background: {SURFACE}; top: -1px; }}
QTabBar::tab {{ background: transparent; padding: 7px 14px; border: none; color: {DISCRET}; }}
QTabBar::tab:selected {{ color: {ENCRE}; border-bottom: 2px solid {ACCENT}; font-weight: 600; }}
QTableWidget, QTableView, QListWidget, QTextBrowser, QTreeWidget {{ background: {SURFACE}; border: 1px solid {LIGNE};
    border-radius: 8px; gridline-color: {LIGNE}; selection-background-color: #efe6da; selection-color: {ENCRE}; }}
QHeaderView::section {{ background: {SURFACE_DOUCE}; border: none; border-bottom: 1px solid {LIGNE}; padding: 6px;
    color: {DISCRET}; font-weight: 600; }}
QSplitter::handle {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #d3ccc1; border-radius: 5px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle:horizontal {{ background: #d3ccc1; border-radius: 5px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QStatusBar {{ background: {SURFACE}; color: {DISCRET}; border-top: 1px solid {LIGNE}; }}
QMenuBar {{ background: {SURFACE}; }}
QMenuBar::item:selected {{ background: {FOND}; }}
QMenu {{ background: {SURFACE}; border: 1px solid {LIGNE}; }}
QMenu::item:selected {{ background: {FOND}; color: {ENCRE}; }}
QProgressBar {{ background: {LIGNE}; border: none; border-radius: 3px; height: 6px; text-align: center; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}
"""


def options_graphes() -> None:
    """Fond et encre des graphiques pyqtgraph assortis au thème (appelé par chaque page qui trace)."""
    import pyqtgraph as pg
    pg.setConfigOptions(background=SURFACE, foreground=DISCRET, antialias=True)


def styler_graphe(pw, titre: str | None = None) -> None:
    """Titre et axes d'un PlotWidget dans le style de l'application."""
    import pyqtgraph as pg
    if titre is not None:
        pw.setTitle(titre, color=ENCRE, size="11pt")
    for c in ("left", "bottom"):
        ax = pw.getAxis(c)
        ax.setPen(pg.mkPen(LIGNE))
        ax.setTextPen(pg.mkPen(DISCRET))
    pw.showGrid(x=True, y=True, alpha=0.12)


def appliquer(app) -> None:
    """Police, feuille de style et options des graphiques pour toute l'application."""
    from PySide6.QtGui import QFont
    charger_polices()
    if POLICE:
        app.setFont(QFont(POLICE, 10))
    app.setStyle("Fusion")
    app.setStyleSheet(feuille_de_style())
    options_graphes()
