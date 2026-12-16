"""Commande « tout » : toutes les figures du modèle dans un seul dossier, comme le v5 les rendait.

Chaque pièce est simulée avec les constantes actuelles (config/materiau_v6.json) ; aucune calibration :
  pieces/              une figure par pièce (courbe, maintien, épaisseur en plage ; mesuré, v5, v6)
  06_debut_de_courbe   partie élastique et coude (ε ≤ 0.12), mesuré / v5 / v6
  07_epaisseur_plage   épaisseur après sortie : plage prévue ± 0.25 mm contre mesure
  08_courbes_par_planche  une couleur par planche : moyenne mesurée (tirets) et moyenne prévue (trait plein)
  09_v6_v5_mesures     moyenne de chaque condition : mesure, v5, v6, avec l'écart de chaque modèle
  10_essais_entiers    une pièce par condition : force et épaisseur sur tout l'essai (pose → suivi)
  11_autres_vitesses   pièces à 2 et 200 mm/min, jamais vues en calibration
  resultats_par_piece.csv   une ligne par pièce : conditions, erreurs v6 et v5, épaisseur prévue (plage) et mesurée
  RAPPORT.md           écarts par lot et par condition, critères de forme, constantes utilisées, index des figures
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from ..mesure import indicateurs as ind  # noqa: E402
from . import evaluation as ev  # noqa: E402
from . import intervalles as iv  # noqa: E402
from .figures import C_MES, C_V5, C_V6, GROUPES  # noqa: E402

DPI = 130
# ce que sont les prévisions (changé par la commande) : constantes actuelles de config/materiau_v6.json
PREVUES = "prévue avec les constantes actuelles"


def _nom_fichier(txt: str) -> str:
    """Nom de fichier sûr (lettres, chiffres, espaces, . _ -)."""
    t = txt.replace("·", "-").replace("%", "pc").replace("°C", "C").replace("/", "-")
    t = re.sub(r"[^\w .\-]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _grille_commune(courbes, n=120):
    """Grille de ε commune à toutes les courbes (jusqu'à la fin de la plus courte)."""
    hi = min(c[0][-1] for c in courbes)
    return np.linspace(0.005, hi, n)


def _moyenne(courbes, g):
    return np.mean([np.interp(g, e, s) for e, s in courbes], axis=0)


def _rms_log(a, b):
    return float(np.sqrt(np.mean(np.log10(np.maximum(a, 1e-6) / np.maximum(b, 1e-6)) ** 2)))


# --------------------------------------------------------------------------------------------- une figure par pièce
def figure_piece(o, e, v5, I, projet, dossier: Path) -> Path:
    em, sm = ind.courbe_charge(e, projet["mesure"])
    a_mt = "r_prevu" in o
    fig, axs = plt.subplots(1, 3 if a_mt else 2, figsize=(14 if a_mt else 10, 4.3),
                            gridspec_kw={"width_ratios": [2.2, 1.6, 1.0] if a_mt else [2.2, 1.0]})
    ax = axs[0]
    ax.plot(em, sm, color=C_MES, lw=1.6, label="mesuré")
    p5 = v5.get(o["code"])
    if p5 and "eps" in p5:
        ax.plot(p5["eps"], p5["sigma"], color=C_V5, ls="--", lw=1.2, label=f"v5 (écart {p5['rms_log']:.3f})")
    ax.plot(o["eps"], o["sigma"], color=C_V6, lw=1.5, label=f"v6 (écart {o['rms_log']:.3f})")
    ax.set_xlabel("déformation du bois ε")
    ax.set_ylabel("contrainte nominale σ (MPa)")
    ax.set_title("Charge")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.grid(alpha=0.3)
    if a_mt:
        ax = axs[1]
        ax.plot(o["t_maintien"], o["r_mesure"], color=C_MES, lw=1.6, label="mesuré")
        if p5 and "r_prevu" in p5:
            ax.plot(p5["t_maintien"], p5["r_prevu"], color=C_V5, ls="--", lw=1.2, label="v5")
        ax.plot(o["t_maintien"], o["r_prevu"], color=C_V6, lw=1.5, label=f"v6 (écart {o['maintien_rms']:.3f})")
        ax.set_xscale("log")
        ax.set_xlabel("temps depuis la fin de la charge (s)")
        ax.set_ylabel("r(t) = F(t) / F(fin de charge)")
        ax.set_title(f"Maintien {o['t_maintien_min']:g} min")
        ax.legend(frameon=False, fontsize=8)
        ax.grid(alpha=0.3, which="both")
    ax = axs[-1]
    p, m = o.get("e_apres_prevu_mm"), o.get("e_apres_mesure_mm")
    if p is not None:
        lo, hi = iv.plage_epaisseur(I, p, float(e.M0_pct))
        ax.fill_between([0.6, 1.4], lo, hi, color=C_V6, alpha=0.25, lw=0)
        ax.plot([0.6, 1.4], [p, p], color=C_V6, lw=1.5)
        ax.text(1.45, p, f"v6 : {lo:.2f} – {hi:.2f} mm", va="center", fontsize=8, color=C_V6)
        if p5 and "e_apres_prevu_mm" in p5:
            ax.plot([0.6, 1.4], [p5["e_apres_prevu_mm"]] * 2, color=C_V5, ls="--", lw=1.2)
            ax.text(1.45, p5["e_apres_prevu_mm"], f"v5 : {p5['e_apres_prevu_mm']:.2f}", va="center", fontsize=8,
                    color=C_V5)
        if m:
            ax.plot([1.0], [m], "o", color=C_MES, ms=7)
            ax.text(1.45, m, f"mesuré : {m:.2f}", va="center", fontsize=8, color=C_MES)
        vals = [v for v in (lo, hi, m, (p5 or {}).get("e_apres_prevu_mm")) if v]
        ax.set_ylim(min(vals) - 0.6, max(vals) + 0.6)
    ax.set_xlim(0.4, 2.6)
    ax.set_xticks([])
    ax.set_ylabel("épaisseur 10 s après la sortie (mm)")
    ax.set_title("Épaisseur après sortie")
    ax.grid(alpha=0.3, axis="y")
    fig.suptitle(f"{e.etiquette()} — {PREVUES}", fontsize=11)
    fig.tight_layout()
    d = dossier / "pieces"
    d.mkdir(exist_ok=True)
    chemin = d / f"{_nom_fichier(e.etiquette())}.png"
    fig.savefig(chemin, dpi=DPI)
    plt.close(fig)
    return chemin


# ----------------------------------------------------------------------------------------------- figures d'ensemble
def courbes_debut(LA, v5, par, projet, dossier: Path, nom="06_debut_de_courbe.png", eps_max=0.12) -> Path:
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    for ax, g in zip(axs.flat, GROUPES):
        ymax = 0.0
        for o in [o for o in LA if tuple(o["groupe"]) == g]:
            em, sm = ind.courbe_charge(par[o["code"]], projet["mesure"])
            k = em <= eps_max
            ax.plot(em[k], sm[k], color=C_MES, lw=1.0, alpha=0.7)
            ymax = max(ymax, sm[k].max() if k.any() else 0)
            if o["code"] in v5 and "eps" in v5[o["code"]]:
                e5, s5 = np.asarray(v5[o["code"]]["eps"]), np.asarray(v5[o["code"]]["sigma"])
                ax.plot(e5[e5 <= eps_max], s5[e5 <= eps_max], color=C_V5, ls="--", lw=0.9, alpha=0.8)
            e6, s6 = np.asarray(o["eps"]), np.asarray(o["sigma"])
            ax.plot(e6[e6 <= eps_max], s6[e6 <= eps_max], color=C_V6, lw=1.1, alpha=0.9)
        ax.set_ylim(0, 1.4 * ymax if ymax else None)
        ax.set_xlim(0, eps_max)
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C")
        ax.grid(alpha=0.3)
    for ax in axs[-1]:
        ax.set_xlabel("déformation du bois ε")
    for ax in axs[:, 0]:
        ax.set_ylabel("contrainte nominale σ (MPa)")
    h = [plt.Line2D([], [], color=C_MES, label="mesuré"), plt.Line2D([], [], color=C_V5, ls="--", label="v5 (E14)"),
         plt.Line2D([], [], color=C_V6, label="v6")]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle(f"Début de courbe (partie élastique et coude) : chaque pièce {PREVUES}", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = dossier / nom
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


def courbes_par_planche(LA, par, projet, dossier: Path, nom="08_courbes_par_planche.png") -> Path:
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    cmap = plt.get_cmap("tab10")
    for ax, g in zip(axs.flat, GROUPES):
        P = defaultdict(list)
        for o in [o for o in LA if tuple(o["groupe"]) == g]:
            P[par[o["code"]].echantillon].append(o)
        for k, (pl, v) in enumerate(sorted(P.items())):
            mes = [ind.courbe_charge(par[o["code"]], projet["mesure"]) for o in v]
            pre = [(np.asarray(o["eps"]), np.asarray(o["sigma"])) for o in v]
            gm, gp = _grille_commune(mes), _grille_commune(pre)
            c = cmap(k % 10)
            ax.plot(gm, _moyenne(mes, gm), color=c, ls="--", lw=1.3)
            ax.plot(gp, _moyenne(pre, gp), color=c, lw=1.6, label=f"{pl} (n = {len(v)})")
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C")
        ax.legend(frameon=False, fontsize=7, loc="upper left")
        ax.grid(alpha=0.3)
    for ax in axs[-1]:
        ax.set_xlabel("déformation du bois ε")
    for ax in axs[:, 0]:
        ax.set_ylabel("contrainte nominale σ (MPa)")
    h = [plt.Line2D([], [], color="0.3", ls="--", label="mesure (moyenne des répétitions)"),
         plt.Line2D([], [], color="0.3", label="v6 (moyenne des prévisions)")]
    fig.legend(handles=h, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle("v6 contre mesures : une couleur par planche", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = dossier / nom
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


def courbes_moyennes_v5_v6(LA, v5, par, projet, dossier: Path, nom="09_v6_v5_mesures.png") -> Path:
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    for ax, g in zip(axs.flat, GROUPES):
        v = [o for o in LA if tuple(o["groupe"]) == g]
        if not v:
            continue
        mes = [ind.courbe_charge(par[o["code"]], projet["mesure"]) for o in v]
        p6 = [(np.asarray(o["eps"]), np.asarray(o["sigma"])) for o in v]
        p5 = [(np.asarray(v5[o["code"]]["eps"]), np.asarray(v5[o["code"]]["sigma"])) for o in v
              if o["code"] in v5 and "eps" in v5[o["code"]]]
        gg = _grille_commune(mes + p6 + p5)
        m = _moyenne(mes, gg)
        ax.plot(gg, m, color="k", lw=2.0, label="mesure")
        if len(p5) == len(v):
            m5 = _moyenne(p5, gg)
            ax.plot(gg, m5, color=C_V5, ls="--", lw=1.6, label=f"v5 (écart {_rms_log(m5, m):.3f})")
        m6 = _moyenne(p6, gg)
        ax.plot(gg, m6, color=C_V6, lw=1.8, label=f"v6 (écart {_rms_log(m6, m):.3f})")
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C (n = {len(v)})")
        ax.legend(frameon=False, fontsize=8, loc="upper left")
        ax.grid(alpha=0.3)
    for ax in axs[-1]:
        ax.set_xlabel("déformation du bois ε")
    for ax in axs[:, 0]:
        ax.set_ylabel("contrainte nominale σ (MPa)")
    fig.suptitle("Moyenne de chaque condition : mesure, v5 et v6 (écart en RMS log10 σ des moyennes)", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    p = dossier / nom
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


def essais_entiers(choix, dossier: Path, nom="10_essais_entiers.png") -> Path:
    """choix : [(essai, Resultat)] ; temps compté depuis le contact (début de la charge)."""
    n = len(choix)
    fig, axs = plt.subplots(2, n, figsize=(3.3 * n, 7), squeeze=False)
    for k, (e, r) in enumerate(choix):
        c = e.courbe
        mc = r.masque("charge")
        t0 = r.t[mc][0] if mc.any() else 0.0
        m_ap = r.t >= t0
        tp = r.t[m_ap] - t0
        db = c.d_bois if c.d_bois is not None else c.d
        ax = axs[0, k]
        ax.plot(c.t - c.t[0], c.F / 1000, color=C_MES, lw=1.2, label="mesuré")
        ax.plot(tp, r.sigma_MPa[m_ap] * e.aire0_mm2 / 1000, color=C_V6, lw=1.2, label="v6")
        ax.set_title(e.etiquette(courte=True).replace(" · 20 mm/min", ""), fontsize=8.5)
        ax.grid(alpha=0.3)
        ax = axs[1, k]
        ax.plot(c.t - c.t[0], e.e0_mm - db, color=C_MES, lw=1.2)
        ax.plot(tp, e.e0_mm - r.course_bois_mm[m_ap], color=C_V6, lw=1.2)
        if e.e_apres_mm:
            ax.axhline(e.e_apres_mm, color=C_MES, ls=":", lw=1)
        ax.axhline(r.epaisseur_apres_mm, color=C_V6, ls=":", lw=1)
        ax.set_xlabel("temps depuis le contact (s)")
        ax.grid(alpha=0.3)
    axs[0, 0].set_ylabel("force (kN)")
    axs[1, 0].set_ylabel("épaisseur du bois (mm)")
    axs[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle("Essais entiers (charge, maintien, remontée, suivi) ; "
                 "pointillés : épaisseur 10 s après la sortie", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    p = dossier / nom
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


def autres_vitesses(LV, par, projet, dossier: Path, nom="11_autres_vitesses.png") -> Path | None:
    if not LV:
        return None
    n = len(LV)
    nc = min(4, n)
    nl = (n + nc - 1) // nc
    fig, axs = plt.subplots(nl, nc, figsize=(3.8 * nc, 3.4 * nl), squeeze=False)
    for ax, o in zip(axs.flat, LV):
        e = par[o["code"]]
        em, sm = ind.courbe_charge(e, projet["mesure"])
        ax.plot(em, sm, color=C_MES, lw=1.4)
        ax.plot(o["eps"], o["sigma"], color=C_V6, lw=1.4)
        ax.set_title(f"{e.etiquette(courte=True)}\nécart {o['rms_log']:.3f}", fontsize=8)
        ax.grid(alpha=0.3)
        ax.set_xlabel("ε")
    for ax in list(axs.flat)[n:]:
        ax.axis("off")
    axs[0, 0].set_ylabel("σ (MPa)")
    h = [plt.Line2D([], [], color=C_MES, label="mesuré"), plt.Line2D([], [], color=C_V6, label="v6")]
    fig.legend(handles=h, loc="upper center", ncol=2, frameon=False)
    fig.suptitle("Autres vitesses (2 et 200 mm/min), jamais vues en calibration", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    p = dossier / nom
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


# ------------------------------------------------------------------------------------------------- tableau par pièce
def tableau_pieces(lots, par, v5, I, chemin: Path) -> int:
    col = ["lot", "pli", "code", "conditions", "H", "T_plateaux_C", "vitesse_mm_min", "maintien_min", "M0_pct",
           "rho0_kg_m3", "courbe_rms_log_v6", "courbe_biais_log_v6", "courbe_rms_log_v5", "maintien_rms_v6",
           "e_apres_prevu_mm", "plage_min_mm", "plage_max_mm", "e_apres_mesure_mm", "dans_la_plage",
           "e_apres_prevu_v5_mm", "recouvrance_remontee_prevue_mm", "recouvrance_remontee_mesuree_mm"]
    n = 0
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(col)
        for lot, L in lots:
            for o in L:
                e = par.get(o["code"])
                if e is None:
                    continue
                p, m = o.get("e_apres_prevu_mm"), o.get("e_apres_mesure_mm")
                lo, hi = iv.plage_epaisseur(I, p, float(e.M0_pct)) if p is not None else (None, None)
                p5 = v5.get(o["code"], {})
                f_ = lambda x, d=3: "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"
                w.writerow([lot, o.get("pli", ""), o["code"], e.etiquette(avec_code=False), e.H, f_(e.T_plateaux_C, 0),
                            f_(e.v_mm_min, 0), f_(e.t_maintien_min, 0), f_(e.M0_pct, 2), f_(e.rho0, 1),
                            f_(o.get("rms_log")), f_(o.get("biais_log")), f_(p5.get("rms_log")),
                            f_(o.get("maintien_rms")), f_(p, 2), f_(lo, 2), f_(hi, 2), f_(m, 2),
                            "" if m is None or lo is None else ("oui" if lo <= m <= hi else "non"),
                            f_(p5.get("e_apres_prevu_mm"), 2), f_(o.get("instantane_prevu_mm"), 2),
                            f_(o.get("instantane_mesure_mm"), 2)])
                n += 1
    return n
