"""Animations calculées sur une pièce entière : thermique, séchage, couches en série, viscosité et mécanosorption.
Chaque animation lance le vrai calcul C++ (Simulation, relevé de etat() après chaque pas : moteurs.releve_interieur)
pour des conditions choisies par curseurs, puis rejoue l'essai avec un curseur de temps. Aucun calcul physique ici :
l'interface dessine les grandeurs du moteur (les seules opérations sont des moyennes ou des sommes pour l'affichage).
"""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QPushButton, QSlider,
                               QVBoxLayout, QWidget)

from .. import moteurs
from ..interieur.page import couleurs
from .commun import Curseur, VueAjustee, graphe

N_INSTANTS = 400          # grille de temps régulière du curseur (les pas du maintien s'allongent)

# Réglages possibles : clé → (libellé, unité, bas, haut, n). Clés d'un essai (moteurs.CONDITIONS) ou du protocole.
REGLAGES = {
    "T_plateaux_C": ("température des plateaux", "°C", 100.0, 200.0, 100),
    "T_initiale_C": ("température initiale de la pièce", "°C", 20.0, 95.0, 75),
    "M0_pct": ("humidité initiale M0", "%", 4.0, 25.0, 210),
    "v_mm_min": ("vitesse de la traverse", "mm/min", 5.0, 40.0, 70),
    "t_maintien_min": ("durée du maintien", "min", 0.0, 20.0, 40),
    "mise_en_place_s": ("durée de la pose (plateau inférieur seul)", "s", 0.0, 60.0, 60),
}
PROTOCOLE = {"mise_en_place_s"}


def piece_de_base():
    """Pièce réelle dont partent les animations (première pièce utilisable de la phase A) ; ses conditions sont
    remplacées par celles des curseurs (moteurs.essai_libre)."""
    return moteurs.essais()[0]


class AnimationPiece(QWidget):
    titre = ""
    bloc = ""
    texte = ""
    reglages: tuple = ()
    depart: dict = {}                    # valeurs de départ des curseurs (sinon : celles de la pièce de base)

    def __init__(self):
        super().__init__()
        self.base = piece_de_base()
        self.d = None
        lay = QVBoxLayout(self)
        exp = QLabel(self.texte + " Calcul : moteur C++ (même simulation que le simulateur), constantes de référence.")
        exp.setWordWrap(True)
        lay.addWidget(exp)
        self.zone = QHBoxLayout()
        lay.addLayout(self.zone, 1)
        self.construire()
        grille = QGridLayout()
        self.curseurs = {}
        cond = moteurs.conditions_de(self.base)
        proto = moteurs.configuration()["projet"]["protocole"]
        for i, cle in enumerate(self.reglages):
            lib, u, bas, haut, n = REGLAGES[cle]
            v0 = self.depart.get(cle, proto.get(cle) if cle in PROTOCOLE else cond.get(cle))
            c = Curseur(lib, u, bas, haut, v0, n, self._plus_tard)
            self.curseurs[cle] = c
            grille.addWidget(c, i // 2, i % 2)
        lay.addLayout(grille)
        bas_ = QHBoxLayout()
        self.b_lire = QPushButton("▶ Lire l'essai")
        self.b_lire.setCheckable(True)
        self.b_lire.toggled.connect(self._lecture)
        self.temps = QSlider(Qt.Horizontal)
        self.temps.setRange(0, N_INSTANTS - 1)
        self.temps.valueChanged.connect(self._instant)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.info.setMinimumWidth(420)
        bas_.addWidget(self.b_lire)
        bas_.addWidget(self.temps, 1)
        bas_.addWidget(self.info)
        lay.addLayout(bas_)
        self.attente = QTimer(self)
        self.attente.setSingleShot(True)
        self.attente.setInterval(300)
        self.attente.timeout.connect(self.calculer)
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(30)
        self.minuteur.timeout.connect(self._suivant)
        self.calculer()

    # -- à définir par chaque animation --------------------------------------------------------------------------
    def construire(self) -> None:
        raise NotImplementedError

    def apres_calcul(self) -> None:
        """Courbes qui ne dépendent pas de l'instant."""

    def dessiner(self, i: int) -> None:
        raise NotImplementedError

    def configuration(self) -> dict | None:
        reglages = {k: c.valeur() for k, c in self.curseurs.items() if k in PROTOCOLE}
        return moteurs.config_protocole(**reglages) if reglages else None

    # -- calcul ---------------------------------------------------------------------------------------------------
    def essai(self):
        return moteurs.essai_libre(self.base, **{k: c.valeur() for k, c in self.curseurs.items()
                                                 if k not in PROTOCOLE})

    def releve(self, config=None) -> dict:
        return moteurs.releve_interieur(self.essai(), True, config=config if config is not None else
                                        self.configuration())

    def _plus_tard(self) -> None:
        if hasattr(self, "attente"):
            self.attente.start()

    def calculer(self) -> None:
        self.d = self.releve()
        t = self.d["t_s"]
        self.grille_t = np.linspace(float(t[0]), float(t[-1]), N_INSTANTS)
        self.indices = np.clip(np.searchsorted(t, self.grille_t), 0, len(t) - 1)
        self.apres_calcul()
        self._instant(self.temps.value())

    def i(self) -> int:
        """Indice du relevé à l'instant du curseur."""
        return int(self.indices[self.temps.value()])

    def _instant(self, *_):
        if self.d is not None:
            self.dessiner(self.i())

    def aller_a(self, t_s: float) -> None:
        self.temps.setValue(int(np.argmin(np.abs(self.grille_t - t_s))))

    def _lecture(self, actif: bool) -> None:
        if actif:
            if self.temps.value() >= self.temps.maximum():
                self.temps.setValue(0)
            self.minuteur.start()
        else:
            self.minuteur.stop()

    def _suivant(self) -> None:
        if self.temps.value() >= self.temps.maximum():
            self.b_lire.setChecked(False)
        else:
            self.temps.setValue(self.temps.value() + 1)

    def arreter(self) -> None:
        self.minuteur.stop()
        self.attente.stop()
        self.b_lire.setChecked(False)

    # -- aides de dessin ------------------------------------------------------------------------------------------
    def vue_piece(self) -> VueAjustee:
        return VueAjustee(self, 240, 320)

    def dessiner_piece(self, vue: VueAjustee, i: int, valeurs: np.ndarray, lo: float, hi: float,
                       plateau_haut: bool = True, barre=None) -> None:
        """Couches à l'échelle de leur épaisseur (couche 1 en bas), couleur = valeur (viridis), plateaux chauds en
        rouge ; le plateau supérieur ne touche la pièce qu'après la pose. barre : 0..1 par couche (bande à droite)."""
        sc = vue.scene()
        sc.clear()
        h = self.d["h_mm"][i]
        e = 140.0 / float(self.d["e0_mm"])
        y = 0.0
        rien = QPen(Qt.NoPen)
        rouge = QBrush(QColor("#c0392b"))
        sc.addRect(-10.0, 0.0, 240.0, 12.0, rien, rouge)                      # plateau inférieur
        for k, (hk, c) in enumerate(zip(h, couleurs(valeurs, lo, hi))):
            hp = float(hk) * e
            sc.addRect(0.0, -y - hp, 190.0, hp, rien, QBrush(c))
            if barre is not None:
                g = int(255 * (1.0 - min(max(float(barre[k]), 0.0), 1.0)))
                sc.addRect(194.0, -y - hp, 16.0, hp, rien, QBrush(QColor(g, g, g)))
            y += hp
        jeu = 0.0 if plateau_haut else 25.0
        sc.addRect(-10.0, -y - jeu - 12.0, 240.0, 12.0, rien, rouge)          # plateau supérieur
        sc.addRect(0.0, -140.0, 190.0, 140.0, QPen(QColor("#888888"), 1, Qt.DashLine))
        sc.setSceneRect(-15, -185, 250, 205)
        vue.ajuster()

    def texte_instant(self, i: int) -> str:
        return (f"t = {self.d['t_s'][i]:.1f} s · {self.d['phase'][i]} · σ = {self.d['sigma_MPa'][i]:.2f} MPa · "
                f"bois {float(np.sum(self.d['h_mm'][i])):.2f} mm")

    @staticmethod
    def z_centres(h: np.ndarray) -> np.ndarray:
        """Position du centre de chaque couche dans la pièce écrasée (mm, depuis la face inférieure)."""
        return np.cumsum(h) - 0.5 * h


class AnimationThermique(AnimationPiece):
    titre = "Thermique : la chaleur entre par les faces"
    bloc = "thermique"
    texte = ("Pendant la pose, la pièce repose sur le plateau inférieur chaud, face haute à l'air de l'enceinte ; "
             "puis le plateau supérieur la touche et la chaleur entre par les deux faces. Le cœur reste longtemps "
             "froid : la conduction dans le bois est lente.")
    reglages = ("mise_en_place_s", "T_plateaux_C", "T_initiale_C", "M0_pct")

    def construire(self) -> None:
        import pyqtgraph as pg
        self.g_profil = graphe("Température dans l'épaisseur", "position dans la pièce (mm)", "T (°C)")
        self.c_profil = self.g_profil.plot(pen=pg.mkPen("#c0392b", width=3), name="T à l'instant")
        self.c_depart = self.g_profil.plot(pen=pg.mkPen("#888888", width=1, style=Qt.DashLine), name="T au départ")
        self.g_temps = graphe("Faces et cœur au cours de l'essai", "temps (s) — 0 = début de la compression",
                              "T (°C)")
        self.c_bas = self.g_temps.plot(pen=pg.mkPen("#c0392b", width=2), name="face inférieure")
        self.c_haut = self.g_temps.plot(pen=pg.mkPen("#e67e22", width=2), name="face supérieure")
        self.c_coeur = self.g_temps.plot(pen=pg.mkPen("#1f77b4", width=2), name="cœur")
        self.ligne = pg.InfiniteLine(angle=90, pen=pg.mkPen("k", style=Qt.DotLine))
        self.g_temps.addItem(self.ligne)
        self.vue = self.vue_piece()
        self.zone.addWidget(self.g_profil, 1)
        self.zone.addWidget(self.g_temps, 1)
        self.zone.addWidget(self.vue)

    def apres_calcul(self) -> None:
        T, t = self.d["T_C"], self.d["t_s"]
        n = T.shape[1]
        self.c_bas.setData(t, T[:, 0])
        self.c_haut.setData(t, T[:, -1])
        self.c_coeur.setData(t, T[:, n // 2])
        self.lo, self.hi = float(T.min()), float(T.max())
        self.c_depart.setData(self.z_centres(self.d["h_mm"][0]), T[0])
        self.g_profil.setYRange(self.lo - 5, self.hi + 5)

    def dessiner(self, i: int) -> None:
        T = self.d["T_C"][i]
        n = len(T)
        self.c_profil.setData(self.z_centres(self.d["h_mm"][i]), T)
        self.ligne.setValue(float(self.d["t_s"][i]))
        pose = self.d["phase"][i] == "mise_en_place"
        self.dessiner_piece(self.vue, i, T, self.lo, self.hi, plateau_haut=not pose)
        self.dernier = {"T_bas": float(T[0]), "T_haut": float(T[-1]), "T_coeur": float(T[n // 2]), "pose": pose}
        self.info.setText(self.texte_instant(i) + f"<br>face inférieure {T[0]:.1f} °C · cœur {T[n // 2]:.1f} °C · "
                          f"face supérieure {T[-1]:.1f} °C" + (" · <b>pose : face haute à l'air</b>" if pose else ""))


class AnimationSechage(AnimationPiece):
    titre = "Séchage : l'eau quitte les couches chaudes"
    bloc = "sechage"
    texte = ("Les couches chauffées au-delà de 100 °C perdent leur eau, qui s'échappe en vapeur par les lumens des "
             "cellules. Quand la compression ferme les lumens (parois en contact), la vapeur reste bloquée : le "
             "séchage s'arrête. Bande grise à droite de la pièce : noire = pores fermés.")
    reglages = ("T_plateaux_C", "M0_pct", "v_mm_min", "t_maintien_min")
    depart = {"t_maintien_min": 5.0}

    def construire(self) -> None:
        import pyqtgraph as pg
        self.g_profil = graphe("Humidité et pores ouverts dans l'épaisseur", "position dans la pièce (mm)",
                               "M (%) · pores ouverts (× 10)")
        self.c_M = self.g_profil.plot(pen=pg.mkPen("#1f77b4", width=3), name="humidité M (%)")
        self.c_M0 = self.g_profil.plot(pen=pg.mkPen("#888888", width=1, style=Qt.DashLine), name="M au départ")
        self.c_f = self.g_profil.plot(pen=pg.mkPen("k", width=2, style=Qt.DashLine),
                                      name="porosité ouverte × 10 (10 = ouverts)")
        self.g_temps = graphe("Humidité au cours de l'essai", "temps (s) — 0 = début de la compression", "M (%)")
        self.c_face = self.g_temps.plot(pen=pg.mkPen("#c0392b", width=2), name="couche de la face inférieure")
        self.c_quart = self.g_temps.plot(pen=pg.mkPen("#e67e22", width=2), name="couche au quart")
        self.c_coeur = self.g_temps.plot(pen=pg.mkPen("#1f77b4", width=2), name="cœur")
        self.ligne = pg.InfiniteLine(angle=90, pen=pg.mkPen("k", style=Qt.DotLine))
        self.g_temps.addItem(self.ligne)
        self.vue = self.vue_piece()
        self.zone.addWidget(self.g_profil, 1)
        self.zone.addWidget(self.g_temps, 1)
        self.zone.addWidget(self.vue)

    def apres_calcul(self) -> None:
        M, t = self.d["M"], self.d["t_s"]
        n = M.shape[1]
        self.c_face.setData(t, M[:, 0])
        self.c_quart.setData(t, M[:, n // 4])
        self.c_coeur.setData(t, M[:, n // 2])
        self.lo, self.hi = float(M.min()), float(M.max())
        self.c_M0.setData(self.z_centres(self.d["h_mm"][0]), M[0])
        self.g_profil.setYRange(0.0, max(self.hi, 10.0) + 1.0)

    def dessiner(self, i: int) -> None:
        M, f = self.d["M"][i], self.d["pores_ouverts"][i]
        z = self.z_centres(self.d["h_mm"][i])
        self.c_M.setData(z, M)
        self.c_f.setData(z, 10.0 * f)
        self.ligne.setValue(float(self.d["t_s"][i]))
        self.dessiner_piece(self.vue, i, M, self.lo, self.hi, plateau_haut=self.d["phase"][i] != "mise_en_place",
                            barre=f)
        self.dernier = {"M_face": float(M[0]), "M_coeur": float(M[len(M) // 2]), "ouverts_min": float(f.min()),
                        "ouverts_max": float(f.max())}
        self.info.setText(self.texte_instant(i) + f"<br>M face {M[0]:.2f} % · cœur {M[len(M) // 2]:.2f} % · "
                          f"porosité ouverte de {f.min():.2f} à {f.max():.2f} (1 = lumens ouverts, 0 = fermés)")


class AnimationCouchesSerie(AnimationPiece):
    titre = "Couches en série : la couche la plus molle s'écrase d'abord"
    bloc = "serie"
    texte = ("Toutes les couches portent la même contrainte σ (elles sont empilées en série). Une couche s'effondre "
             "quand σ dépasse son seuil σ_c : les couches chaudes et humides des faces, plus molles, s'écrasent "
             "d'abord, et le front d'effondrement avance vers le cœur à mesure que la chaleur y pénètre.")
    reglages = ("T_plateaux_C", "T_initiale_C", "M0_pct", "v_mm_min")

    def construire(self) -> None:
        import pyqtgraph as pg
        self.g_seuil = graphe("Seuil d'effondrement de chaque couche et contrainte", "position dans la pièce (mm)",
                              "MPa", log_y=True)
        self.c_sc = self.g_seuil.plot(pen=pg.mkPen("#1f77b4", width=3), name="seuil σ_c de la couche")
        self.c_s = self.g_seuil.plot(pen=pg.mkPen("#c0392b", width=2, style=Qt.DashLine), name="contrainte σ")
        self.g_eps = graphe("Déformation de chaque couche", "position initiale dans la pièce (mm)", "ε")
        self.c_eps = self.g_eps.plot(pen=pg.mkPen("k", width=3), name="ε à l'instant")
        self.c_eD = self.g_eps.plot(pen=pg.mkPen("#888888", width=1, style=Qt.DashLine),
                                    name="ε_D (parois en contact)")
        self.vue = self.vue_piece()
        self.zone.addWidget(self.g_seuil, 1)
        self.zone.addWidget(self.g_eps, 1)
        self.zone.addWidget(self.vue)

    def apres_calcul(self) -> None:
        e = self.d["eps"]
        self.hi = max(float(np.nanmax(e)), 1e-6)
        self.g_eps.setYRange(0.0, max(self.hi, float(np.nanmax(self.d["eD"])) if np.isfinite(self.d["eD"]).any()
                                      else self.hi) * 1.05)
        sc = self.d["sc_MPa"][np.isfinite(self.d["sc_MPa"])]
        if sc.size:
            self.g_seuil.setYRange(np.log10(max(sc.min(), 1e-3)) - 0.2,
                                   np.log10(max(sc.max(), float(np.max(self.d["sigma_MPa"])))) + 0.2)

    def dessiner(self, i: int) -> None:
        z, z0 = self.z_centres(self.d["h_mm"][i]), self.d["z0_mm"]
        sc, s = self.d["sc_MPa"][i], float(self.d["sigma_MPa"][i])
        if np.isfinite(sc).all():
            self.c_sc.setData(z, sc)
            self.c_s.setData([z[0], z[-1]], [max(s, 1e-3)] * 2)
        else:
            self.c_sc.setData([], [])
            self.c_s.setData([], [])
        e = self.d["eps"][i]
        self.c_eps.setData(z0, e)
        eD = self.d["eD"][i]
        self.c_eD.setData(z0, eD) if np.isfinite(eD).all() else self.c_eD.setData([], [])
        self.dessiner_piece(self.vue, i, e, 0.0, self.hi, plateau_haut=self.d["phase"][i] != "mise_en_place")
        au_dela = int(np.sum(s > sc)) if np.isfinite(sc).all() else 0
        self.dernier = {"au_dela": au_dela, "eps_max": float(e.max()), "eps_min": float(e.min())}
        self.info.setText(self.texte_instant(i) + f"<br>couches où σ dépasse σ_c : {au_dela} / {len(e)} · "
                          f"ε de {e.min():.3f} (couche la plus raide) à {e.max():.3f} (la plus molle)")


class AnimationViscosite(AnimationPiece):
    titre = "Viscosité et mécanosorption"
    bloc = "eyring"
    texte = ("Les parois sont visqueuses (loi d'Eyring : amortisseur dont la vitesse croît exponentiellement avec la "
             "contrainte). Au maintien, la course est bloquée : la déformation visqueuse remplace la déformation "
             "élastique et la force chute (relaxation). Quand une couche sèche, la mécanosorption accélère ce "
             "fluage. Comparaison : calcul de référence et même calcul sans mécanosorption (constante coupée).")
    reglages = ("M0_pct", "T_plateaux_C", "t_maintien_min")
    depart = {"t_maintien_min": 10.0}

    def construire(self) -> None:
        import pyqtgraph as pg
        self.g_s = graphe("Contrainte : charge puis maintien", "temps (s) — 0 = début de la compression",
                          "σ (MPa)")
        self.c_ref = self.g_s.plot(pen=pg.mkPen("k", width=3), name="référence")
        self.c_sans = self.g_s.plot(pen=pg.mkPen("#1f77b4", width=2, style=Qt.DashLine), name="sans mécanosorption")
        self.ligne = pg.InfiniteLine(angle=90, pen=pg.mkPen("k", style=Qt.DotLine))
        self.g_s.addItem(self.ligne)
        self.g_ep = graphe("Déformation visqueuse ε_p dans l'épaisseur", "position initiale dans la pièce (mm)",
                           "ε_p")
        self.c_ep = self.g_ep.plot(pen=pg.mkPen("k", width=3), name="référence")
        self.c_ep_sans = self.g_ep.plot(pen=pg.mkPen("#1f77b4", width=2, style=Qt.DashLine),
                                        name="sans mécanosorption")
        self.c_M = self.g_ep.plot(pen=pg.mkPen("#c0392b", width=1), name="humidité M / 100")
        self.vue = VueAjustee(self, 200, 260)
        self.zone.addWidget(self.g_s, 1)
        self.zone.addWidget(self.g_ep, 1)
        self.zone.addWidget(self.vue)

    def calculer(self) -> None:
        self.sans = self.releve(moteurs.config_modifiee({"viscosite.mecanosorption": 0.0}))
        super().calculer()

    def apres_calcul(self) -> None:
        self.c_ref.setData(self.d["t_s"], self.d["sigma_MPa"])
        self.c_sans.setData(self.sans["t_s"], self.sans["sigma_MPa"])
        self.ep_max = max(float(self.d["eps_p"].max()), float(self.sans["eps_p"].max()), 1e-6)
        self.g_ep.setYRange(0.0, max(self.ep_max, float(self.d["M"].max()) / 100.0) * 1.05)

    def _sans_a(self, t: float) -> int:
        return int(np.clip(np.searchsorted(self.sans["t_s"], t), 0, len(self.sans["t_s"]) - 1))

    def dessiner(self, i: int) -> None:
        t = float(self.d["t_s"][i])
        j = self._sans_a(t)
        z0 = self.d["z0_mm"]
        self.c_ep.setData(z0, self.d["eps_p"][i])
        self.c_ep_sans.setData(z0, self.sans["eps_p"][j])
        self.c_M.setData(z0, self.d["M"][i] / 100.0)
        self.ligne.setValue(t)
        ep_moy = float(np.mean(self.d["eps_p"][i]))                       # couches de même épaisseur initiale
        ep_moy_sans = float(np.mean(self.sans["eps_p"][j]))
        s, s_sans = float(self.d["sigma_MPa"][i]), float(self.sans["sigma_MPa"][j])
        self._amortisseurs((ep_moy, s), (ep_moy_sans, s_sans))
        self.dernier = {"sigma": s, "sigma_sans": s_sans, "ep_moy": ep_moy, "ep_moy_sans": ep_moy_sans}
        self.info.setText(self.texte_instant(i) + f"<br>sans mécanosorption : σ = {s_sans:.2f} MPa · ε_p moyenne "
                          f"{ep_moy:.3f} (référence) contre {ep_moy_sans:.3f}")

    def _amortisseurs(self, ref: tuple, sans: tuple) -> None:
        """Deux amortisseurs (piston dans un cylindre) : la tige sort de la déformation visqueuse moyenne ε_p ;
        la flèche au-dessus est la contrainte σ portée (même échelle pour les deux)."""
        sc = self.vue.scene()
        sc.clear()
        stylo = QPen(QColor("#333333"), 2)
        s_max = max(float(np.max(self.d["sigma_MPa"])), float(np.max(self.sans["sigma_MPa"])), 1e-9)
        for x, (ep, s), coul, lib in ((0.0, ref, QColor("#333333"), "réf."),
                                      (90.0, sans, QColor("#1f77b4"), "sans MS")):
            d = 120.0 * ep / max(self.ep_max, 1e-9)
            sc.addRect(x, 0.0, 50.0, 120.0, stylo)                                 # cylindre
            sc.addRect(x + 4, d, 42.0, 8.0, QPen(Qt.NoPen), QBrush(coul))          # piston
            sc.addLine(x + 25, -40.0, x + 25, d, QPen(coul, 4))                    # tige
            lf = 110.0 * s / s_max                                                 # flèche de la contrainte
            fleche = QPen(QColor("#c0392b"), 5)
            sc.addLine(x + 25, -45.0 - lf, x + 25, -45.0, fleche)
            sc.addLine(x + 17, -55.0, x + 25, -45.0, fleche)
            sc.addLine(x + 33, -55.0, x + 25, -45.0, fleche)
            t = sc.addText(f"{lib}\nσ = {s:.2f} MPa")
            t.setPos(x - 5, 125.0)
        sc.setSceneRect(-10, -170, 170, 340)
        self.vue.ajuster()
