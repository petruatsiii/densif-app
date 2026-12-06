"""E7 : pesées datées de chaque pièce (onglets « Suivi conditionnement » et « Suivi pièces »), lecture seule.

Historique d'une pièce = pesées de son échantillon entier (avant découpe) puis pesées de la pièce. Humidité de
chaque pesée = masse / m0 − 1 (m0 de la ligne). Sert au profil d'humidité initial (hydrique/historique.py).
"""
from __future__ import annotations

import datetime as dt

import openpyxl


def _lire(ws, col_m0: int, col_p1: int = 9) -> dict:
    out, dates, heures = {}, None, None
    for r in ws.iter_rows(values_only=True):
        if not r or r[0] is None:
            continue
        if r[0] == "Date de la pesée →":
            dates = r
        elif r[0] == "Heure →":
            heures = r
        elif isinstance(r[0], str) and r[0].startswith("Humidité à chaque"):
            break
        elif dates is not None and heures is not None and isinstance(r[0], str) and len(r) > col_m0 \
                and isinstance(r[col_m0], (int, float)) and r[col_m0] > 0 and r[0] not in out:
            pts = []
            for j in range(col_p1, min(len(r), len(dates))):
                if isinstance(dates[j], dt.datetime) and isinstance(r[j], (int, float)):
                    h = heures[j] if j < len(heures) and isinstance(heures[j], dt.time) else dt.time(12, 0)
                    pts.append((dt.datetime.combine(dates[j].date(), h), 100.0 * (r[j] / r[col_m0] - 1.0)))
            out[r[0]] = pts
    return out


def attacher(essais, chemin_excel, journal=print) -> None:
    wb = openpyxl.load_workbook(chemin_excel, data_only=True, read_only=True)
    ech = _lire(wb["Suivi conditionnement"], 2)
    pie = _lire(wb["Suivi pièces"], 3)
    n = 0
    for e in essais:
        p = pie.get(e.code, [])
        t0 = p[0][0] if p else None
        h = [x for x in ech.get(e.echantillon, []) if t0 is None or x[0] < t0] + p
        if len(h) >= 2:
            e.historique_M = [(t.isoformat(), M) for t, M in h]
            n += 1
    journal(f"  historiques de pesées : {n} pièces (profil d'humidité initial, E7)")
