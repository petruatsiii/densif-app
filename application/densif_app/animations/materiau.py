"""Animations du matériau (une couche, sans simulation dans le temps) : transition vitreuse, modules de la paroi,
cellules. Chaque valeur dessinée est calculée par le moteur C++ (densif_core) avec les constantes de référence ;
la géométrie des cellules dessinées n'est qu'une illustration réglée sur les repères du moteur (ε_y, ε_1, ε_D)."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .commun import Curseur, VueAjustee, graphe, parametres_reference, valeur_materiau


class _AnimationMinuteur(QWidget):
    """Base : un bouton « Animer » fait avancer un curseur pas à pas jusqu'à une valeur."""

    def __init__(self):
        super().__init__()
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(30)
        self.minuteur.timeout.connect(self._tic)
        self._anim = None

    def animer_curseur(self, curseur: Curseur, de: float, a: float, pas: float) -> None:
        self._anim = (curseur, a, pas)
        curseur.regler(de)
        self.minuteur.start()

    def _tic(self) -> None:
        c, a, pas = self._anim
        v = c.valeur() + pas
        if v > a + 1e-12:
            self.minuteur.stop()
            return
        c.regler(v)

    def arreter(self) -> None:
        self.minuteur.stop()


def _explication(texte: str) -> QLabel:
    exp = QLabel(texte + " Toutes les valeurs sont calculées par le moteur C++ (constantes de référence).")
    exp.setWordWrap(True)
    return exp


class AnimationTransitionVitreuse(_AnimationMinuteur):
    """Tg(M) de la paroi (Kwei, lignine en place) : un point (T, M) passe de l'état vitreux (sous la courbe) à l'état
    caoutchoutique (au-dessus) ; à droite, le module de la paroi Es(T) à cette humidité (loi en place) et le point."""
    titre = "Transition vitreuse et module de la paroi"
    bloc = "tg"

    def __init__(self):
        super().__init__()
        import pyqtgraph as pg
        pg.setConfigOptions(background="w", foreground="k", antialias=True)
        self.p = parametres_reference()
        lay = QVBoxLayout(self)
        lay.addWidget(_explication("La paroi est vitreuse (raide) quand T < Tg(M) et caoutchoutique (molle) au-dessus. "
                                   "L'eau abaisse Tg (loi de Kwei) : à humidité élevée, la paroi devient molle à plus "
                                   "basse température."))
        g = QHBoxLayout()
        self.g_tg = pg.PlotWidget(title="Tg(M) de la paroi et point (M, T)")
        self.g_tg.setLabel("bottom", "humidité M (%)")
        self.g_tg.setLabel("left", "température (°C)")
        self.g_es = pg.PlotWidget(title="Module de la paroi Es(T) à l'humidité choisie")
        self.g_es.setLabel("bottom", "température T (°C)")
        self.g_es.setLabel("left", "Es (MPa)")
        self.g_es.setLogMode(x=False, y=True)
        g.addWidget(self.g_tg)
        g.addWidget(self.g_es)
        lay.addLayout(g, 1)
        self.c_T = Curseur("température T", "°C", 0.0, 240.0, 20.0, 240, self.dessiner)
        self.c_M = Curseur("humidité M", "%", 0.0, 30.0, 12.0, 300, self.dessiner)
        lay.addWidget(self.c_T)
        lay.addWidget(self.c_M)
        b = QHBoxLayout()
        self.b_animer = QPushButton("Animer : chauffer de 20 à 170 °C")
        self.b_animer.clicked.connect(self.animer)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        b.addWidget(self.b_animer)
        b.addWidget(self.info, 1)
        lay.addLayout(b)
        self.dessiner()

    def valeurs(self, T: float, M: float) -> dict:
        """Grandeurs affichées, toutes calculées par le moteur C++."""
        import densif_core
        Tg = float(densif_core.Tg_paroi(M, self.p))
        return {"Tg_C": Tg, "T_etoile_C": T - Tg, "Es_MPa": float(densif_core.module_paroi_en_place(T, M, self.p))}

    def dessiner(self) -> None:
        if not hasattr(self, "c_M"):
            return
        import densif_core
        import pyqtgraph as pg
        T, M = self.c_T.valeur(), self.c_M.valeur()
        Mg = np.linspace(0.0, 30.0, 301)
        Tg = densif_core.Tg_paroi(Mg, self.p)
        self.g_tg.clear()
        self.g_tg.plot(Mg, Tg, pen=pg.mkPen("k", width=2))
        v = self.valeurs(T, M)
        vitreux = v["T_etoile_C"] < 0
        coul = "#1f77b4" if vitreux else "#c0392b"
        self.g_tg.plot([M], [T], pen=None, symbol="o", symbolSize=14, symbolBrush=coul)
        self.g_tg.setYRange(-20, 260)
        Tg_ = np.linspace(0.0, 240.0, 241)
        self.g_es.clear()
        self.g_es.plot(Tg_, densif_core.module_paroi_en_place(Tg_, np.full_like(Tg_, M), self.p),
                       pen=pg.mkPen("k", width=2))
        self.g_es.plot([T], [v["Es_MPa"]], pen=None, symbol="o", symbolSize=14, symbolBrush=coul)
        self.dernier = v
        self.info.setText(f"Tg = {v['Tg_C']:.1f} °C ; T* = T − Tg = {v['T_etoile_C']:+.1f} °C → "
                          f"<b>{'vitreux' if vitreux else 'caoutchoutique'}</b> ; Es = {v['Es_MPa']:.0f} MPa.")

    def animer(self) -> None:
        self.animer_curseur(self.c_T, 20.0, 170.0, 1.0)


class _AnimationCouche(_AnimationMinuteur):
    """Base : une couche à (T, M, ρ0) ; état mécanique par densif_core.etats_couches (le bloc « modules »)."""

    def __init__(self):
        super().__init__()
        self.p = parametres_reference()
        self.rho_paroi = valeur_materiau("rho_paroi")

    def rho_rel(self) -> float:
        return self.c_rho.valeur() / self.rho_paroi

    def etat(self, T, M, n: int | None = None):
        """État mécanique C++ de couches indépendantes (T et M scalaires ou tableaux)."""
        import densif_core
        T = np.atleast_1d(np.asarray(T, float))
        M = np.atleast_1d(np.asarray(M, float))
        if n is not None:
            T, M = np.full(n, T[0]), np.full(n, M[0])
        return densif_core.etats_couches(T, M, self.rho_rel(), self.p)


class AnimationModulesParoi(_AnimationCouche):
    titre = "Modules de paroi : la raideur chute en passant Tg"
    bloc = "paroi"

    def __init__(self):
        super().__init__()
        import pyqtgraph as pg
        lay = QVBoxLayout(self)
        lay.addWidget(_explication(
            "En chauffant, la paroi passe de vitreuse à caoutchoutique : son module Es chute de plusieurs décades "
            "autour de Tg, et avec lui le module de la couche E (solide cellulaire) et le seuil d'effondrement σ_c. "
            "Sous ε_y = fin de la partie élastique, la couche se comprime élastiquement ; au-delà, elle s'effondre."))
        g = QHBoxLayout()
        self.g_E = graphe("Modules en fonction de la température", "température T (°C)", "MPa", log_y=True)
        self.c_Es = self.g_E.plot(pen=pg.mkPen("k", width=3), name="paroi Es")
        self.c_E = self.g_E.plot(pen=pg.mkPen("#1f77b4", width=2), name="couche E (solide cellulaire)")
        self.c_Er = self.g_E.plot(pen=pg.mkPen("#7f8c8d", width=1, style=Qt.DashLine), name="parois effondrées E_r")
        self.p_E = self.g_E.plot(pen=None, symbol="o", symbolSize=12, symbolBrush="#c0392b")
        self.g_s = graphe("Élastique contre effondrement", "température T (°C)", "MPa  ·  ε_y × 100")
        self.g_s.setLogMode(x=False, y=True)
        self.c_sc = self.g_s.plot(pen=pg.mkPen("#c0392b", width=3), name="seuil d'effondrement σ_c (MPa)")
        self.c_ey = self.g_s.plot(pen=pg.mkPen("#27ae60", width=2, style=Qt.DashLine),
                                  name="fin élastique ε_y × 100")
        self.p_s = self.g_s.plot(pen=None, symbol="o", symbolSize=12, symbolBrush="#c0392b")
        self.tg = [pg.InfiniteLine(angle=90, pen=pg.mkPen("#8e44ad", width=1, style=Qt.DashLine), label="Tg",
                                   labelOpts={"position": 0.9}) for _ in range(2)]
        self.g_E.addItem(self.tg[0])
        self.g_s.addItem(self.tg[1])
        g.addWidget(self.g_E)
        g.addWidget(self.g_s)
        lay.addLayout(g, 1)
        self.c_T = Curseur("température T", "°C", 20.0, 220.0, 20.0, 200, self.dessiner_point)
        self.c_M = Curseur("humidité M", "%", 0.0, 25.0, 10.0, 250, self.dessiner)
        self.c_rho = Curseur("masse volumique anhydre ρ0", "kg/m³", 250.0, 550.0, 370.0, 300, self.dessiner, 0)
        for c in (self.c_T, self.c_M, self.c_rho):
            lay.addWidget(c)
        b = QHBoxLayout()
        self.b_animer = QPushButton("Animer : chauffer de 20 à 200 °C")
        self.b_animer.clicked.connect(lambda: self.animer_curseur(self.c_T, 20.0, 200.0, 1.0))
        self.info = QLabel("")
        self.info.setWordWrap(True)
        b.addWidget(self.b_animer)
        b.addWidget(self.info, 1)
        lay.addLayout(b)
        self.dessiner()

    def dessiner(self) -> None:
        if not hasattr(self, "c_rho"):
            return
        import densif_core
        M = self.c_M.valeur()
        self.T = np.linspace(20.0, 220.0, 201)
        et = self.etat(self.T, np.full_like(self.T, M))
        self.et = et
        self.ey = densif_core.reperes_squelette(et)["ey"]
        self.Es = densif_core.module_paroi_en_place(self.T, np.full_like(self.T, M), self.p)
        self.c_Es.setData(self.T, self.Es)
        self.c_E.setData(self.T, et.E)
        self.c_Er.setData(self.T, et.E_r) if et.E_r is not None else self.c_Er.setData([], [])
        self.c_sc.setData(self.T, et.sc)
        self.c_ey.setData(self.T, 100.0 * self.ey)
        tg = float(densif_core.Tg_paroi(M, self.p))
        for l in self.tg:
            l.setValue(tg)
        self.Tg = tg
        self.dessiner_point()

    def dessiner_point(self) -> None:
        if not hasattr(self, "et"):
            return
        import densif_core
        T, M = self.c_T.valeur(), self.c_M.valeur()
        et = self.etat(T, M)
        Es = float(densif_core.module_paroi_en_place(T, M, self.p))
        ey = float(densif_core.reperes_squelette(et)["ey"][0])
        self.p_E.setData([T], [float(et.E[0])])
        self.p_s.setData([T], [float(et.sc[0])])
        self.dernier = {"Es_MPa": Es, "E_MPa": float(et.E[0]), "sc_MPa": float(et.sc[0]), "ey": ey, "Tg_C": self.Tg}
        etat = "vitreuse" if T < self.Tg else "caoutchoutique"
        self.info.setText(f"T = {T:.0f} °C, Tg = {self.Tg:.1f} °C : paroi <b>{etat}</b> · Es = {Es:.0f} MPa · "
                          f"E = {et.E[0]:.1f} MPa · σ_c = {et.sc[0]:.2f} MPa · ε_y = {ey:.3f}")


class AnimationCellules(_AnimationCouche):
    titre = "Cellules : flexion, effondrement, densification"
    bloc = "cellulaire"

    PHASES = {"elastique": ("élastique : les parois fléchissent", "#27ae60"),
              "effondrement": ("effondrement : les parois flambent, les rangées s'écrasent une à une", "#e67e22"),
              "densification": ("densification : les parois se touchent, la contrainte monte vite", "#c0392b")}

    def __init__(self):
        super().__init__()
        import pyqtgraph as pg
        lay = QVBoxLayout(self)
        lay.addWidget(_explication(
            "Le bois est un nid d'abeilles de cellules (solide cellulaire de Gibson et Ashby). Comprimées, les parois "
            "fléchissent d'abord (élastique, jusqu'à ε_y), puis flambent et s'effondrent rangée par rangée (plateau "
            "de contrainte, jusqu'à ε_1), enfin les parois se touchent (densification, vers ε_D) et la contrainte "
            "monte vite. Courbe σ(ε) = squelette de la couche du moteur C++ ; le dessin suit ses repères."))
        g = QHBoxLayout()
        self.vue = VueAjustee(self, 320, 700)
        self.g = graphe("Contrainte-déformation de la couche (squelette)", "déformation ε", "σ (MPa)")
        self.g.setLogMode(x=False, y=True)
        self.c_s = self.g.plot(pen=pg.mkPen("k", width=3), name="σ(ε)")
        self.p_s = self.g.plot(pen=None, symbol="o", symbolSize=14, symbolBrush="#c0392b")
        self.reperes = [pg.InfiniteLine(angle=90, pen=pg.mkPen(c, width=1, style=Qt.DashLine), label=lib,
                                        labelOpts={"position": 0.92})
                        for c, lib in (("#27ae60", "ε_y"), ("#e67e22", "ε_1"), ("#c0392b", "ε_D"))]
        for r in self.reperes:
            self.g.addItem(r)
        g.addWidget(self.vue, 1)
        g.addWidget(self.g, 1)
        lay.addLayout(g, 1)
        self.c_eps = Curseur("déformation ε", "", 0.0, 0.72, 0.0, 288, self.dessiner_point, 3)
        self.c_T = Curseur("température T", "°C", 20.0, 200.0, 150.0, 180, self.dessiner, 0)
        self.c_M = Curseur("humidité M", "%", 0.0, 25.0, 10.0, 250, self.dessiner)
        self.c_rho = Curseur("masse volumique anhydre ρ0", "kg/m³", 250.0, 550.0, 370.0, 300, self.dessiner, 0)
        for c in (self.c_eps, self.c_T, self.c_M, self.c_rho):
            lay.addWidget(c)
        b = QHBoxLayout()
        self.b_animer = QPushButton("Animer : comprimer de 0 à 0.70")
        self.b_animer.clicked.connect(lambda: self.animer_curseur(self.c_eps, 0.0, 0.70, 0.0025))
        self.info = QLabel("")
        self.info.setWordWrap(True)
        b.addWidget(self.b_animer)
        b.addWidget(self.info, 1)
        lay.addLayout(b)
        self.dessiner()

    def dessiner(self) -> None:
        if not hasattr(self, "c_rho"):
            return
        import densif_core
        T, M = self.c_T.valeur(), self.c_M.valeur()
        self.eps = np.linspace(0.0, 0.72, 289)
        et = self.etat(T, M, n=len(self.eps))
        self.sig = densif_core.squelette(self.eps, et)[0]
        r = densif_core.reperes_squelette(et)
        self.ey, self.e1, self.eD = float(r["ey"][0]), float(r["e1"][0]), float(r["eD"][0])
        self.E, self.sc = float(et.E[0]), float(et.sc[0])
        # courbe tracée jusqu'à 0.97 ε_D : au-delà, la contrainte de densification diverge (parois en contact)
        ok = (self.sig > 0) & (self.eps <= 0.97 * self.eD)
        self.c_s.setData(self.eps[ok], self.sig[ok])
        self.g.setXRange(0.0, 0.72, padding=0.02)
        for l, v in zip(self.reperes, (self.ey, self.e1, self.eD)):
            l.setValue(v)
        self.dessiner_point()

    def phase(self, e: float) -> str:
        return "elastique" if e <= self.ey else ("effondrement" if e <= self.e1 else "densification")

    def dessiner_point(self) -> None:
        if not hasattr(self, "sig"):
            return
        import densif_core
        e = self.c_eps.valeur()
        et = self.etat(self.c_T.valeur(), self.c_M.valeur())
        s = float(densif_core.squelette([e], et)[0][0])
        if 0 < s and e <= 0.97 * self.eD:
            self.p_s.setData([e], [s])
        else:
            self.p_s.setData([], [])
        ph = self.phase(e)
        self.dernier = {"eps": e, "sigma_MPa": s, "phase": ph, "ey": self.ey, "e1": self.e1, "eD": self.eD}
        self._nid(e, ph)
        self.info.setText(f"ε = {e:.3f} · σ = {s:.3f} MPa · <b>{self.PHASES[ph][0]}</b><br>E = {self.E:.1f} MPa · "
                          f"σ_c = {self.sc:.3f} MPa · ε_y = {self.ey:.3f} · ε_1 = {self.e1:.3f} · ε_D = {self.eD:.3f}")

    def _deformations_rangees(self, e: float, n: int) -> list[float]:
        """Illustration : déformation de chaque rangée de cellules, de moyenne e. Élastique : toutes pareilles ;
        effondrement : les rangées passent une à une de ε_y à ε_1 (de bas en haut) ; densification : toutes
        pareilles jusqu'à ε_D."""
        if e <= self.ey or e > self.e1 or self.e1 <= self.ey:
            return [e] * n
        x = (e - self.ey) / (self.e1 - self.ey) * n                # rangées effondrées (fraction comprise)
        return [self.e1 if k < math.floor(x) else (self.ey + (x - k) * (self.e1 - self.ey) if k < x else self.ey)
                for k in range(n)]

    def _nid(self, e: float, ph: str) -> None:
        sc = self.vue.scene()
        sc.clear()
        n_r, n_c, a = 9, 4, 22.0                                    # rangées, colonnes, côté de l'hexagone
        hauteur0 = a * math.sqrt(3.0)                               # hauteur d'une cellule au repos
        H0 = (n_r + 1) / 2 * hauteur0                               # nid d'abeilles : rangées décalées d'une demi-cellule
        coul = QColor(self.PHASES[ph][1])
        stylo = QPen(coul, 3)
        y, haut = 0.0, 0.0
        for k, ek in enumerate(self._deformations_rangees(e, n_r)):
            hk = hauteur0 * max(1.0 - ek, 0.02)
            flamb = 0.0 if ek <= self.ey else min((ek - self.ey) / max(self.e1 - self.ey, 1e-9), 1.0)
            for j in range(n_c):
                x0 = j * 3.0 * a + (1.5 * a if k % 2 else 0.0)
                sc.addPath(self._hexagone(x0, -y - hk, a, hk, flamb), stylo)
            haut = y + hk
            y += hk / 2
        gris = QBrush(QColor("#7f8c8d"))
        larg = n_c * 3.0 * a + 1.5 * a
        sc.addRect(-10.0, 0.0, larg + 20, 8.0, QPen(Qt.NoPen), gris)            # plateaux
        sc.addRect(-10.0, -haut - 8.0, larg + 20, 8.0, QPen(Qt.NoPen), gris)
        sc.addRect(-10.0, -H0, larg + 20, H0, QPen(QColor("#bbbbbb"), 1, Qt.DashLine))
        sc.setSceneRect(-20, -H0 - 20, larg + 40, H0 + 40)
        self.vue.ajuster()

    @staticmethod
    def _hexagone(x0: float, y0: float, a: float, h: float, flamb: float) -> QPainterPath:
        """Hexagone (sommets à gauche et à droite) de hauteur h ; les parois inclinées se plient vers l'extérieur
        (flambement) d'autant plus que flamb (0..1) est grand."""
        g, d = QPointF(x0, y0 + h / 2), QPointF(x0 + 2 * a, y0 + h / 2)
        hg, hd = QPointF(x0 + a / 2, y0), QPointF(x0 + 1.5 * a, y0)
        bg, bd = QPointF(x0 + a / 2, y0 + h), QPointF(x0 + 1.5 * a, y0 + h)
        pli = 0.6 * a * flamb
        p = QPainterPath(hg)
        p.lineTo(hd)
        p.quadTo(QPointF(d.x() + pli, (hd.y() + d.y()) / 2), d)
        p.quadTo(QPointF(d.x() + pli, (d.y() + bd.y()) / 2), bd)
        p.lineTo(bg)
        p.quadTo(QPointF(g.x() - pli, (bg.y() + g.y()) / 2), g)
        p.quadTo(QPointF(g.x() - pli, (g.y() + hg.y()) / 2), hg)
        return p
