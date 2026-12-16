"""Mesures complémentaires faites APRÈS les essais, sans modifier l'Excel (lecture seule).

1. Masses anhydres mesurées à l'étuve (`donnees/masses_anhydres_etuve.csv`) :
       code;masse_anhydre_g
       B11a.3;17.62
   Pièce densifiée séchée à 103 °C jusqu'à masse constante. Remplace la masse anhydre ESTIMÉE (masse sèche de
   l'échantillon au prorata de la longueur) : M0 = m_avant / m0 − 1 et ρ0 = m0 / V0 deviennent mesurées. Ces pièces
   ne sont plus moyennées par échantillon (E4b). ⚪ La pièce densifiée a pu perdre un peu de matière à chaud
   (dégradation, extractibles) : M0 peut être légèrement surestimée pour les pièces restées longtemps à 170 °C.
"""
from __future__ import annotations

import csv
from pathlib import Path


def lire_csv(chemin: Path) -> dict:
    out = {}
    if not chemin.exists():
        return out
    with chemin.open(encoding="utf-8-sig") as f:
        for r in csv.reader(f, delimiter=";"):
            if not r or r[0].strip().startswith("#") or r[0].strip().lower() == "code" or len(r) < 2:
                continue
            try:
                out[r[0].strip()] = float(r[1].replace(",", "."))
            except ValueError:
                continue
    return out


def appliquer_masses_etuve(essais, chemin: Path, journal=print) -> int:
    m = lire_csv(chemin)
    n = 0
    for e in essais:
        if e.code in m and m[e.code] > 0:
            e.m0_g = m[e.code]
            if e.L0_mm and e.W0_mm and e.e0_mm:
                e.rho0 = 1e6 * e.m0_g / (e.L0_mm * e.W0_mm * e.e0_mm)
            if e.m_avant_g:
                e.M0_pct = 100.0 * (e.m_avant_g / e.m0_g - 1.0)
            e.M0_source = "masse anhydre mesurée à l'étuve"
            e.m0_etuve = True
            n += 1
    if m:
        journal(f"  masses anhydres mesurées à l'étuve : {n} pièces ({chemin.name}) — humidité et densité mesurées")
        inconnus = [c for c in m if not any(e.code == c for e in essais)]
        if inconnus:
            journal(f"    ⚠ codes inconnus dans {chemin.name} : {', '.join(inconnus)}")
    return n
