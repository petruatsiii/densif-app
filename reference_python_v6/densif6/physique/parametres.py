"""Paramètres numériques passés au noyau de calcul (Numba) : un tableau de flottants, indexé par des constantes.

Toutes les valeurs viennent de config/materiau_v6.json (avec leur source) ou en sont DÉRIVÉES ici (la dérivation
est écrite à côté). Unités internes : s, m pour la thermique et l'eau ; MPa, mm pour la mécanique ; M en kg/kg.
"""
from __future__ import annotations

import math

import numpy as np

from ..configuration import valeur

NOMS = [
    # transition vitreuse (Kwei)
    "Tg_eau_K", "TgL_K", "kL", "qL", "TgH_K", "kH", "qH", "w_C",
    # mobilité (WLF / Arrhenius) et temps d'observation
    "tau_g", "C1", "C2", "Ea_bas", "t_el", "t_eff",
    # paroi
    "E_c", "EL_g", "EH_g", "Tref_star", "s_g", "Em_r_ratio", "xi", "Vc", "xL", "xH", "sig_y100", "Vact_m3",
    # cellules
    "C_E", "n_E", "C_el", "C_pl", "D_dens", "alpha", "rho_s", "n_min",
    # mémoire
    "tau_fix180", "rapport_sec", "Ea_fix",
    # mécanosorption
    "mu",
    # thermique (Wood Handbook)
    "kA", "kB", "kC", "c0a", "c0b", "c_eau", "Ab1", "Ab2", "Ab3",
    # eau
    "Qs0", "Qs_dec", "Dva0", "K_L", "f_T", "mu_g", "n_ferm", "rho_v_amb", "T_iso_max",
    # options (0/1)
    "opt_memoire", "opt_mecano", "opt_fix_sechage", "opt_transport_epaisseur", "opt_contacts_elastiques", "opt_recouvrance_mobilite", "lam_ct", "sig0_ct", "R_reseau", "s_fix", "opt_C_constant", "opt_collage_total", "opt_densif", "s_eD", "beta_r", "opt_hemi_liees", "rH_ratio", "opt_vaisseaux_couche", "opt_ct_memoire",
    # v6.5 (audit de cohérence du 22/12/2026)
    "opt_visco_mem", "opt_caoutchouc_unique", "opt_el_actuelle", "opt_diff_transv", "a_retrait", "opt_seuil_eyring", "sig_0",
    # v6.6 (extrapolation, 22/12/2026)
    "opt_mousse", "f_rad", "opt_courts",
    # v6.7 : briques que l'étude d'ablation retire une à une (toutes en place par défaut)
    "f_latente", "opt_sechage", "opt_fermeture", "opt_migration", "opt_flambement", "opt_charnieres", "f_vitesse", "opt_seuil_chaud",
]
I = {n: i for i, n in enumerate(NOMS)}
globals().update({"P_" + n: i for n, i in I.items()})   # P_TgL_K, ... (constantes de compilation pour Numba)
N_PARAM = len(NOMS)

CHEMINS = {
    "Tg_eau_K": ("transition_vitreuse.eau_Tg_C", 273.15), "TgL_K": ("transition_vitreuse.lignine_Tg_sec_C", 273.15),
    "kL": ("transition_vitreuse.lignine_k", 0), "qL": ("transition_vitreuse.lignine_q_K", 0),
    "TgH_K": ("transition_vitreuse.hemicelluloses_Tg_sec_C", 273.15), "kH": ("transition_vitreuse.hemicelluloses_k", 0),
    "qH": ("transition_vitreuse.hemicelluloses_q_K", 0), "w_C": ("paroi.largeur_seuil_C", 0),
    "tau_g": ("mobilite.tau_Tg_s", 0), "C1": ("mobilite.C1_WLF", 0), "C2": ("mobilite.C2_WLF_K", 0),
    "t_el": ("mobilite.temps_elastique_s", 0), "t_eff": ("mobilite.temps_effondrement_s", 0),
    "E_c": ("paroi.E_cellulose_MPa", 0), "EL_g": ("paroi.E_lignine_vitreux_MPa", 0),
    "EH_g": ("paroi.E_hemicelluloses_vitreux_MPa", 0), "Tref_star": ("paroi.T_etoile_ref_C", 0),
    "s_g": ("paroi.pente_vitreuse_module_par_C", 0), "xi": ("paroi.halpin_tsai_xi", 0),
    "Vc": ("composition.fraction_volumique_cellulose", 0), "sig_y100": ("paroi.seuil_paroi_MPa", 0),
    "C_E": ("cellules.C_module", 0), "n_E": ("cellules.exposant_module", 0), "C_el": ("cellules.C_flambement", 0), "C_pl": ("cellules.C_plastique", 0),
    "D_dens": ("cellules.D_densification", 0), "alpha": ("cellules.alpha_compaction", 0),
    "rho_s": ("cellules.rho_paroi", 0), "n_min": ("cellules.exposant_min", 0),
    "tau_fix180": ("memoire.tau_fixation_vapeur_180C_s", 0), "rapport_sec": ("memoire.rapport_sec_vapeur", 0),
    "mu": ("mecanosorption.mu", 0),
    "kA": ("thermique.conductivite_A", 0), "kB": ("thermique.conductivite_B", 0), "kC": ("thermique.conductivite_C", 0),
    "c0a": ("thermique.c0_a", 0), "c0b": ("thermique.c0_b", 0), "c_eau": ("thermique.c_eau", 0),
    "Ab1": ("thermique.Ac_b1", 0), "Ab2": ("thermique.Ac_b2", 0), "Ab3": ("thermique.Ac_b3", 0),
    "Qs0": ("eau.chaleur_sorption_0_kJ_kg", 0), "Qs_dec": ("eau.chaleur_sorption_decroissance_par_pct", 0),
    "Dva0": ("eau.diffusivite_vapeur_air_273K_m2_s", 0), "K_L": ("eau.permeabilite_longitudinale_m2", 0),
    "f_T": ("eau.facteur_transverse", 0), "mu_g": ("eau.viscosite_gaz_Pa_s", 0), "n_ferm": ("eau.exposant_fermeture", 0),
    "rho_v_amb": ("eau.vapeur_ambiante_kg_m3", 0), "T_iso_max": ("eau.isotherme_T_max_C", 0),
}


def halpin_tsai(Ef: float, Em: float, Vf: float, xi: float) -> float:
    eta = (Ef / Em - 1.0) / (Ef / Em + xi)
    return Em * (1.0 + xi * eta * Vf) / (1.0 - eta * Vf)


def construire(config: dict) -> np.ndarray:
    """Tableau des paramètres depuis la configuration (valeurs courantes, calibrées comprises)."""
    mat, mod = config["materiau"], config["modele"]
    p = np.zeros(N_PARAM)
    for n, (ch, dec) in CHEMINS.items():
        p[I[n]] = valeur(mat, ch) + dec
    fm = valeur(mat, "paroi.facteur_matrice_en_place") if "facteur_matrice_en_place" in mat["paroi"] else 1.0
    p[I["EL_g"]] *= fm
    p[I["EH_g"]] *= fm
    if mod.get("plastification_commune", False):
        # sensibilité de Tg à l'eau : k publiés (Kelley et al. 1987, essais sur du bois), adaptés au peuplier étudié par
        # un même facteur f pour les deux constituants (v6.5, hypothèse du modèle) au lieu de la lignine seule
        f = valeur(mat, "transition_vitreuse.facteur_eau_en_place")
        p[I["kL"]] = f * valeur(mat, "transition_vitreuse.lignine_k_publie")
        p[I["kH"]] = f * valeur(mat, "transition_vitreuse.hemicelluloses_k")
    comp = {k: valeur(mat, f"composition.{k}") for k in ("lignine", "hemicelluloses")}
    s = comp["lignine"] + comp["hemicelluloses"]
    p[I["xL"]], p[I["xH"]] = comp["lignine"] / s, comp["hemicelluloses"] / s
    # module caoutchoutique EN PLACE de la matrice (DER) : celui qui donne à la paroi (Halpin–Tsai) le rapport
    # caoutchouc/vitreux publié pour le bois (Salmén 1984). Inversion par dichotomie en échelle logarithmique.
    r = valeur(mat, "paroi.rapport_caoutchouc_paroi")
    Ec, xi, Vc = p[I["E_c"]], p[I["xi"]], p[I["Vc"]]
    Emg = p[I["xL"]] * p[I["EL_g"]] + p[I["xH"]] * p[I["EH_g"]]
    Ewg = halpin_tsai(Ec, Emg, Vc, xi)
    lo, hi = math.log(1e-3), math.log(Emg)
    for _ in range(80):
        mi = 0.5 * (lo + hi)
        if halpin_tsai(Ec, math.exp(mi), Vc, xi) < r * Ewg:
            lo = mi
        else:
            hi = mi
    Em_r = math.exp(0.5 * (lo + hi))
    p[I["Em_r_ratio"]] = Em_r / Emg
    if mod.get("module_caoutchouc_unique", False) and mod.get("hemicelluloses_ancrees", False):
        # un seul module caoutchoutique (v6.5) : « rapport_caoutchouc_paroi » est celui de la PAROI entière (ce que
        # mesure une DMA) ; les hémicelluloses ayant leur propre rapport, celui de la lignine s'en déduit.
        rH = valeur(mat, "paroi.rapport_caoutchouc_hemicelluloses")
        rL = (Em_r - rH * p[I["xH"]] * p[I["EH_g"]]) / (p[I["xL"]] * p[I["EL_g"]])
        p[I["Em_r_ratio"]] = min(max(rL, 1e-4), 1.0)
        p[I["opt_caoutchouc_unique"]] = 1.0
    p[I["Vact_m3"]] = valeur(mat, "paroi.volume_activation_nm3") * 1e-27
    p[I["Ea_bas"]] = valeur(mat, "mobilite.Ea_sous_Tg_kJ_mol") * 1e3
    p[I["Ea_fix"]] = valeur(mat, "memoire.Ea_fixation_kJ_mol") * 1e3
    p[I["opt_memoire"]] = 1.0 if mod.get("fixation", True) else 0.0
    p[I["opt_mecano"]] = 1.0 if mod.get("mecanosorption", True) else 0.0
    p[I["opt_fix_sechage"]] = 1.0 if mod.get("fixation_sechage", True) else 0.0
    p[I["opt_transport_epaisseur"]] = 1.0 if mod.get("transport_vapeur_epaisseur", False) else 0.0
    p[I["opt_contacts_elastiques"]] = valeur(mat, "memoire.fraction_contacts_elastiques")
    p[I["opt_recouvrance_mobilite"]] = 1.0 if mod.get("recouvrance_mobilite", False) else 0.0
    # contact rugueux des parois (Greenwood–Williamson) : λ = rugosité de paroi / diamètre de cellule
    if mod.get("contact_rugueux", True) or mod.get("contact_memoire", False):
        p[I["lam_ct"]] = valeur(mat, "contacts.rugosite_paroi_um") / valeur(mat, "contacts.diametre_cellule_um")
    p[I["sig0_ct"]] = valeur(mat, "contacts.contrainte_adhesion_MPa")
    p[I["opt_collage_total"]] = 1.0 if mod.get("collage_parois_flambees", False) else 0.0
    p[I["s_eD"]] = (valeur(mat, "cellules.dispersion_densite_locale")
                    if mod.get("dispersion_densification", False) else 0.0)
    p[I["beta_r"]] = (valeur(mat, "mobilite.exposant_spectre_relaxation")
                      if mod.get("transition_large", False) else 1.0)
    # l'isotherme prolongée n'a d'effet que si la table est lue au-delà de 100 °C (correction v6.2)
    if mod.get("isotherme_prolongee", False):
        p[I["T_iso_max"]] = max(p[I["T_iso_max"]], 200.0)
    p[I["opt_hemi_liees"]] = 1.0 if mod.get("hemicelluloses_liees", False) else 0.0
    p[I["opt_vaisseaux_couche"]] = 1.0 if mod.get("vaisseaux_par_couche", False) else 0.0
    p[I["opt_ct_memoire"]] = 1.0 if mod.get("contact_memoire", False) else 0.0
    p[I["opt_visco_mem"]] = 1.0 if mod.get("viscoelasticite_memoire", False) else 0.0
    p[I["opt_el_actuelle"]] = 1.0 if mod.get("elasticite_epaisseur_actuelle", False) else 0.0
    p[I["opt_diff_transv"]] = 1.0 if mod.get("diffusion_transverse", False) else 0.0
    if mod.get("seuil_eyring", False):
        p[I["opt_seuil_eyring"]] = 1.0
        # σ_0 : le seuil s'annule à la Tg de la lignine SÈCHE (au-delà, plus aucun verre dans la paroi) → aucune
        # constante ajustée. Laissé libre (seuil_athermique_libre), le seuil calibré s'annule entre 185 et 211 °C selon
        # la variante du modèle, pour une Tg sèche publiée de 205 °C (journal, 22/12/2026).
        TK = p[I["TgL_K"]]
        p[I["sig_0"]] = (1.380649e-23 * TK / (valeur(mat, "paroi.volume_activation_nm3") * 1e-27) * 1e-6
                         * math.log(1.380649e-23 * TK / 6.62607015e-34 * 60.0))
        if mod.get("seuil_athermique_libre", False):
            p[I["sig_0"]] = valeur(mat, "paroi.seuil_athermique_MPa")
    # effondrement (v6.6) : lois des structures à cellules ouvertes en trois dimensions, σ_el = 0.05 Es ρr² et
    # σ_pl = 0.3 σ_ys ρr^1.5 (Gibson & Ashby 1997), de la même famille que E* = Es ρr² et que la loi de densification
    # (D = 2.3) déjà retenus ; employées pour le bois en compression transverse par Wolcott (1989)
    if mod.get("effondrement", "nid_abeilles") == "mousse":
        p[I["opt_mousse"]] = 1.0
        p[I["C_el"]] = valeur(mat, "cellules.C_flambement_mousse")
        p[I["C_pl"]] = valeur(mat, "cellules.C_plastique_mousse")
    # épaisseur = direction radiale (cernes parallèles aux plateaux) : l'eau y diffuse plus vite qu'en tangentiel
    p[I["f_rad"]] = valeur(mat, "eau.facteur_diffusion_radiale") if mod.get("diffusion_radiale", False) else 1.0
    # sortie de l'eau par les bords : solution exacte de la plaque (Crank 1975), milieu et bord distingués
    p[I["opt_courts"]] = 1.0 if mod.get("diffusion_temps_courts", False) else 0.0
    p[I["a_retrait"]] = valeur(mat, "paroi.retrait_radial_par_humidite") if mod.get("retrait", False) else 0.0
    p[I["rH_ratio"]] = (valeur(mat, "paroi.rapport_caoutchouc_hemicelluloses")
                        if mod.get("hemicelluloses_ancrees", False) else -1.0)
    p[I["opt_densif"]] = {"additive": 0.0, "gibson_ashby": 1.0}[mod.get("densification", "additive")]
    p[I["opt_C_constant"]] = 1.0 if mod.get("sensibilite_vitesse_constante", False) else 0.0
    p[I["s_fix"]] = valeur(mat, "memoire.dispersion_fixation") if "dispersion_fixation" in mat["memoire"] else 0.0
    p[I["R_reseau"]] = valeur(mat, "memoire.rapport_relaxation_reseau") if mod.get("relaxation_reseau", False) else 0.0
    # v6.7 : interrupteurs de l'étude d'ablation (analyse/ablation.py). Toutes ces briques sont EN PLACE par défaut
    for n, option in (("f_latente", "chaleur_evaporation"), ("opt_sechage", "sechage"), ("opt_fermeture", "fermeture_vaisseaux"),
                      ("opt_migration", "migration_eau"), ("opt_flambement", "flambement"), ("opt_charnieres", "charnieres"),
                      ("opt_seuil_chaud", "seuil_thermique")):
        p[I[n]] = 1.0 if mod.get(option, True) else 0.0
    p[I["f_vitesse"]] = 1.0 if mod.get("sensibilite_vitesse", True) else 0.1      # 10 fois moins (à 0 ou 0.01, le calcul implicite n'a plus une seule solution)
    return p


def elements(config: dict, rho0: float) -> dict:
    """Populations et classes de cellules d'une pièce de masse volumique anhydre rho0 (kg/m³).

    Vaisseaux : ρr = 1 − (1 − 2t/D)² (tube à paroi mince). Fibres (+ rayons, parenchyme) : ρr DÉRIVÉE par bilan
    de masse, ρr_bois = f_v ρr_v + (1 − f_v) ρr_f. Chaque population est découpée en classes (Gauss–Hermite) d'une
    log-normale de t/l de coefficient de variation s ; t/l = (√3/2) ρr (nid d'abeilles hexagonal, Gibson–Ashby).
    """
    mat, mod = config["materiau"], config["modele"]
    rs = valeur(mat, "cellules.rho_paroi")
    rr = rho0 / rs
    # option (v6.3) : densité PORTEUSE. Entre planches d'un même lot, une partie de l'écart de densité ne porte pas la
    # charge (proportion vaisseaux/fibres, bois juvénile/mature, extractibles) : ρr_p = ρr_réf (ρ0/ρ_réf)^κ.
    # κ = 1 : nid d'abeilles pur (Gibson–Ashby) ; mesurable par micrographies (épaisseur de paroi vs densité).
    if mod.get("densite_porteuse", False):
        rref = valeur(mat, "cellules.rho_reference")
        rr = rref / rs * (rho0 / rref) ** valeur(mat, "cellules.exposant_densite_porteuse")
    fv = valeur(mat, "anatomie.fraction_vaisseaux")
    D, t = valeur(mat, "anatomie.diametre_vaisseaux_um"), valeur(mat, "anatomie.paroi_vaisseaux_um")
    rr_v = 1.0 - (1.0 - 2.0 * t / D) ** 2
    if not mod.get("deux_populations", True):
        pops = [(1.0, rr)]
    else:
        rr_f = (rr - fv * rr_v) / (1.0 - fv)
        if rr_f <= rr_v:        # bois très léger : les fibres ne peuvent pas être plus minces que les vaisseaux
            rr_f = rr_v
        pops = [(fv, rr_v), (1.0 - fv, rr_f)]
    s = valeur(mat, "anatomie.dispersion_t_sur_l") if mod.get("dispersion_seuils", True) else 0.0
    if s > 0:
        nk = int(valeur(mat, "anatomie.n_classes"))
        if nk == 5:
            x = np.array([-2.85697001, -1.35562618, 0.0, 1.35562618, 2.85697001])
            w = np.array([0.01125741, 0.22207592, 0.53333333, 0.22207592, 0.01125741])
        else:                  # Gauss–Hermite à 3 points
            x = np.array([-math.sqrt(3.0), 0.0, math.sqrt(3.0)])
            w = np.array([1.0 / 6.0, 2.0 / 3.0, 1.0 / 6.0])
        m = np.exp(s * x - 0.5 * s * s)
    else:
        w, m = np.array([1.0]), np.array([1.0])
    poids, rrs, pop = [], [], []
    for ip, (f, r0) in enumerate(pops):
        for wk, mk in zip(w, m):
            poids.append(f * wk)
            rrs.append(min(r0 * mk, 0.95))
            pop.append(ip)
    rrs = np.array(rrs)
    # t/l : forme linéaire (parois très minces) ou géométrie exacte de l'hexagone (v6.5, Gibson & Ashby 1997 :
    # ρr = (2/√3)(t/l)(1 − (t/l)/(2√3)), soit t/l = √3 (1 − √(1 − ρr)))
    tl = (np.sqrt(3.0) * (1.0 - np.sqrt(1.0 - rrs)) if mod.get("geometrie_exacte", False)
          else np.sqrt(3.0) / 2.0 * rrs)
    return {"poids": np.array(poids) / np.sum(poids), "rr": rrs, "tl": tl,
            "pop": np.array(pop, dtype=np.int64), "rr_bois": rr, "rr_vaisseaux": rr_v,
            "rr_fibres": pops[-1][1], "fraction_vaisseaux": fv if len(pops) > 1 or mod.get("diffusion_longitudinale", False) else 0.0}
