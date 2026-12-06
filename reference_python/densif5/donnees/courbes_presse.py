"""Lecture des exports texte de la presse Zwick (testXpert III).

Format : en-têtes, puis trois colonnes « Test time (s) | Standard force (N) |
Standard travel (mm) », virgule décimale, tabulations. Traitement :
  1. tare de la force (médiane des premiers points, avant contact) ;
  2. origine au CONTACT (force > max(30 N, 1 % du maximum)) : l'approche
     rapide de la traverse est retirée ;
  3. découpage en phases : charge, maintien, ouverture avec suivi (la presse
     garde ~10-80 N et suit le bois), coupure au retour rapide de la traverse.
Le code de la pièce est lu dans le nom du fichier (ex. « D8a_2.TXT » -> D8a.2).
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from .essai import Courbe

RE_CODE = re.compile(r"([A-Z]\d{1,2}[a-z])[\s._-]?([1-3])(?!\d)")
SEUIL_CONTACT_N = 30.0
SEUIL_SUIVI_N = 200.0
VITESSE_RETOUR_MM_S = -1.5


class ErreurCourbe(Exception):
    pass


def code_depuis_nom(nom: str) -> str | None:
    m = RE_CODE.search(Path(nom).name)
    return f"{m.group(1)}.{m.group(2)}" if m else None


def _nombre(x: str) -> float | None:
    try:
        return float(x.strip().strip('"').replace(",", "."))
    except ValueError:
        return None


def lire_brut(chemin: Path) -> np.ndarray:
    """Tableau (n, 3) : temps (s), force (N), course (mm)."""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            lignes = Path(chemin).read_text(encoding=enc).splitlines()
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ErreurCourbe(f"Encodage illisible : {chemin}")
    data = []
    for l in lignes:
        morceaux = [m for m in l.split("\t") if m.strip()]
        if len(morceaux) >= 3:
            vals = [_nombre(m) for m in morceaux[:3]]
            if all(v is not None for v in vals):
                data.append(vals)
    if len(data) < 20:
        raise ErreurCourbe(f"{Path(chemin).name} : moins de 20 lignes numériques (format inattendu)")
    return np.asarray(data, dtype=float)


def construire(brut: np.ndarray, fichier: str) -> Courbe:
    t, F, d = brut[:, 0], brut[:, 1].copy(), brut[:, 2]
    n0 = max(3, min(20, len(F) // 50))
    F = F - np.median(F[:n0])
    if abs(F.min()) > abs(F.max()):
        F = -F
    seuil = max(SEUIL_CONTACT_N, 0.01 * F.max())
    i0 = max(0, int(np.argmax(F > seuil)) - 1)
    sens = 1.0 if d[int(np.argmax(F))] >= d[i0] else -1.0
    t = t[i0:] - t[i0]
    d = sens * (d[i0:] - d[i0])
    F = F[i0:]
    # fin de charge : course maximale ; fin du maintien : la course quitte le maximum
    dmax = d.max()
    i_fin = int(np.argmax(d >= dmax - 0.005))
    i_ouv = i_fin
    while i_ouv + 1 < len(d) and d[i_ouv + 1] >= dmax - 0.03:
        i_ouv += 1
    # retour rapide de la traverse : coupe la courbe
    i_ret = len(d)
    for i in range(i_ouv + 1, len(d)):
        j = int(np.searchsorted(t, t[i] + 0.5))
        j = min(j, len(d) - 1)
        if j > i and (d[j] - d[i]) / (t[j] - t[i]) < VITESSE_RETOUR_MM_S:
            i_ret = i
            break
    t, d, F = t[:i_ret], d[:i_ret], F[:i_ret]
    i_suivi = next((i for i in range(i_ouv, len(F)) if F[i] < SEUIL_SUIVI_N), len(F) - 1)
    suivi_valide = len(F) - i_suivi > 5 and float(np.median(F[i_suivi:])) >= 10.0
    return Courbe(fichier=fichier, t=t, d=d, F=F, d_bois=d.copy(), i_fin_charge=i_fin,
                  i_ouverture=i_ouv, i_suivi=i_suivi, suivi_valide=suivi_valide)


def corriger_machine(c: Courbe, raideur_kN_mm: float | None) -> None:
    """Course du bois = course mesurée - F / k_machine (k en kN/mm)."""
    c.raideur_machine_kN_mm = raideur_kN_mm
    c.d_bois = c.d - (c.F / (raideur_kN_mm * 1000.0) if raideur_kN_mm else 0.0)


def lire_dossier(dossier: Path) -> tuple[dict[str, Courbe], list[str]]:
    """({code: Courbe}, messages)."""
    res, msg = {}, []
    if not Path(dossier).is_dir():
        return res, [f"Dossier de courbes introuvable : {dossier}"]
    for ch in sorted(Path(dossier).iterdir()):
        if ch.suffix.lower() not in (".txt", ".csv", ".dat"):
            continue
        code = code_depuis_nom(ch.name)
        if not code:
            msg.append(f"courbe ignorée ({ch.name}) : code de pièce absent du nom")
            continue
        try:
            res[code] = construire(lire_brut(ch), ch.name)
        except ErreurCourbe as err:
            msg.append(f"courbe ignorée : {err}")
    return res, msg
