"""Lecture SEULE du classeur du labo (jamais modifié).

Onglet « Paramètres » : niveaux du plan (T, v, t, H visées).
Onglet « Densification » : une ligne par essai. Les colonnes sont retrouvées
par le DÉBUT de leur libellé, pas par leur lettre.
"""
from __future__ import annotations

import re
import warnings
from pathlib import Path

COLONNES = {
    "N° de passage": "n", "Phase": "phase", "Humidité": "H",
    "Température (niveau)": "T_niv", "Vitesse (niveau)": "v_niv", "Relaxation (niveau)": "t_niv",
    "Réplicat": "replicat", "Ordre expérience": "ordre", "Échantillon": "echantillon",
    "Pièce": "piece", "Code pièce": "code",
    "Température visée": "T_C", "Vitesse de compression": "v_mm_min", "Temps de relaxation": "t_min",
    "Longueur L": "L_mm", "Hauteur R": "R_mm", "Largeur T (mm)": "W_mm", "Volume (cm³)": "V_cm3",
    "Masse avant": "m_avant_g", "Épaisseur initiale": "e0_mm", "Force max": "F_max_kN",
    "Épaisseur comprimée": "e_apres_mm", "Masse après": "m_apres_g",
    "Longueur après": "L_apres_mm", "Largeur T après": "W_apres_mm",
    "Masse anhydre pièce": "m0_g", "Humidité à la densification": "MC_pct",
}
TEXTE = {"phase", "H", "T_niv", "v_niv", "t_niv", "echantillon", "piece", "code"}
OBLIGATOIRES = ("n", "code", "T_C", "v_mm_min", "t_min", "e0_mm")


class ErreurExcel(Exception):
    pass


def _num(v):
    if v is None or v == "" or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", ".").strip())
    except ValueError:
        return None


def _txt(v) -> str:
    return "" if v is None else str(v).strip()


def ouvrir(chemin: Path):
    import openpyxl
    if not Path(chemin).exists():
        raise ErreurExcel(f"Classeur introuvable : {chemin}")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return openpyxl.load_workbook(chemin, data_only=True, read_only=True)


def lire_parametres(wb) -> dict:
    P = {"T_C": {}, "v_mm_min": {}, "t_min": {}, "H_cible": {}, "taux": 0.60, "H_ambiante_pct": 9.0}
    for r in wb["Paramètres"].iter_rows(values_only=True):
        a = _txt(r[0]) if r else ""
        b = r[1] if len(r) > 1 else None
        if re.fullmatch(r"H\d", a):
            P["H_cible"][a] = _num(r[2]) if len(r) > 2 else None
        elif re.fullmatch(r"T\d|Tamb", a) and _num(b) is not None:
            P["T_C"][a] = _num(b)
        elif re.fullmatch(r"v\d", a) and _num(b) is not None:
            P["v_mm_min"][a] = _num(b)
        elif re.fullmatch(r"t\d", a) and _num(b) is not None:
            P["t_min"][a] = _num(b)
        elif a.startswith("Taux de compression") and _num(b) is not None:
            x = _num(b)
            P["taux"] = x / 100.0 if x > 1.0 else x
        elif a.startswith("Humidité ambiante supposée") and _num(b) is not None:
            P["H_ambiante_pct"] = _num(b)
    return P


def lire_lignes(wb) -> list[dict]:
    """Lignes brutes de l'onglet Densification (dict par essai)."""
    lignes = list(wb["Densification"].iter_rows(values_only=True))
    i_ent = next((i for i, r in enumerate(lignes) if r and _txt(r[0]) == "N° de passage"), None)
    if i_ent is None:
        raise ErreurExcel("En-tête « N° de passage » introuvable dans l'onglet Densification")
    ent = [_txt(h) for h in lignes[i_ent]]
    idx: dict[str, int] = {}
    for lib, cle in COLONNES.items():
        for j, h in enumerate(ent):
            if h.startswith(lib) and j not in idx.values():
                idx[cle] = j
                break
    manquantes = [c for c in OBLIGATOIRES if c not in idx]
    if manquantes:
        raise ErreurExcel(f"Colonnes introuvables dans l'onglet Densification : {manquantes}")
    out = []
    for r in lignes[i_ent + 1:]:
        if not r or not isinstance(r[idx["n"]], (int, float)):
            continue
        e = {}
        for cle, j in idx.items():
            v = r[j] if j < len(r) else None
            e[cle] = _txt(v) if cle in TEXTE else (v if cle == "ordre" else _num(v))
        out.append(e)
    return out


def charger(chemin: Path) -> tuple[dict, list[dict]]:
    wb = ouvrir(chemin)
    try:
        return lire_parametres(wb), lire_lignes(wb)
    finally:
        wb.close()
