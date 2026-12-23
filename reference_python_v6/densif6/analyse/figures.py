"""Figures : mesuré, v5 et v6, pièces désignées par leurs conditions initiales (code entre parenthèses)."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from ..mesure import indicateurs as ind  # noqa: E402
from . import evaluation as ev  # noqa: E402

C_MES, C_V5, C_V6 = "#4d4d4d", "#2f6db3", "#d9731a"
GROUPES = [("H0", 130.0), ("H1", 130.0), ("H2", 130.0), ("H0", 170.0), ("H1", 170.0), ("H2", 170.0)]


def _titre_groupe(L, g):
    v = [o for o in L if o["groupe"] == g]
    if not v:
        return f"{g[0]} · {g[1]:.0f} °C"
    return f"{g[0]} · {g[1]:.0f} °C (M0 ≈ {np.mean([o['M0'] for o in v if 'M0' in o] or [0]):.1f} %)"


def courbes(L6, v5, essais, projet, dossier: Path, nom="01_courbes_validation_croisee.png", eps_max=0.6, titre=None):
    """Courbes de chargement par condition : mesuré (gris), v5 (bleu), v6 (orange), toutes pièces prévues sans leur
    planche."""
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    for ax, g in zip(axs.flat, GROUPES):
        for o in [o for o in L6 if o["groupe"] == g]:
            e = essais[o["code"]]
            em, sm = ind.courbe_charge(e, projet["mesure"])
            ax.plot(em, sm, color=C_MES, lw=1.0, alpha=0.7)
            if o["code"] in v5:
                ax.plot(v5[o["code"]]["eps"], v5[o["code"]]["sigma"], color=C_V5, lw=0.9, ls="--", alpha=0.8)
            ax.plot(o["eps"], o["sigma"], color=C_V6, lw=1.1, alpha=0.9)
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C")
        ax.set_xlim(0, eps_max)
        ax.grid(alpha=0.3)
    for ax in axs[-1]:
        ax.set_xlabel("déformation du bois ε")
    for ax in axs[:, 0]:
        ax.set_ylabel("contrainte nominale σ (MPa)")
    h = [plt.Line2D([], [], color=C_MES, label="mesuré"), plt.Line2D([], [], color=C_V5, ls="--", label="v5 (E14)"),
         plt.Line2D([], [], color=C_V6, label="v6")]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle(titre or "Chargement : chaque pièce prévue par un modèle calibré SANS sa planche", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def maintiens(L6, v5, dossier: Path, nom="02_maintiens_validation_croisee.png", titre=None):
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True, sharey=True)
    for ax, g in zip(axs.flat, GROUPES):
        for o in [o for o in L6 if o["groupe"] == g and "r_prevu" in o]:
            ax.plot(o["t_maintien"], o["r_mesure"], color=C_MES, lw=1.0)
            if o["code"] in v5 and "r_prevu" in v5[o["code"]]:
                ax.plot(v5[o["code"]]["t_maintien"], v5[o["code"]]["r_prevu"], color=C_V5, ls="--", lw=0.9)
            ax.plot(o["t_maintien"], o["r_prevu"], color=C_V6, lw=1.1)
        ax.set_xscale("log")
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C")
        ax.grid(alpha=0.3, which="both")
    for ax in axs[-1]:
        ax.set_xlabel("temps depuis la fin de la charge (s)")
    for ax in axs[:, 0]:
        ax.set_ylabel("r(t) = F(t) / F(fin de charge)")
    h = [plt.Line2D([], [], color=C_MES, label="mesuré"), plt.Line2D([], [], color=C_V5, ls="--", label="v5 (E14)"),
         plt.Line2D([], [], color=C_V6, label="v6")]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle(titre or "Maintiens (5 et 10 min) : relaxation prévue sans voir la planche", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def epaisseurs(L6, v5, dossier: Path, nom="03_epaisseur_apres_sortie.png", titre=None):
    fig, ax = plt.subplots(figsize=(7, 6.5))
    mk = {0.0: "o", 5.0: "s", 10.0: "^"}
    for o in L6:
        if o.get("ecart_mm") is None:
            continue
        m = o["e_apres_mesure_mm"]
        if o["code"] in v5 and "e_apres_prevu_mm" in v5[o["code"]]:
            ax.scatter(m, v5[o["code"]]["e_apres_prevu_mm"], marker=mk.get(o["t_maintien_min"], "o"),
                       facecolors="none", edgecolors=C_V5, s=36)
        ax.scatter(m, o["e_apres_prevu_mm"], marker=mk.get(o["t_maintien_min"], "o"), color=C_V6, s=30)
    lim = ax.get_xlim()
    ax.plot([5, 17], [5, 17], color="k", lw=0.8)
    ax.set_xlabel("épaisseur après sortie mesurée (mm)")
    ax.set_ylabel("épaisseur après sortie prévue (mm)")
    h = [plt.Line2D([], [], color=C_V6, marker="o", ls="", label="v6"),
         plt.Line2D([], [], color=C_V5, marker="o", mfc="none", ls="", label="v5 (E14)"),
         plt.Line2D([], [], color="k", marker="o", ls="", label="maintien 0 min"),
         plt.Line2D([], [], color="k", marker="s", ls="", label="5 min"),
         plt.Line2D([], [], color="k", marker="^", ls="", label="10 min")]
    ax.legend(handles=h, frameon=False)
    ax.grid(alpha=0.3)
    ax.set_title(titre or "Épaisseur 10 s après la sortie de presse\n(pièces prévues sans leur planche)")
    fig.tight_layout()
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def ouverture(L6, essais, dossier: Path, nom="04_ouverture_suivi.png"):
    """Remontée et suivi des pièces sans maintien : déplacement recouvré mesuré / prévu."""
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharey=True)
    for ax, g in zip(axs.flat, GROUPES):
        for o in [o for o in L6 if o["groupe"] == g and o["t_maintien_min"] == 0 and "suivi_t" in o]:
            m = ev.mesures_ouverture(essais[o["code"]])
            if m:
                ax.plot(m["t"], m["instantane_mm"] + m["delta"], color=C_MES, lw=1.0)
            ax.plot(o["suivi_t"], o["instantane_prevu_mm"] + o["suivi_delta"], color=C_V6, lw=1.1)
        ax.set_title(f"{g[0]} · plateaux {g[1]:.0f} °C, sans maintien")
        ax.grid(alpha=0.3)
        ax.set_xlabel("temps de suivi à 200 N (s)")
    for ax in axs[:, 0]:
        ax.set_ylabel("épaisseur reprise depuis l'ouverture (mm)")
    h = [plt.Line2D([], [], color=C_MES, label="mesuré"), plt.Line2D([], [], color=C_V6, label="v6")]
    fig.legend(handles=h, loc="upper center", ncol=2, frameon=False)
    fig.suptitle("Ouverture : épaisseur reprise pendant la remontée (à t = 0) puis le suivi", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def profils(resultats: list, dossier: Path, nom="05_profils_fin_de_charge.png"):
    """Profils dans l'épaisseur en fin de charge : température, humidité, densité (une pièce par condition)."""
    fig, axs = plt.subplots(1, 3, figsize=(15, 5))
    for e, r in resultats:
        jc = [j for j, s in enumerate(r.segments) if s["type"] == "charge"][-1]
        z = r.z0_mm / r.e0_mm
        lab = e.etiquette(courte=True)
        axs[0].plot(z, r.fin["T"][jc], label=lab)
        axs[1].plot(z, 100 * r.fin["M"][jc])
        axs[2].plot(z, e.rho0 / np.maximum(1 - r.fin["eps"][jc], 0.05))
    axs[0].set_ylabel("température (°C)")
    axs[1].set_ylabel("humidité (%)")
    axs[2].set_ylabel("masse volumique anhydre locale (kg/m³)")
    for ax in axs:
        ax.set_xlabel("position dans l'épaisseur initiale (0 = plateau inférieur)")
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=7, frameon=False)
    fig.suptitle("v6 : état des couches en fin de charge")
    fig.tight_layout()
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def barres(s6, s5, pl, dossier: Path, nom="00_synthese_erreurs.png"):
    cles = [("courbe_rms_log", "courbe\n(log10 σ)"), ("maintien_rms", "maintiens\n(r)"),
            ("e_apres_rms_mm", "e après sortie\n(mm / 10)")]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(cles))
    for k, (d, lab, c) in enumerate([(s6, "v6", C_V6), (s5, "v5 (E14)", C_V5), (pl, "plancher", "#9a9a9a")]):
        v = [(d.get(c_) if d else np.nan) / (10 if c_ == "e_apres_rms_mm" else 1) for c_, _ in cles]
        ax.bar(x + (k - 1) * 0.27, v, 0.27, label=lab, color=c)
    ax.set_xticks(x, [l for _, l in cles])
    ax.set_ylabel("erreur de prédiction (pièces jamais vues)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def epaisseur_intervalles(lots, I, essais, dossier: Path, nom="07_epaisseur_intervalles.png", titre=None):
    """Épaisseur après sortie : plage prévue ± 0.25 mm (barre) contre mesure ; vert = dans la plage."""
    from . import intervalles as iv
    fig, ax = plt.subplots(figsize=(7.5, 7))
    marq = {"phase A": "o", "autres planches": "s", "autres vitesses": "^"}
    marq = {k: v for k, v in marq.items() if k in dict(lots)}
    tout = []
    for nom_lot, L in lots:
        for o in L:
            if o.get("ecart_mm") is None or o["code"] not in essais:
                continue
            p, m = o["e_apres_prevu_mm"], o["e_apres_mesure_mm"]
            lo, hi = iv.plage_epaisseur(I, p, float(essais[o['code']].M0_pct))
            ok = lo <= m <= hi
            c = "#3a9a4a" if ok else "#c0392b"
            ax.errorbar(m, (lo + hi) / 2, yerr=(hi - lo) / 2, fmt=marq[nom_lot], color=c, ms=4, lw=0.8, alpha=0.8,
                        capsize=2)
            tout += [lo, hi, m]
    a, b = min(tout) - 0.3, max(tout) + 0.3
    ax.plot([a, b], [a, b], color="0.5", lw=0.8)
    ax.set_xlim(a, b)
    ax.set_ylim(a, b)
    ax.set_xlabel("épaisseur mesurée 10 s après la sortie (mm)")
    ax.set_ylabel("plage prévue : épaisseur prévue ± 0.25 mm")
    h = [plt.Line2D([], [], marker=v, ls="", color="0.3", label=k) for k, v in marq.items()]
    h += [plt.Line2D([], [], color="#3a9a4a", label="mesure dans la plage"),
          plt.Line2D([], [], color="#c0392b", label="mesure hors plage")]
    ax.legend(handles=h, loc="upper left", frameon=False, fontsize=8)
    ax.grid(alpha=0.3)
    ax.set_title(titre or "Épaisseur après sortie : plage prévue ± 0.25 mm (pièces jamais vues)")
    fig.tight_layout()
    p = dossier / nom
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def externe(o, dossier: Path, nom="validation_externe.png"):
    """Seuils publiés sur d'autres peupliers contre prédictions du modèle, sans aucun ajustement (analyse/externe.py)."""
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.3), sharey=True)
    M = sorted(o["huang_M"])
    axs[0].plot(M, [o["huang_M"][m][0] for m in M], "o", color=C_MES, ms=8, label="mesuré (autre laboratoire)")
    axs[0].plot(M, [o["huang_M"][m][1] for m in M], "-", color=C_V6, lw=2, label="modèle")
    axs[0].set_xlabel("humidité du bois (%)")
    axs[0].set_title("Peuplier baumier à 20 °C\n(Huang et al. 2020)", fontsize=11)
    T = sorted(o["huang_T"])
    axs[1].plot(T, [o["huang_T"][t][0] for t in T], "o", color=C_MES, ms=8)
    axs[1].fill_between(T, [min(o["huang_T"][t][1:3]) for t in T], [max(o["huang_T"][t][1:3]) for t in T], color=C_V6, alpha=0.18)
    axs[1].plot(T, [o["huang_T"][t][2] for t in T], "-", color=C_V6, lw=2)
    axs[1].plot(T, [o["huang_T"][t][1] for t in T], "--", color=C_V6, lw=1.6)
    axs[1].text(82, o["huang_T"][90][2] + 0.25, "séché à l'air chaud", color=C_V6, fontsize=9)
    axs[1].text(58, o["huang_T"][90][1] - 0.75, "eau conservée", color=C_V6, fontsize=9)
    axs[1].set_xlabel("température (°C)")
    axs[1].set_title("Peuplier baumier à 12 % d'eau\n(Huang et al. 2020)", fontsize=11)
    K = sorted(o["kamke"])
    axs[2].plot(K, [o["kamke"][t][0] for t in K], "o", color=C_MES, ms=8)
    axs[2].plot(K, [o["kamke"][t][1] for t in K], "-", color=C_V6, lw=2)
    axs[2].plot(K, [o["kamke"][t][2] for t in K], "s", color=C_MES, ms=7, mfc="white")
    axs[2].plot(K, [o["kamke"][t][3] for t in K], ":", color=C_V6, lw=2)
    axs[2].text(150.5, o["kamke"][150][3] + 0.3, "début de densification (carrés, pointillé)", fontsize=9)
    axs[2].text(150.5, 0.22, "seuil (ronds, trait plein)", fontsize=9)
    axs[2].set_xticks(K)
    axs[2].set_xlabel("température (°C)")
    axs[2].set_title("Peuplier hybride sous vapeur\n(Kamke & Kutnar 2010)", fontsize=11)
    axs[0].set_ylabel("contrainte (MPa)")
    axs[0].set_ylim(0, 7)
    axs[0].legend(frameon=False, loc="lower left", fontsize=9)
    for ax in axs:
        ax.grid(alpha=0.3)
        for b in ("top", "right"):
            ax.spines[b].set_visible(False)
    fig.tight_layout()
    p = dossier / nom
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
