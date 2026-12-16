"""Affichage de l'avancement des calculs longs (console et journal) : étape k/N, temps écoulé, temps restant estimé."""
from __future__ import annotations

import time


def _hms(s: float) -> str:
    s = int(max(s, 0))
    return f"{s // 3600:d} h {s % 3600 // 60:02d} min" if s >= 3600 else f"{s // 60:d} min {s % 60:02d} s"


class Avancement:
    """a = Avancement(N, "évaluation des pièces", journal) ; a.pas("C1a.1") après chaque élément.
    N = None : total inconnu (calibration) ; on affiche le nombre d'étapes et la durée moyenne d'une étape.
    tous : affiche une ligne toutes les `tous` étapes (et toujours la dernière)."""

    def __init__(self, total: int | None, libelle: str, journal=print, tous: int = 1):
        self.total, self.libelle, self.journal, self.tous = total, libelle, journal or (lambda *a: None), max(1, tous)
        self.k, self.t0 = 0, time.time()

    def pas(self, info: str = "") -> None:
        self.k += 1
        dt = time.time() - self.t0
        fin = self.total is not None and self.k >= self.total
        if self.k % self.tous and not fin:
            return
        if self.total:
            reste = dt / self.k * (self.total - self.k)
            txt = (f"  [{self.libelle}] {self.k}/{self.total} ({100 * self.k / self.total:.0f} %) — écoulé "
                   f"{_hms(dt)}, reste ≈ {_hms(reste)}")
        else:
            txt = f"  [{self.libelle}] étape {self.k} — écoulé {_hms(dt)} ({dt / self.k:.1f} s par étape)"
        self.journal(txt + (f" — {info}" if info else ""))
