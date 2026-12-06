"""Figures de l'exploration E0 (PNG, matplotlib).

Codage constant dans toutes les figures :
  couleur = niveau d'humidité (H0 bleu, H1 orange, H2 vert d'eau ; ordre fixe) ;
  trait   = température des plateaux (130 °C tirets, 170 °C plein) ;
  les pièces sont désignées par leurs conditions, le code entre parenthèses.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import indicateurs as ind  # noqa: E402
from ..configuration import valeur  # noqa: E402
from ..materiau import tg  # noqa: E402
from ..thermique import estimation_analytique as th  # noqa: E402

COUL_H = {"H0": "#2a78d6", "H1": "#eb6834", "H2": "#1baf7a"}
NOM_H = {"H0": "H0 ≈ 9 %, pièce à 20 °C", "H1": "H1 ≈ 10 %, pièce à 95 °C", "H2": "H2 ≈ 17 %, pièce à 95 °C"}
TRAIT_T = {130.0: "--", 170.0: "-"}
ENCRE, ENCRE2, GRILLE, FOND = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": FOND, "axes.facecolor": FOND, "savefig.facecolor": FOND,
    "axes.edgecolor": ENCRE2, "axes.labelcolor": ENCRE, "xtick.color": ENCRE2, "ytick.color": ENCRE2,
    "axes.grid": True, "grid.color": GRILLE, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10, "legend.frameon": False,
    "lines.linewidth": 1.2,
})


def _legende_groupes(ax, T_presents=(130.0, 170.0), loc="best"):
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=c, lw=2, label=NOM_H[k]) for k, c in COUL_H.items()]
    h += [Line2D([], [], color=ENCRE2, ls=TRAIT_T[T], label=f"plateaux {T:.0f} °C") for T in T_presents]
    ax.legend(handles=h, loc=loc, fontsize=8)


def _sauver(fig, dossier: Path, nom: str) -> Path:
    from matplotlib.ticker import FuncFormatter, NullFormatter
    for ax in fig.axes:   # axes logarithmiques : 1, 2, 5 au lieu de 10^0, 2x10^0
        for axe, echelle, lim in ((ax.yaxis, ax.get_yscale(), ax.get_ylim()),
                                  (ax.xaxis, ax.get_xscale(), ax.get_xlim())):
            if echelle == "log":
                f = FuncFormatter(lambda v, _: f"{v:g}")
                axe.set_major_formatter(f)
                # graduations secondaires étiquetées seulement si l'axe couvre moins d'une décade et demie
                axe.set_minor_formatter(f if lim[1] / lim[0] < 30 else NullFormatter())
    p = dossier / nom
    fig.tight_layout()
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def courbes_charge(R, config, dossier):
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
    for l in R["lignes_v20"]:
        eps, sig = ind.courbe_charge(l["essai"], config["projet"]["mesure"])
        kw = dict(color=COUL_H[l["H"]], ls=TRAIT_T[l["T_plateaux_C"]], lw=0.8, alpha=0.85)
        axs[0].plot(eps, sig, **kw)
        axs[1].plot(eps, sig / l["sigma_pl_MPa"], **kw)
    axs[0].set(xlabel="déformation nominale ε (-)", ylabel="contrainte nominale σ (MPa)",
               title="Chargement à 20 mm/min (63 pièces)")
    axs[1].set(xlabel="déformation nominale ε (-)", ylabel="σ / σ_plateau (-)",
               title="Même courbes divisées par leur contrainte de plateau")
    axs[1].axvspan(*config["projet"]["indicateurs"]["plateau_eps"], color=GRILLE, alpha=0.5, lw=0)
    _legende_groupes(axs[0], loc="upper left")
    return _sauver(fig, dossier, "1_courbes_charge.png")


def formes(R, dossier):
    f = R["formes"]
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(f["eps"], 100 * f["cv_brut"], color=ENCRE2, marker="o", ms=4, label="σ(ε) brute")
    ax.plot(f["eps"], 100 * f["cv_norm"], color="#2a78d6", marker="o", ms=4, label="σ(ε) / σ_plateau")
    ax.set(xlabel="déformation ε (-)", ylabel="dispersion entre pièces (CV, %)",
           title=f"Test de forme commune ({f['n']} pièces, 20 mm/min)")
    ax.legend()
    return _sauver(fig, dossier, "2_forme_commune.png")


def relaxation(R, dossier):
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for l in R["lignes_v20"]:
        if l["t_maintien_min"] <= 0 or "r1" not in l:
            continue
        c = l["essai"].courbe
        i0, i1 = c.i_fin_charge, c.i_ouverture
        t = c.t[i0:i1 + 1] - c.t[i0]
        m = t > 0.05
        ax.semilogx(t[m], c.F[i0:i1 + 1][m] / c.F[i0], color=COUL_H[l["H"]], ls=TRAIT_T[l["T_plateaux_C"]],
                    lw=0.7, alpha=0.8)
    rm = R["relaxation_maitresse"]
    n, tau = rm["n"], rm["tau_s"]
    t = np.logspace(-1.3, 2.8, 100)
    ax.semilogx(t, (1 + t / tau) ** (-n), color=ENCRE2, lw=1.5, ls=":",
                label=f"loi puissance (médiane) : (1 + t/{tau:.1f} s)^(-{n:.2f}), RMS {rm['rms']:.3f}")
    ax.semilogx(t, np.exp(-(t / rm["tau_kww_s"]) ** rm["beta_kww"]), color=ENCRE, lw=2,
                label=f"exponentielle étirée (médiane) : exp(-(t/{rm['tau_kww_s']:.0f} s)^{rm['beta_kww']:.2f}), RMS {rm['rms_kww']:.3f}")
    ax.set(xlabel="temps depuis la fin de la charge (s)", ylabel="F / F(fin de charge) (-)",
           title=f"Relaxation pendant le maintien ({R['relaxation']['n']} pièces)")
    _legende_groupes(ax, loc="lower left")
    ax.legend(handles=ax.get_legend().legend_handles + ax.lines[-2:], fontsize=7, loc="lower left")
    return _sauver(fig, dossier, "3_relaxation.png")


def thermique(R, config, dossier):
    """Profils de température (solveur volumes finis, mise en place comprise) et température
    de la couche qui s'effondre."""
    from ..thermique import simulation as si
    from matplotlib.lines import Line2D
    n = config["projet"]["numerique"]["n_couches"]
    A = R["lignes_v20"]
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6))
    instants = ((-config["projet"]["protocole"].get("mise_en_place_s", 0.0) + 0.1, ":", "pièce posée"),
                (0.0, "-.", "début de la charge"), (18.0, "--", "ε ≈ 0.30"), (36.0, "-", "fin de charge, ε ≈ 0.60"))
    for H in ("H0", "H2"):
        l = next(x for x in A if x["H"] == H and x["T_plateaux_C"] == 170.0)
        hist = si.simuler(l["essai"], config, t_fin_s=l["t_charge_s"])
        for t, ls, _ in instants:
            axs[0].plot(100 * hist.z0_mm / l["e0_mm"], hist.a_l_instant(t), color=COUL_H[H], ls=ls, lw=1.1)
    axs[0].legend(handles=[Line2D([], [], color=COUL_H[h], label=f"{NOM_H[h]}, plateaux 170 °C") for h in ("H0", "H2")]
                  + [Line2D([], [], color=ENCRE2, ls=ls, label=f"t = {t:.0f} s : {lab}") for t, ls, lab in instants],
                  fontsize=7, loc="upper center")
    axs[0].set(xlabel="position matérielle (% de l'épaisseur initiale ; 0 = plateau inférieur fixe)",
               ylabel="température (°C)", ylim=(10, 200),
               title="Profils calculés (volumes finis), mise en place sur le plateau inférieur comprise")
    eps = np.linspace(0.02, 0.5, 25)
    for (H, Tp), g in R["groupes"].items():
        l = next(x for x in A if x["H"] == H and x["T_plateaux_C"] == Tp)
        hist = si.simuler(l["essai"], config, t_fin_s=0.5 * l["e0_mm"] / (l["v_mm_min"] / 60.0) + 1.0)
        axs[1].plot(eps, si.T_front(l["essai"], hist, eps, l["eps_D_GA"], n), color=COUL_H[H], ls=TRAIT_T[Tp])
        axs[1].axhline(g["Tg_lig_kwei"], color=COUL_H[H], lw=0.6, alpha=0.6)
    axs[1].set(xlabel="déformation ε (-)", ylabel="température (°C)")
    axs[1].title.set_text("Couche qui s'effondre à ε : température calculée\n(traits fins : Tg de la lignine, Kwei)")
    _legende_groupes(axs[1], loc="upper right")
    return _sauver(fig, dossier, "4_thermique.png")


def tg_humidite(R, config, dossier):
    mat, modele = config["materiau"], config["modele"]
    M = np.linspace(0, 25, 200)
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    styles = [("lignine", "bois", "kwei", "#6250d6", "-", "lignine, Kwei (Kelley 1987)"),
              ("hemicelluloses", "bois", "kwei", "#e87ba4", "-", "hémicelluloses, Kwei (Kelley 1987)"),
              ("lignine", "partage", "kwei", "#6250d6", ":", "lignine, Kwei, eau partagée (proposition)"),
              ("hemicelluloses", "partage", "kwei", "#e87ba4", ":", "hémicelluloses, Kwei, eau partagée (proposition)"),
              ("lignine", "bois", "gordon_taylor_v4", ENCRE2, "--", "lignine, Gordon-Taylor (v4)")]
    for cons, eau, loi, c, ls, lab in styles:
        mod = {"tg": {**modele["tg"], cons: loi}, "eau_constituants": eau}
        ax.plot(M, tg.Tg(M, cons, mat, mod), color=c, ls=ls, label=lab)
    for l in R["lignes_v20"]:
        ax.plot(l["M0_pct"], l["T_init_C"], "o", ms=5, mfc=COUL_H[l["H"]], mec=FOND, mew=0.8)
    for T in (130, 170):
        ax.axhline(T, color=ENCRE2, lw=0.6, ls=TRAIT_T[float(T)])
        ax.text(0.3, T + 3, f"plateaux {T} °C", ha="left", fontsize=7, color=ENCRE2)
    ax.set(xlabel="humidité du bois M (%)", ylabel="température (°C)", ylim=(-40, 230),
           title="Tg(M) des constituants et état initial des pièces (points)")
    ax.legend(fontsize=7, loc="lower left")
    return _sauver(fig, dossier, "5_tg_et_etats.png")


def normalisation(R, dossier):
    A = R["lignes_v20"]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (cle, nom) in zip(axs, (("lig_kwei", "lignine (Kwei)"), ("hemi_kwei", "hémicelluloses (Kwei)"),
                                    ("lig_GT_v4", "lignine (Gordon-Taylor v4)"))):
        for l in A:
            ax.plot(l["T_front_C"] - l[f"Tg_{cle}"], l["sigma_pl_MPa"], "o" if l["T_plateaux_C"] == 170 else "s",
                    ms=5, mfc=COUL_H[l["H"]], mec=FOND, mew=0.8)
        ax.set_yscale("log")
        ax.set(xlabel=f"T* = T_front - Tg {nom} (°C)", ylabel="σ_plateau (MPa)")
    axs[0].set_title("Contrainte de plateau en fonction de T*  (carrés 130 °C, ronds 170 °C)", loc="left")
    _legende_groupes(axs[2], T_presents=(), loc="upper right")
    return _sauver(fig, dossier, "6_normalisation_Tg.png")


def intra_groupes(R, dossier):
    A = R["lignes_v20"]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for l in A:
        g = R["groupes"][(l["H"], l["T_plateaux_C"])]
        rel = l["sigma_pl_MPa"] / g["sigma_pl_MPa"]
        kw = dict(marker="o" if l["T_plateaux_C"] == 170 else "s", ms=5, mfc=COUL_H[l["H"]], mec=FOND, ls="")
        axs[0].plot(l["M0_pct"] - g["M0_pct"], rel, **kw)
        axs[1].plot(l["rho0"] / g["rho0"], rel, **kw)
    ip = R["intra_plateau"]
    pente_inter = np.mean([p["dlog_sigma_dM"] for p in R["pentes_inter"].values()])
    x = np.linspace(-5, 4, 10)
    axs[0].plot(x, 10 ** (pente_inter * x), color=ENCRE, lw=1.5, label=f"attendu si M agissait comme entre H1 et H2 ({pente_inter:.3f}/%)")
    axs[0].plot(x, 10 ** (ip["b_M"] * x), color=ENCRE2, ls="--", label=f"mesuré dans les groupes ({ip['b_M']:+.3f} ± {ip['u_b_M']:.3f}/%)")
    axs[0].set(xlabel="M0 - moyenne du groupe (points %)", ylabel="σ_plateau / moyenne du groupe",
               title="Humidité à l'intérieur d'un groupe (H x T)")
    axs[0].legend(fontsize=7)
    r = np.linspace(0.85, 1.15, 10)
    for n, ls in ((2, ":"), (3, "--")):
        axs[1].plot(r, r ** n, color=ENCRE2, ls=ls, label=f"Gibson-Ashby n = {n}")
    axs[1].plot(r, r ** ip["n_rho"], color=ENCRE, lw=1.5, label=f"mesuré n = {ip['n_rho']:.2f} ± {ip['u_n_rho']:.2f}")
    axs[1].set(xlabel="ρ0 / moyenne du groupe", ylabel="σ_plateau / moyenne du groupe",
               title="Masse volumique à l'intérieur d'un groupe")
    axs[1].legend(fontsize=7)
    return _sauver(fig, dossier, "7_effets_intra_groupes.png")


def vitesse(R, dossier):
    fig, ax = plt.subplots(figsize=(6, 4))
    for ech, d in R["vitesse"].items():
        ax.loglog(d["v"], d["sigma_pl"], "o-", color=COUL_H[d["H"]], ms=6,
                  label=f"{NOM_H[d['H']].split(',')[0]} (échantillon {ech}) : m = {d['m']:.2f}")
        for v, s, M in zip(d["v"], d["sigma_pl"], d["M"]):
            ax.annotate(f"{M:.1f} %", (v, s), textcoords="offset points", xytext=(5, -10), fontsize=7, color=ENCRE2)
    ax.set(xlabel="vitesse de compression (mm/min)", ylabel="σ_plateau (MPa)",
           title="Effet de la vitesse, 170 °C, sans maintien\n(étiquettes : humidité de chaque pièce)")
    ax.legend(fontsize=7)
    return _sauver(fig, dossier, "8_vitesse.png")


def machine(R, dossier):
    fig, ax = plt.subplots(figsize=(6, 3.8))
    S = R["sensibilite_machine"]
    noms = list(S)
    ax.bar(noms, [S[n]["E_app_median"] for n in noms], color="#2a78d6", width=0.55)
    for i, n in enumerate(noms):
        ax.text(i, S[n]["E_app_median"] + 2, f"{S[n]['E_app_median']:.0f}", ha="center", fontsize=8, color=ENCRE)
    ax.set(ylabel="module apparent médian (MPa)",
           title=f"Sensibilité à la raideur de la presse\n(borne mesurée : k_machine ≥ {R['machine']['k_sys_max']:.0f} kN/mm)")
    ax.grid(axis="x", visible=False)
    return _sauver(fig, dossier, "9_raideur_machine.png")


def toutes(R, config, dossier: Path) -> list[Path]:
    dossier.mkdir(parents=True, exist_ok=True)
    return [courbes_charge(R, config, dossier), formes(R, dossier), relaxation(R, dossier),
            thermique(R, config, dossier), tg_humidite(R, config, dossier), normalisation(R, dossier),
            intra_groupes(R, dossier), vitesse(R, dossier), machine(R, dossier)]


def niveau0(N: dict, R: dict, dossier: Path) -> Path:
    """Prévu (niveau 0, aucun ajustement) contre mesuré, moyennes par groupe, 4 variantes."""
    from matplotlib.lines import Line2D
    marq = {"reuss / flambement": "o", "reuss / plastique": "s", "voigt / flambement": "^", "voigt / plastique": "D"}
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    for nom, v in N["variantes"].items():
        for (H, T), g in v["groupes"].items():
            kw = dict(marker=marq[nom], ms=7, mfc=COUL_H[H] if T == 170 else FOND, mec=COUL_H[H], mew=1.4, ls="")
            axs[0].loglog(g["E_app_MPa"], g["E_app_prevu"], **kw)
            axs[1].loglog(g["sigma_pl_MPa"], g["sigma_pl_prevu"], **kw)
    for ax, (lo, hi) in zip(axs[:2], ((0.5, 400), (0.04, 12))):
        x = np.array([lo, hi])
        ax.plot(x, x, color=ENCRE, lw=1)
        ax.fill_between(x, x / 2, x * 2, color=GRILLE, alpha=0.6, lw=0)
        ax.set(xlim=(lo, hi), ylim=(lo, hi))
    axs[0].set(xlabel="E_app mesuré (MPa)", ylabel="E_app prévu (MPa)", title="Module apparent (bande grise : facteur 2)")
    axs[1].set(xlabel="σ_plateau mesuré (MPa)", ylabel="σ_plateau prévu (MPa)", title="Contrainte de plateau")
    for l in R["lignes_v20"]:
        axs[2].plot(l["T_front_C"] - l["Tg_lig_kwei"], l["sigma_pl_MPa"] / l["E_app_MPa"], "o", ms=5,
                    mfc=COUL_H[l["H"]], mec=FOND)
    v0 = next(iter(N["variantes"].values()))
    for nom, ls in (("reuss / flambement", "-"), ("reuss / plastique", "--")):
        r = N["variantes"][nom]["groupes"][("H0", 130.0)]["rapport_prevu"]
        axs[2].axhline(r, color=ENCRE2, ls=ls, label=f"{nom.split(' / ')[1]} (prévu) : {r:.3f}")
    axs[2].set(xlabel="T* = T_front - Tg lignine (°C)", ylabel="σ_plateau / E_app (-)", ylim=(0, 0.11),
               title="Test du mécanisme (indépendant du module de paroi)")
    axs[2].legend(fontsize=7, loc="upper left")
    h = [Line2D([], [], marker=m, ls="", color=ENCRE2, mfc=FOND, label=f"matrice {n}") for n, m in marq.items()]
    h += [Line2D([], [], marker="o", ls="", mfc=c, mec=c, label=NOM_H[k]) for k, c in COUL_H.items()]
    h += [Line2D([], [], marker="o", ls="", mfc=FOND, mec=ENCRE2, label="creux : 130 °C, plein : 170 °C")]
    axs[0].legend(handles=h, fontsize=6.5, loc="upper left")
    return _sauver(fig, dossier, "10_niveau0.png")


def thermique_piece(hist, e, dossier: Path) -> Path:
    """Profils (instants clés) et températures bas / cœur / haut au cours du temps, pour UNE pièce."""
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.3))
    n = hist.T_C.shape[1]
    instants = [(hist.t_s[0] + 0.1, ":", "pièce posée"), (0.0, "-.", "début de la charge")]
    t_ch = 0.6 * e.e0_mm / (e.v_mm_min / 60.0)
    instants += [(t_ch / 2, "--", "mi-charge"), (t_ch, "-", "fin de charge")]
    if hist.t_s[-1] > t_ch + 5:
        instants.append((hist.t_s[-1], (0, (1, 1)), "fin du maintien"))
    for t, ls, lab in instants:
        axs[0].plot(100 * hist.z0_mm / e.e0_mm, hist.a_l_instant(t), color=COUL_H.get(e.H, ENCRE), ls=ls,
                    label=f"t = {t:.0f} s : {lab}")
    axs[0].set(xlabel="position matérielle (% de e0 ; 0 = plateau inférieur fixe)", ylabel="température (°C)",
               title="Profils de température")
    axs[0].legend(fontsize=7)
    for i, lab, c in ((0, "couche du bas", "#e34948"), (n // 2, "cœur", ENCRE), (n - 1, "couche du haut", "#2a78d6")):
        axs[1].plot(hist.t_s, hist.T_C[:, i], color=c, label=lab)
    axs[1].axvline(0, color=ENCRE2, lw=0.7)
    axs[1].axvline(t_ch, color=ENCRE2, lw=0.7, ls="--")
    axs[1].set(xlabel="temps (s ; 0 = début de la charge, tirets = fin de charge)", ylabel="température (°C)",
               title="Températures au cours de l'essai")
    axs[1].legend(fontsize=7)
    fig.suptitle(e.etiquette(), fontsize=9)
    return _sauver(fig, dossier, f"thermique_{e.code}.png")


def validation(ev_cal: dict, ev_val: dict, dossier: Path) -> Path:
    """Prévu contre mesuré, pièce par pièce : calibration (creux) et validation (pleins)."""
    fig, axs = plt.subplots(1, 2, figsize=(12, 5))
    for ev, plein in ((ev_cal, False), (ev_val, True)):
        for l in ev["lignes"]:
            H, T = l["groupe"]
            kw = dict(marker="o" if T == 170 else "s", ms=6, ls="", mec=COUL_H[H], mew=1.2,
                      mfc=COUL_H[H] if plein else FOND)
            axs[0].loglog(l["E_mes"], l["E_prevu"], **kw)
            axs[1].loglog(l["s_mes"], l["s_prevu"], **kw)
    for ax, (lo, hi), nom, cle in ((axs[0], (30, 500), "module apparent E_app (MPa)", "E"),
                                   (axs[1], (0.6, 10), "contrainte de plateau σ_pl (MPa)", "s")):
        x = np.array([lo, hi])
        ax.plot(x, x, color=ENCRE, lw=1)
        ax.fill_between(x, x / 1.25, x * 1.25, color=GRILLE, alpha=0.7, lw=0)
        ax.set(xlim=(lo, hi), ylim=(lo, hi), xlabel=f"{nom} mesuré", ylabel=f"{nom} prévu",
               title=f"{nom.split(' (')[0][0].upper() + nom.split(' (')[0][1:]} : validation RMS log10 = {ev_val[f'rms_log_{cle}']:.3f} "
                     f"(±{100 * (10 ** ev_val[f'rms_log_{cle}'] - 1):.0f} %)")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", mfc=c, mec=c, label=NOM_H[k]) for k, c in COUL_H.items()]
    h += [Line2D([], [], marker="o", ls="", mfc=FOND, mec=ENCRE2, label="creux : calibration (18 pièces)"),
          Line2D([], [], marker="o", ls="", mfc=ENCRE2, mec=ENCRE2, label="plein : validation (jamais vues)"),
          Line2D([], [], marker="s", ls="", mfc=FOND, mec=ENCRE2, label="carré 130 °C, rond 170 °C")]
    axs[0].legend(handles=h, fontsize=7, loc="upper left")
    axs[1].text(0.98, 0.03, "bande grise : ±25 %", transform=axs[1].transAxes, ha="right", fontsize=7, color=ENCRE2)
    return _sauver(fig, dossier, "11_validation.png")


def courbes_prevues(ev: dict, dossier: Path, titre: str, nom: str, eps_max: float = 0.62) -> Path:
    """Courbes de chargement prévues (trait épais) et mesurées (fin), une case par groupe H x T.
    eps_max < 0.62 : zoom sur le début de courbe (partie élastique et coude, E4g)."""
    groupes = sorted({o["groupe"] for o in ev["lignes"]})
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    pos = {("H0", 130.0): (0, 0), ("H1", 130.0): (0, 1), ("H2", 130.0): (0, 2),
           ("H0", 170.0): (1, 0), ("H1", 170.0): (1, 1), ("H2", 170.0): (1, 2)}
    for g in groupes:
        ax = axs[pos[g]]
        L = [o for o in ev["lignes"] if o["groupe"] == g]
        for o in L:
            ax.plot(o["eps_mes"], o["sig_mes"], color=COUL_H[g[0]], lw=0.7, alpha=0.6)
            ax.plot(o["resultat"].eps_bois, o["resultat"].sigma_MPa, color=ENCRE, lw=1.0, alpha=0.7)
        rms = np.sqrt(np.mean([o["rms_log"] ** 2 for o in L]))
        ax.set_title(f"{NOM_H[g[0]]}, plateaux {g[1]:.0f} °C — {len(L)} pièces, RMS log10 {rms:.3f}", fontsize=8.5)
        ax.set_xlim(0, eps_max)
        if eps_max < 0.62:
            ax.set_ylim(0, 1.15 * max(float(np.interp(eps_max, o["eps_mes"], o["sig_mes"])) for o in L))
    for ax in axs[1]:
        ax.set_xlabel("déformation nominale du bois ε (-)")
    for ax in axs[:, 0]:
        ax.set_ylabel("contrainte nominale σ (MPa)")
    from matplotlib.lines import Line2D
    axs[0, 0].legend(handles=[Line2D([], [], color=COUL_H["H0"], lw=1, label="mesuré"),
                              Line2D([], [], color=ENCRE, lw=1.2, label="prévu (conditions initiales seules)")],
                     fontsize=8, loc="upper left")
    fig.suptitle(titre, fontsize=10)
    return _sauver(fig, dossier, nom)


def profils_densification(res: dict, dossier: Path) -> Path:
    """Déformation de chaque couche à ε global ≈ 0.15 (début de plateau) et en fin de charge."""
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.4), sharey=False)
    for (lab, H, T), r in res.items():
        z = 100 * r.z0_mm / r.e0_mm
        i = int(np.searchsorted(r.eps_bois, 0.15))
        axs[0].plot(z, r.eps_couches[i], color=COUL_H[H], ls=TRAIT_T[T], label=lab)
        axs[1].plot(z, r.eps_couches[-1], color=COUL_H[H], ls=TRAIT_T[T], label=lab)
    for ax, t in zip(axs, ("ε global ≈ 0.15 : les couches chaudes près des plateaux s'effondrent d'abord (bandes de surface)",
                           "fin de charge (ε ≈ 0.6) : les deux faces ont chauffé, profil presque symétrique")):
        ax.set(xlabel="position matérielle (% de e0 ; 0 = plateau inférieur fixe)", ylabel="déformation de la couche (-)",
               title=t)
        ax.title.set_fontsize(8.5)
    axs[1].legend(fontsize=7)
    return _sauver(fig, dossier, "13_profils_densification.png")


def comparaison_modeles(comp: dict, dossier: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4))
    groupes = sorted({g for v in comp.values() for g in v["biais_groupes"]})
    x = np.arange(len(groupes))
    for i, (nom, v) in enumerate(comp.items()):
        ax.bar(x + (i - 0.5) * 0.38, [100 * (10 ** v["biais_groupes"][g] - 1) for g in groupes], width=0.36,
               color=("#2a78d6", "#a9a8a2")[i], label=f"{nom} : validation RMS log10 {v['val']:.3f}")
    ax.axhline(0, color=ENCRE, lw=0.8)
    ax.set_xticks(x, [f"{g[0]} {g[1]:.0f} °C" for g in groupes])
    ax.set(ylabel="biais moyen prévu / mesuré (%)", title="Test du modèle minimal (2 paramètres calibrés chacun)")
    ax.legend(fontsize=8)
    return _sauver(fig, dossier, "14_modele_minimal.png")


def relaxation_prevue(ev: dict, dossier: Path, titre: str, nom: str = "15_maintiens_prevus.png") -> Path:
    """Maintiens : fraction de force restante r(t), mesurée (fin, couleur) et prévue (noir), par groupe."""
    fig, axs = plt.subplots(2, 3, figsize=(15, 8.0), sharex=True, sharey=True)
    pos = {("H0", 130.0): (0, 0), ("H1", 130.0): (0, 1), ("H2", 130.0): (0, 2),
           ("H0", 170.0): (1, 0), ("H1", 170.0): (1, 1), ("H2", 170.0): (1, 2)}
    for g in sorted({o["groupe"] for o in ev["lignes"]}):
        ax = axs[pos[g]]
        L = [o for o in ev["lignes"] if o["groupe"] == g]
        for o in L:
            ax.plot(o["t"], o["r_mesure"], color=COUL_H[g[0]], lw=0.8, alpha=0.7)
            ax.plot(o["t"], o["r_prevu"], color=ENCRE, lw=1.0, alpha=0.7)
        rms = np.sqrt(np.mean([o["rms"] ** 2 for o in L]))
        ax.set_title(f"{NOM_H[g[0]]}, plateaux {g[1]:.0f} °C — {len(L)} pièces, RMS {rms:.3f}", fontsize=8.5)
        ax.set_xscale("log")
        ax.set_ylim(0, 1.05)
    for ax in axs[1]:
        ax.set_xlabel("temps de maintien (s)")
    for ax in axs[:, 0]:
        ax.set_ylabel("force / force en fin de charge (-)")
    from matplotlib.lines import Line2D
    axs[0, 0].legend(handles=[Line2D([], [], color=COUL_H["H0"], lw=1, label="mesuré"),
                              Line2D([], [], color=ENCRE, lw=1.2, label="prévu")], fontsize=8, loc="lower left")
    fig.suptitle(titre, fontsize=10)
    return _sauver(fig, dossier, nom)


def vitesse_prevue(V: list, dossier: Path, nom: str = "16_effet_vitesse.png") -> Path:
    """Effet de vitesse (phase B) : log10(σ rapide / σ lent), mesuré contre prévu, à ε = 0.1, 0.2, 0.3."""
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    for o in V:
        ax.scatter(o["mesure"], o["prevu"], s=40, color=COUL_H[o["H"]], edgecolor=FOND, lw=1.5, zorder=3)
        ax.annotate(f"{o['H']} ({o['echantillon']})", (o["mesure"][1], o["prevu"][1]), fontsize=7.5, color=ENCRE2,
                    xytext=(5, -10), textcoords="offset points")
    lim = [-0.05, 0.6]
    ax.plot(lim, lim, color=ENCRE2, lw=0.8, ls="--")
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("mesuré : log10(σ 200 mm/min / σ 2 mm/min)")
    ax.set_ylabel("prévu : log10(σ 200 mm/min / σ 2 mm/min)")
    ax.set_title("Effet de vitesse, jamais utilisé en calibration (ε = 0.10, 0.20, 0.30)", fontsize=9)
    return _sauver(fig, dossier, nom)


def piece_prevue(e, o: dict, r_m, dossier: Path) -> Path:
    """Une pièce : chargement prévu contre mesuré (gauche) ; maintien prévu contre mesuré (droite, si maintien)."""
    from matplotlib.lines import Line2D
    maint = r_m is not None and r_m.t_maintien_s is not None and e.courbe is not None and e.courbe.duree_maintien_s > 5
    fig, axs = plt.subplots(1, 2 if maint else 1, figsize=(12.5 if maint else 6.8, 4.8), squeeze=False)
    coul = COUL_H.get(e.H, ENCRE2)
    ax = axs[0, 0]
    ax.plot(o["eps_mes"], o["sig_mes"], color=coul, lw=1.6, label="mesuré (presse)")
    ax.plot(o["resultat"].eps_bois, o["resultat"].sigma_MPa, color=ENCRE, lw=1.4, label="prévu (conditions initiales seules)")
    ax.set_xlabel("déformation nominale du bois ε (-)")
    ax.set_ylabel("contrainte nominale σ (MPa)")
    ax.set_xlim(0, max(0.62, float(np.nanmax(o["eps_mes"])) + 0.01))
    ax.set_ylim(0, None)
    ax.set_title(f"Chargement — écart RMS {100 * (10 ** o['rms_log'] - 1):.0f} %, biais {100 * (10 ** o['biais_log'] - 1):+.0f} %",
                 fontsize=9)
    ax.legend(fontsize=7.5, loc="upper left")
    ax.set_ylim(0, 1.45 * float(np.nanmax(np.r_[o["sig_mes"], o["resultat"].sigma_MPa])))
    # E4g : encart sur le début de courbe (partie élastique et coude)
    ins = ax.inset_axes([0.42, 0.50, 0.36, 0.38])
    ins.plot(o["eps_mes"], o["sig_mes"], color=coul, lw=1.2)
    ins.plot(o["resultat"].eps_bois, o["resultat"].sigma_MPa, color=ENCRE, lw=1.0)
    ins.set_xlim(0, 0.08)
    ins.set_ylim(0, 1.2 * float(np.interp(0.08, o["eps_mes"], o["sig_mes"])))
    ins.tick_params(labelsize=6)
    ins.set_title("ε < 0.08", fontsize=7)
    ins.grid(alpha=0.3)
    if maint:
        c = e.courbe
        i0, i1 = c.i_fin_charge, c.i_ouverture
        tm = c.t[i0:i1 + 1] - c.t[i0]
        sm = c.F[i0:i1 + 1] / e.aire0_mm2
        ax = axs[0, 1]
        ax.plot(tm, sm, color=coul, lw=1.6)
        ax.plot(r_m.t_maintien_s, r_m.sigma_maintien_MPa, color=ENCRE, lw=1.4)
        ax.set_xlabel("temps de maintien (s)")
        ax.set_ylabel("contrainte nominale σ (MPa)")
        ax.set_ylim(0, None)
        ax.set_title(f"Maintien {e.t_maintien_min:g} min (course fixée) — relaxation", fontsize=9)
        ax.legend(handles=[Line2D([], [], color=coul, lw=1.6, label="mesuré"),
                           Line2D([], [], color=ENCRE, lw=1.4, label="prévu")], fontsize=8)
    fig.suptitle(f"{o['conditions']} ({o['code']})", fontsize=10)
    (dossier / "pieces").mkdir(exist_ok=True)
    return _sauver(fig, dossier / "pieces", f"piece_{o['code']}.png")


def simulations(res: list, dossier: Path, nom: str = "simulation.png") -> Path:
    """Commande simuler : chargement (et maintien) prévus pour des données initiales libres, superposés."""
    avec_m = any(r.t_maintien_s is not None for _, r, _ in res)
    fig, axs = plt.subplots(1, 2 if avec_m else 1, figsize=(12.5 if avec_m else 6.8, 4.8), squeeze=False)
    couleurs = ["#2a78d6", "#eb6834", "#1baf7a", "#8a5cd1", "#c9a227", "#d2477a", "#52514e"]
    for i, (e, r, hors) in enumerate(res):
        c = couleurs[i % len(couleurs)]
        lab = f"{e.code} : {e.M0_pct:g} %, pièce {e.T_initiale_C:g} °C, plateaux {e.T_plateaux_C:g} °C, {e.v_mm_min:g} mm/min" + \
              (" (hors domaine)" if hors else "")
        axs[0, 0].plot(r.eps_bois, r.sigma_MPa, color=c, lw=1.5, ls="--" if hors else "-", label=lab)
        if avec_m and r.t_maintien_s is not None:
            axs[0, 1].plot(r.t_maintien_s, r.sigma_maintien_MPa, color=c, lw=1.5, ls="--" if hors else "-")
    axs[0, 0].set_xlabel("déformation nominale du bois ε (-)")
    axs[0, 0].set_ylabel("contrainte nominale σ (MPa)")
    axs[0, 0].set_ylim(0, None)
    axs[0, 0].set_title("Chargement prévu (données initiales seules)", fontsize=9)
    axs[0, 0].legend(fontsize=7, loc="upper left")
    if avec_m:
        axs[0, 1].set_xlabel("temps de maintien (s)")
        axs[0, 1].set_ylabel("contrainte nominale σ (MPa)")
        axs[0, 1].set_ylim(0, None)
        axs[0, 1].set_title("Maintien prévu (course fixée)", fontsize=9)
    return _sauver(fig, dossier, nom)


def ouverture_prevue(items: list, dossier: Path, nom: str = "13_ouverture_prevue.png") -> Path:
    """E9 : courbes d'ouverture prévues (noir) et mesurées (couleur selon le maintien), par groupe.
    items : liste de (essai, prévision ouverture_complete, mesures ouverture)."""
    groupes = sorted({(e.H, e.T_plateaux_C) for e, _, _ in items}, key=lambda g: (g[1], g[0]))
    coul = {0.0: "#2a78d6", 5.0: "#eb6834", 10.0: "#1baf7a"}
    fig, ax = plt.subplots(2, len(groupes), figsize=(3.4 * len(groupes), 7.2), squeeze=False)
    for j, g in enumerate(groupes):
        a1, a2 = ax[0, j], ax[1, j]
        for e, o, m in items:
            if (e.H, e.T_plateaux_C) != g:
                continue
            c = coul.get(e.t_maintien_min, "#888")
            if m:
                a1.plot(m["rem_d"], m["rem_F"] / 1000, color=c, lw=1.0, alpha=.8)
                a2.plot(m["t"], m["delta"] + m["instantane_mm"], color=c, lw=1.0, alpha=.8)
            a1.plot(o["remontee_delta_mm"], o["remontee_F_N"] / 1000, "--", color="k", lw=1.1)
            a2.plot(o["suivi_t_s"], o["suivi_delta_mm"], "--", color="k", lw=1.1)
        a1.set_yscale("log"); a1.set_ylim(0.1, None)
        a1.set_title(f"{g[0]}, plateaux {g[1]:.0f} °C", fontsize=9)
        a1.set_xlabel("recouvrance pendant la remontée (mm)", fontsize=8); a2.set_xlabel("temps de suivi à 200 N (s)", fontsize=8)
        if j == 0:
            a1.set_ylabel("force (kN)"); a2.set_ylabel("recouvrance cumulée (mm)")
        for a in (a1, a2):
            a.grid(alpha=.3); a.tick_params(labelsize=7)
    h = [plt.Line2D([], [], color=c, label=f"mesuré, maintien {k:g} min") for k, c in coul.items()]
    h.append(plt.Line2D([], [], color="k", ls="--", label="prévu (conditions initiales seules)"))
    fig.legend(handles=h, loc="lower center", ncol=4, fontsize=8)
    fig.suptitle("Ouverture de la presse : remontée du plateau (haut) et suivi à 200 N (bas)", fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    p = Path(dossier) / nom
    fig.savefig(p, dpi=130); plt.close(fig)
    return p


def essai_complet(items: list, dossier: Path, titre: str, nom: str = "14_essais_complets.png") -> Path:
    """E13 : l'essai ENTIER, prévu contre mesuré — force (échelle log) et épaisseur de la pièce en fonction du temps :
    charge, maintien, remontée du plateau, suivi à 200 N. items : [(essai, ResultatCycles)], une case par pièce."""
    n = len(items)
    nc = min(3, n)
    nl = int(np.ceil(n / nc))
    fig, axs = plt.subplots(2 * nl, nc, figsize=(5.2 * nc, 5.0 * nl), squeeze=False)
    for k, (e, R) in enumerate(items):
        l, c = 2 * (k // nc), k % nc
        coul = COUL_H.get(e.H, ENCRE2)
        cb = e.courbe
        aF, aE = axs[l, c], axs[l + 1, c]
        t_p = np.asarray(R.t_s)
        F_p = np.asarray(R.sigma_MPa) * e.aire0_mm2 / 1000.0
        ep_p = e.e0_mm - np.asarray(R.ecrasement_mm)
        if cb is not None:
            db = cb.d_bois if cb.d_bois is not None else cb.d
            aF.plot(cb.t, np.maximum(cb.F, 1.0) / 1000.0, color=coul, lw=1.5, label="mesuré")
            aE.plot(cb.t, e.e0_mm - db, color=coul, lw=1.5)
        aF.plot(t_p, np.maximum(F_p, 1e-3), color=ENCRE, lw=1.1, label="prévu")
        aE.plot(t_p, ep_p, color=ENCRE, lw=1.1)
        if R.epaisseur_finale_mm is not None:
            aE.plot([t_p[-1] + 10.0], [R.epaisseur_finale_mm], "o", color=ENCRE, ms=4)
        if e.e_apres_mm is not None:
            aE.plot([t_p[-1] + 10.0], [e.e_apres_mm], "s", color=coul, ms=5)
        aF.set_yscale("log")
        aF.set_ylim(0.1, None)
        aF.set_ylabel("force (kN)")
        aE.set_ylabel("épaisseur (mm)")
        aE.set_xlabel("temps depuis le début de la compression (s)")
        aF.set_title(f"{e.H} {e.T_plateaux_C:.0f} °C, maintien {e.t_maintien_min:g} min ({e.code})", fontsize=9)
        aF.grid(alpha=0.3); aE.grid(alpha=0.3)
        if k == 0:
            aF.legend(fontsize=7.5, loc="lower left")
    for k in range(n, nl * nc):
        axs[2 * (k // nc), k % nc].axis("off"); axs[2 * (k // nc) + 1, k % nc].axis("off")
    fig.suptitle(titre, fontsize=11)
    fig.tight_layout()
    return _sauver(fig, dossier, nom)
