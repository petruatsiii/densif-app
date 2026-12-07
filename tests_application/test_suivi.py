"""J4 : suivi du calcul. Pas à pas (pas suivant, sous-calcul suivant) puis calcul continu = calcul d'un coup
(identique au bit près) ; l'interface reste réactive pendant le calcul (calcul hors du fil principal) ; la page
s'affiche et se pilote sans écran."""
import time

import numpy as np
import pytest
from PySide6.QtCore import QEventLoop, QTimer

import densif_core as dc
from densif_app import moteurs
from densif_app.suivi import Controleur, PageSuivi


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def essai():
    return next(e for e in moteurs.essais() if e.phase == "A" and e.t_maintien_min > 0)


class Recepteur:
    """Collecte les émissions d'un signal (connecté AVANT d'envoyer les ordres : pas de course)."""

    def __init__(self, signal):
        self.recus = []
        signal.connect(self.recus.append)

    def attendre(self, n=None, delai_s=60.0):
        """Attend la n-ième émission (la suivante si n est None) ; la renvoie (None si délai dépassé)."""
        n = len(self.recus) + 1 if n is None else n
        from PySide6.QtWidgets import QApplication
        t0 = time.perf_counter()
        while len(self.recus) < n and time.perf_counter() - t0 < delai_s:
            QApplication.processEvents(QEventLoop.AllEvents, 20)
            time.sleep(0.001)
        return self.recus[n - 1] if len(self.recus) >= n else None

    def ordre(self, f, delai_s=60.0):
        """Envoie un ordre et attend l'émission qu'il provoque (cible fixée AVANT l'ordre)."""
        n = len(self.recus) + 1
        f()
        return self.attendre(n, delai_s)

    def calme(self, duree_s=0.4, delai_s=10.0):
        """Attend qu'aucune émission n'arrive pendant duree_s."""
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < delai_s:
            n = len(self.recus)
            self.attendre(n + 1, duree_s)
            if len(self.recus) == n:
                return


def attendre(signal, delai_ms=60000):
    """Prochaine émission d'un signal (pour un signal émis APRÈS l'appel : fini)."""
    return Recepteur(signal).attendre(delai_s=delai_ms / 1000)


def test_pas_a_pas_comme_un_coup(app, essai):
    cfg = moteurs.configuration()
    ref = dc.Simulation(essai, cfg, avec_maintien=True)
    ref.simuler()
    ctrl = Controleur(dc.Simulation(essai, cfg, avec_maintien=True))
    blocs = []
    r, rf = Recepteur(ctrl.instantane), Recepteur(ctrl.fini)
    try:
        for _ in range(3):                                   # pas complets
            r.ordre(ctrl.pas_suivant)
        while "mecanique" not in blocs[-8:] and len(blocs) < 3000:   # sous-calculs jusque dans la charge
            blocs.append(r.ordre(ctrl.sous_calcul_suivant)["bloc"])
        for _ in range(8):
            blocs.append(r.ordre(ctrl.sous_calcul_suivant)["bloc"])
        ctrl.lancer()
        fin = rf.attendre(1)
    finally:
        ctrl.arreter()
    assert fin is not None and fin["termine"]
    assert {"thermique", "sechage", "modules", "mecanique"} <= set(blocs)
    a, b = ctrl.sim.resultat(), ref.resultat()
    for k in ("t_s", "sigma_MPa", "course_bois_mm", "eps_couches", "T_couches", "M_couches", "sigma_maintien_MPa"):
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)
    assert fin["chronos"]["pas"] == ref.chronos()["pas"]


def test_interface_reactive(app, essai):
    """Pendant un calcul long (pas de temps 100 fois plus fin), la boucle d'événements du fil principal tourne."""
    sim = dc.Simulation(essai, moteurs.configuration(), avec_maintien=True, dt=0.001)
    ctrl = Controleur(sim)
    instants = []
    tic = QTimer()
    tic.timeout.connect(lambda: instants.append(time.perf_counter()))
    tic.start(10)
    rf = Recepteur(ctrl.fini)
    try:
        t0 = time.perf_counter()
        ctrl.lancer()
        fin = rf.attendre(1, 300.0)
        duree = time.perf_counter() - t0
    finally:
        tic.stop()
        ctrl.arreter()
    assert fin is not None and duree > 0.3
    ecarts = np.diff(instants)
    assert len(instants) > 0.3 * duree / 0.010          # le minuteur du fil principal a tourné pendant le calcul
    assert np.max(ecarts) < 0.5                           # aucune attente d'une demi-seconde


def test_pause(app, essai):
    sim = dc.Simulation(essai, moteurs.configuration(), avec_maintien=True, dt=0.005)
    ctrl = Controleur(sim)
    r = Recepteur(ctrl.instantane)
    try:
        r.ordre(ctrl.lancer)
        ctrl.pause()
        r.calme()                                            # tranche en cours, puis plus rien
        n, t = len(r.recus), r.recus[-1]["t_s"]
        assert not r.recus[-1]["termine"]
        assert r.attendre(n + 1, 0.5) is None                # arrêté : aucun instantané, temps simulé figé
        assert ctrl.travailleur.sim.t_s == t
        assert r.ordre(ctrl.lancer, 5.0)["t_s"] > t          # reprise
    finally:
        ctrl.arreter()


def test_page(app, essai):
    p = PageSuivi([essai])
    p.remplir()
    p.nouveau()
    r, rf = Recepteur(p.ctrl.instantane), Recepteur(p.ctrl.fini)
    r.ordre(lambda: p._ordre("sous_calcul_suivant"))
    r.ordre(lambda: p._ordre("pas_suivant"))
    p._ordre("lancer")
    d = rf.attendre(1)
    app.processEvents()
    assert d["termine"]
    assert p.table_couches.rowCount() == len(d["etat"]["T_C"])
    assert "Calcul terminé" in p.compteurs.text()
    assert p.histoire_t and p.histoire_s[-1] == d["etat"]["sigma_MPa"]
    p.fermer()
