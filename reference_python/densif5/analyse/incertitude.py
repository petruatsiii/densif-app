"""E10 : intervalles de prédiction et calibration de référence.

Intervalle de prédiction (95 %) d'une grandeur prévue = ± 1.96 × u, avec
    u² = u_VC² + u_param²
- u_VC : erreur de prédiction MESURÉE en validation croisée par réplicat (pièces de planches jamais vues). Elle
  contient d'un coup la dispersion entre planches, l'erreur du modèle et l'incertitude des paramètres dans le
  domaine des essais. C'est l'incertitude la plus honnête : mesurée, pas supposée.
- u_param : écart-type des prédictions obtenues avec les paramètres des différents plis de la validation croisée
  (calibrés sans une partie des planches). Dans le domaine des essais il est petit (déjà dans u_VC) ; hors domaine
  (extrapolation), il grandit et élargit l'intervalle : c'est le signal que la prédiction dépend de la calibration.
Les deux viennent de `config/incertitudes.json`, écrit par « python main.py valider ».
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import numpy as np

from ..configuration import RACINE

FICHIER = RACINE / "config" / "incertitudes.json"
REFERENCE = RACINE / "config" / "calibration_reference.json"
K95 = 1.96
# valeurs livrées (validation croisée E6/E9, 3 plis, 54 pièces) si « valider » n'a pas encore été relancé
DEFAUT = {"source": "validation croisée E14 livrée", "courbe_log10": 0.058, "maintien_r": 0.024,
          "e_apres_mm": 0.40, "instantane_mm": 0.27, "differe_mm": 0.36, "parametres_plis": []}


def charger() -> dict:
    if FICHIER.exists():
        try:
            return dict(DEFAUT, **json.loads(FICHIER.read_text(encoding="utf-8")))
        except Exception:
            pass
    return dict(DEFAUT)


def ecrire(d: dict) -> Path:
    FICHIER.write_text(json.dumps(d, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    return FICHIER


def bande_courbe(e, config: dict, eps: np.ndarray, sigma_central: np.ndarray, inc: dict | None = None,
                 simuler=None) -> dict:
    """Bande à 95 % sur log10 σ(ε). simuler(cfg) -> (eps, sigma) pour chaque jeu de paramètres des plis."""
    from ..calibration import courbes
    inc = inc or charger()
    u_par = np.zeros_like(eps)
    jeux = inc.get("parametres_plis") or []
    if jeux and simuler is not None:
        L = []
        for p in jeux:
            ee, ss = simuler(courbes._cfg_params(config, p))
            L.append(np.log10(np.maximum(np.interp(eps, ee, ss), 1e-9)))
        L = np.array(L)
        u_par = L.std(axis=0, ddof=1) if len(L) > 1 else np.zeros_like(eps)
    u = np.sqrt(inc["courbe_log10"] ** 2 + u_par ** 2)
    return {"bas": sigma_central / 10 ** (K95 * u), "haut": sigma_central * 10 ** (K95 * u), "u_log10": u,
            "u_param_log10": u_par}


# ------------------------------------------------------------------ calibration de référence (gelée, versionnée)

def _empreinte(chemins) -> str:
    h = hashlib.sha256()
    for c in chemins:
        c = Path(c)
        if c.exists():
            h.update(c.name.encode()); h.update(c.read_bytes())
    return h.hexdigest()[:16]


def valeurs_calibrees(mat: dict, prefixe="") -> dict:
    out = {}
    for k, v in mat.items():
        if isinstance(v, dict):
            if v.get("etiquette") == "CAL" and "valeur" in v:
                out[prefixe + k] = v["valeur"]
            else:
                out.update(valeurs_calibrees(v, prefixe + k + "."))
    return out


def ecrire_reference(config: dict, version: str, dossier: str, n_pieces: int, excel: Path) -> Path:
    d = {"version_modele": version, "date": dt.datetime.now().isoformat(timespec="seconds"), "calibration": dossier,
         "n_pieces": n_pieces, "empreinte_donnees": _empreinte([excel]),
         "parametres": valeurs_calibrees(config["materiau"]),
         "_aide": "Calibration de référence GELÉE : les prédictions (predire, simuler, aveugle) l'utilisent. Ne la "
                  "refaire que si le MODÈLE change (nouvelle version) ; de nouveaux essais servent à VALIDER "
                  "(comparer), pas à recalibrer."}
    REFERENCE.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return REFERENCE


def verifier_reference(config: dict, version: str, journal=print) -> dict | None:
    if not REFERENCE.exists():
        journal("  ⚠ pas de calibration de référence (config/calibration_reference.json) : lancer « calibrer --ecrire »")
        return None
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    cur = valeurs_calibrees(config["materiau"])
    diff = [k for k, v in ref["parametres"].items() if k in cur and abs(cur[k] - v) > 1e-9 * max(1.0, abs(v))]
    journal(f"  calibration de référence : {ref['calibration']} ({ref['date'][:10]}, modèle {ref['version_modele']})")
    if ref["version_modele"] != version:
        journal(f"  ⚠ la référence a été calibrée avec le modèle {ref['version_modele']}, le modèle est {version}")
    if diff:
        journal(f"  ⚠ {len(diff)} paramètre(s) calibré(s) différent(s) de la référence : {', '.join(diff[:6])}"
                f"{' …' if len(diff) > 6 else ''} — les prédictions ne sont pas celles de la référence")
    return ref
