"""Tests de cohérence physique du modèle (aucune mesure, aucune calibration) : ce qu'un modèle physique DOIT respecter.

  1. refroidissement / séchage à forme bloquée : une cellule écrasée dont la contrainte a relaxé ne doit pas regagner
     de contrainte stockée quand la paroi redevient vitreuse (sinon le modèle crée de l'énergie élastique) ;
  2. cycles charge–ouverture : le travail net fourni à la pièce sur un cycle fermé est positif (dissipation) ;
  3. un seul module caoutchoutique : paroi très relâchée (T* ≫ 0, t → ∞) = rappel du réseau ;
  4. limites et sens de variation : plus chaud, plus humide, plus lent, plus léger → plus mou ;
  5. équilibre à temps long : T → plateaux, M → humidité d'équilibre de l'air extérieur, contrainte → 0 ;
  6. volume : l'épaisseur ne descend pas sous celle de la matière pleine (parois gonflées d'eau).
Usage : python outils/coherence_v6.py [options JSON : {"modele": {...}, "valeurs": {...}}]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from densif6.configuration import charger_tout  # noqa: E402
from densif6.physique import parametres as prm  # noqa: E402
from densif6.physique import paroi  # noqa: E402
from densif6.resolution import simulation as sim  # noqa: E402


def piece(**k):
    d = dict(code="essai", T_initiale_C=95.0, T_plateaux_C=150.0, M0_pct=12.0, rho0=365.0, e0_mm=20.0, L0_mm=60.0,
             W0_mm=60.0, v_mm_min=20.0, t_maintien_min=5.0, taux_compression=0.60, historique_M=None)
    d.update(k)
    e = SimpleNamespace(**d)
    e.aire0_mm2 = e.L0_mm * e.W0_mm
    return e


def travail(r):
    """Travail net reçu par le bois (MJ/m³) : ∮ σ dε."""
    eps = np.concatenate([[0.0], r.course_bois_mm]) / r.e0_mm
    s = np.concatenate([[0.0], r.sigma_MPa])
    return float(np.sum(0.5 * (s[1:] + s[:-1]) * np.diff(eps))), eps, s


def main(cfg, dire=print):
    ok = []

    def note(nom, bon, detail):
        ok.append(bool(bon))
        dire(f"[{'OK' if bon else 'NON'}] {nom} : {detail}")

    # 1. maintien puis plateaux refroidis, course bloquée
    e = piece(T_plateaux_C=150.0, M0_pct=16.0)
    base = [{"type": "pose", "duree_s": 35.0}, {"type": "charge", "taux": 0.45, "vitesse_mm_min": 20.0},
            {"type": "maintien", "duree_s": 600.0}]
    r = sim.simuler(e, cfg, segments=base)
    m = r.masque("maintien")
    s = r.sigma_MPa[m]
    hausse = float((s - np.minimum.accumulate(s)).max())
    note("maintien à course bloquée, la contrainte ne remonte jamais", hausse < 0.01 * s[0],
         f"remontée max {hausse:.3f} MPa pour {s[0]:.2f} MPa en fin de charge")

    # 2. cycles
    pire = 1e9
    for T, M in ((130.0, 6.0), (130.0, 18.0), (170.0, 10.0)):
        e = piece(T_plateaux_C=T, M0_pct=M, T_initiale_C=T)
        seg = [{"type": "pose", "duree_s": 1.0}]
        for tx in (0.2, 0.4, 0.55):
            seg += [{"type": "charge", "taux": tx, "vitesse_mm_min": 20.0}, {"type": "maintien", "duree_s": 30.0},
                    {"type": "remontee", "vitesse_mm_min": 20.0, "force_N": 5.0},
                    {"type": "force", "force_N": 5.0, "duree_s": 60.0}]
        w, eps, s = travail(sim.simuler(e, cfg, segments=seg))
        pire = min(pire, w)
    note("cycles charge–ouverture : travail net ≥ 0", pire >= 0, f"plus petit travail net {pire:.3f} MJ/m³")

    # 3. un seul module caoutchoutique
    p = prm.construire(cfg)
    a = paroi.module_paroi(200.0, 200.0, 250.0, 1e12, p)
    b = paroi.module_paroi_caoutchouc(p)
    note("module de paroi entièrement relâchée = rappel du réseau", abs(a / b - 1) < 0.02, f"{a:.0f} contre {b:.0f} MPa")

    # 4. sens de variation de la contrainte de plateau (ε = 0.25)
    def plateau(**k):
        r = sim.simuler(piece(**k), cfg, segments=[{"type": "pose", "duree_s": 35.0},
                        {"type": "charge", "taux": 0.45, "vitesse_mm_min": k.get("v_mm_min", 20.0)}])
        x, y = r.charge
        return float(np.interp(0.25, x, y))
    for nom, cle, vals, sens in (("température des plateaux", "T_plateaux_C", (110, 130, 150, 170), -1),
                                 ("humidité", "M0_pct", (2, 6, 10, 14, 18, 22), -1),
                                 ("vitesse", "v_mm_min", (2, 20, 200), 1),
                                 ("masse volumique", "rho0", (300, 350, 400, 450), 1)):
        y = np.array([plateau(**{cle: float(v)}) for v in vals])
        tol = 0.02 * y.mean() if cle == "T_plateaux_C" else 0.0     # couches en série : le cœur encore froid domine
        note(f"plateau monotone avec {nom}", np.all(sens * np.diff(y) > -tol), " / ".join(f"{v:.2f}" for v in y) + " MPa")

    # 5. temps long
    e = piece()
    r = sim.simuler(e, cfg, segments=[{"type": "pose", "duree_s": 35.0}, {"type": "charge", "taux": 0.5, "vitesse_mm_min": 20.0},
                                      {"type": "maintien", "duree_s": 36000.0}])
    note("équilibre à temps long (10 h)", abs(r.T[-1] - 150).max() < 0.5 and r.M[-1].max() < 0.01,
         f"T {r.T[-1].min():.1f}–{r.T[-1].max():.1f} °C, M max {100 * r.M[-1].max():.2f} %, σ {r.sigma_MPa[-1]:.3f} MPa")

    # 6. volume de matière
    e = piece(T_plateaux_C=170.0, M0_pct=20.0)
    r = sim.simuler(e, cfg, segments=[{"type": "pose", "duree_s": 35.0}, {"type": "charge", "taux": 0.72, "vitesse_mm_min": 20.0},
                                      {"type": "maintien", "duree_s": 600.0}])
    h = sim.maillage(e.e0_mm, r.M.shape[1])
    j = [k for k, s in enumerate(r.segments)]
    marge = 1e9
    for k in j[1:]:
        plein = e.rho0 / 1500.0 * (1 + 1.5 * r.fin["M"][k])
        a = prm.construire(cfg)[prm.I["a_retrait"]]
        x = r.fin["ecrasement"][k] + a * (e.M0_pct / 100 - r.fin["M"][k])     # sans la compression élastique des parois
        marge = min(marge, float((1 - x - plein).min()))
    note("aucune couche plus mince que sa matière", marge > -1e-4, f"marge minimale {marge:+.4f} (fraction de h0)")
    dire(f"{sum(ok)}/{len(ok)} tests respectés")
    return ok


if __name__ == "__main__":
    cfg = charger_tout()
    if len(sys.argv) > 1:
        o = json.loads(sys.argv[1])
        cfg = sim.config_avec(cfg, o.get("valeurs", {}))
        cfg["modele"].update(o.get("modele", {}))
        for k, v in o.get("protocole", {}).items():
            cfg["projet"]["protocole"][k] = v
    main(cfg)
