"""Identifiabilité : ce que les essais fixent vraiment.

Pour chaque constante calibrée θ_k (en échelle logarithmique), sensibilité de chaque bloc de données (courbes,
maintiens, épaisseurs après sortie) : S_bk = ||∂r_b/∂ln θ_k|| / ||r_b|| (variation relative du bloc quand θ_k
varie de 1 %). Puis, sur tous les blocs ensemble (chacun normalisé par son erreur), la matrice des corrélations
entre constantes et leur incertitude relative (linéarisation, J^T J). Une corrélation proche de ±1 = deux
constantes qui se compensent : les essais ne peuvent pas les séparer.
"""
from __future__ import annotations

import numpy as np

from ..analyse import evaluation as ev
from ..configuration import valeur
from ..resolution.simulation import config_avec
from .identification import residus

BLOCS = ("charge", "maintien", "ouverture")


def analyser(essais, config: dict, noms: list[str], pas: float = 0.02, journal=print) -> dict:
    base = {n: valeur(config["materiau"], n) for n in noms}

    def blocs(cfg):
        L = ev.evaluer(essais, cfg)
        return {b: residus(L, b) for b in BLOCS}

    journal(f"  identifiabilité : {len(noms) + 1} évaluations de {len(essais)} pièces")
    r0 = blocs(config)
    J = {b: [] for b in BLOCS}
    for n in noms:
        rp = blocs(config_avec(config, {n: base[n] * np.exp(pas)}))
        for b in BLOCS:
            J[b].append((rp[b] - r0[b]) / pas)
        journal(f"    {n} fait")
    S = {b: {n: float(np.linalg.norm(c) / max(np.linalg.norm(r0[b]), 1e-12) * 0.01) for n, c in zip(noms, J[b])}
         for b in BLOCS}
    Jt = np.vstack([np.array(J[b]).T / max(np.sqrt(np.mean(r0[b] ** 2)), 1e-12) / np.sqrt(len(r0[b])) for b in BLOCS])
    rt = np.concatenate([r0[b] / max(np.sqrt(np.mean(r0[b] ** 2)), 1e-12) / np.sqrt(len(r0[b])) for b in BLOCS])
    A = Jt.T @ Jt
    try:
        cov = np.linalg.inv(A) * float(rt @ rt) / max(len(rt) - len(noms), 1)
        u = np.sqrt(np.diag(cov))
        cor = cov / np.outer(u, u)
    except np.linalg.LinAlgError:
        u, cor = np.full(len(noms), np.nan), np.full((len(noms), len(noms)), np.nan)
    w = np.linalg.eigvalsh(A)
    return {"noms": noms, "sensibilite": S, "correlation": cor.tolist(), "incertitude_rel": u.tolist(),
            "conditionnement": float(w.max() / max(w.min(), 1e-300))}


def rapport(res: dict) -> str:
    noms = [n.split(".")[-1] for n in res["noms"]]
    L = ["### Sensibilité de chaque bloc de données (variation relative pour +1 % sur la constante)", "",
         "| Constante | courbes | maintiens | épaisseurs après sortie | incertitude relative |", "|---|---|---|---|---|"]
    for k, n in enumerate(res["noms"]):
        L.append(f"| {noms[k]} | " + " | ".join(f"{res['sensibilite'][b][n]:.4f}" for b in BLOCS)
                 + f" | {100 * res['incertitude_rel'][k]:.1f} % |")
    L += ["", "### Corrélations entre constantes (|r| > 0.9 : elles se compensent)", "",
          "| | " + " | ".join(noms) + " |", "|---" * (len(noms) + 1) + "|"]
    for k, n in enumerate(noms):
        L.append(f"| {n} | " + " | ".join(f"{res['correlation'][k][j]:+.2f}" for j in range(len(noms))) + " |")
    L += ["", f"Conditionnement de J^T J : {res['conditionnement']:.3g}"]
    return "\n".join(L)
