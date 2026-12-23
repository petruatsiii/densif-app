// Portage de densif6/physique/parametres.py (construire, elements) et de resolution/simulation.maillage.
#include "densif6/parametres.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace densif6 {

const std::vector<std::string>& noms_parametres() {
  static const std::vector<std::string> n = {
      "Tg_eau_K", "TgL_K", "kL", "qL", "TgH_K", "kH", "qH", "w_C", "tau_g", "C1", "C2", "Ea_bas", "t_el", "t_eff",
      "E_c", "EL_g", "EH_g", "Tref_star", "s_g", "Em_r_ratio", "xi", "Vc", "xL", "xH", "sig_y100", "Vact_m3", "C_E",
      "n_E", "C_el", "C_pl", "D_dens", "alpha", "rho_s", "n_min", "tau_fix180", "rapport_sec", "Ea_fix", "mu", "kA",
      "kB", "kC", "c0a", "c0b", "c_eau", "Ab1", "Ab2", "Ab3", "Qs0", "Qs_dec", "Dva0", "K_L", "f_T", "mu_g", "n_ferm",
      "rho_v_amb", "T_iso_max", "opt_memoire", "opt_mecano", "opt_fix_sechage", "opt_transport_epaisseur",
      "opt_contacts_elastiques", "opt_recouvrance_mobilite", "lam_ct", "sig0_ct", "R_reseau", "s_fix",
      "opt_C_constant", "opt_collage_total", "opt_densif", "s_eD", "beta_r", "opt_hemi_liees", "rH_ratio",
      "opt_vaisseaux_couche", "opt_ct_memoire", "opt_visco_mem", "opt_caoutchouc_unique", "opt_el_actuelle",
      "opt_diff_transv", "a_retrait", "opt_seuil_eyring", "sig_0", "opt_mousse", "f_rad", "opt_courts",
      "f_latente", "opt_sechage", "opt_fermeture", "opt_migration", "opt_flambement", "opt_charnieres", "f_vitesse",
      "opt_seuil_chaud"};
  return n;
}

bool Options::get(const std::string& cle, bool defaut) const {
  auto it = drapeaux.find(cle);
  return it == drapeaux.end() ? defaut : it->second != 0.0;
}

double valeur(const Constantes& c, const std::string& chemin) {
  auto it = c.find(chemin);
  if (it == c.end()) throw std::out_of_range("Paramètre « " + chemin + " » absent de materiau_v6.json");
  return it->second;
}

bool contient(const Constantes& c, const std::string& chemin) { return c.find(chemin) != c.end(); }

double halpin_tsai(double Ef, double Em, double Vf, double xi) {
  const double eta = (Ef / Em - 1.0) / (Ef / Em + xi);
  return Em * (1.0 + xi * eta * Vf) / (1.0 - eta * Vf);
}

namespace {
struct Chemin {
  P i;
  const char* ch;
  double dec;
};
const Chemin CHEMINS[] = {
    {P_Tg_eau_K, "transition_vitreuse.eau_Tg_C", 273.15}, {P_TgL_K, "transition_vitreuse.lignine_Tg_sec_C", 273.15},
    {P_kL, "transition_vitreuse.lignine_k", 0}, {P_qL, "transition_vitreuse.lignine_q_K", 0},
    {P_TgH_K, "transition_vitreuse.hemicelluloses_Tg_sec_C", 273.15},
    {P_kH, "transition_vitreuse.hemicelluloses_k", 0}, {P_qH, "transition_vitreuse.hemicelluloses_q_K", 0},
    {P_w_C, "paroi.largeur_seuil_C", 0}, {P_tau_g, "mobilite.tau_Tg_s", 0}, {P_C1, "mobilite.C1_WLF", 0},
    {P_C2, "mobilite.C2_WLF_K", 0}, {P_t_el, "mobilite.temps_elastique_s", 0},
    {P_t_eff, "mobilite.temps_effondrement_s", 0}, {P_E_c, "paroi.E_cellulose_MPa", 0},
    {P_EL_g, "paroi.E_lignine_vitreux_MPa", 0}, {P_EH_g, "paroi.E_hemicelluloses_vitreux_MPa", 0},
    {P_Tref_star, "paroi.T_etoile_ref_C", 0}, {P_s_g, "paroi.pente_vitreuse_module_par_C", 0},
    {P_xi, "paroi.halpin_tsai_xi", 0}, {P_Vc, "composition.fraction_volumique_cellulose", 0},
    {P_sig_y100, "paroi.seuil_paroi_MPa", 0}, {P_C_E, "cellules.C_module", 0}, {P_n_E, "cellules.exposant_module", 0},
    {P_C_el, "cellules.C_flambement", 0}, {P_C_pl, "cellules.C_plastique", 0},
    {P_D_dens, "cellules.D_densification", 0}, {P_alpha, "cellules.alpha_compaction", 0},
    {P_rho_s, "cellules.rho_paroi", 0}, {P_n_min, "cellules.exposant_min", 0},
    {P_tau_fix180, "memoire.tau_fixation_vapeur_180C_s", 0}, {P_rapport_sec, "memoire.rapport_sec_vapeur", 0},
    {P_mu, "mecanosorption.mu", 0}, {P_kA, "thermique.conductivite_A", 0}, {P_kB, "thermique.conductivite_B", 0},
    {P_kC, "thermique.conductivite_C", 0}, {P_c0a, "thermique.c0_a", 0}, {P_c0b, "thermique.c0_b", 0},
    {P_c_eau, "thermique.c_eau", 0}, {P_Ab1, "thermique.Ac_b1", 0}, {P_Ab2, "thermique.Ac_b2", 0},
    {P_Ab3, "thermique.Ac_b3", 0}, {P_Qs0, "eau.chaleur_sorption_0_kJ_kg", 0},
    {P_Qs_dec, "eau.chaleur_sorption_decroissance_par_pct", 0}, {P_Dva0, "eau.diffusivite_vapeur_air_273K_m2_s", 0},
    {P_K_L, "eau.permeabilite_longitudinale_m2", 0}, {P_f_T, "eau.facteur_transverse", 0},
    {P_mu_g, "eau.viscosite_gaz_Pa_s", 0}, {P_n_ferm, "eau.exposant_fermeture", 0},
    {P_rho_v_amb, "eau.vapeur_ambiante_kg_m3", 0}, {P_T_iso_max, "eau.isotherme_T_max_C", 0},
};
}  // namespace

Param construire(const Constantes& mat, const Options& mod) {
  Param p(N_PARAM, 0.0);
  for (const auto& c : CHEMINS) p[c.i] = valeur(mat, c.ch) + c.dec;
  const double fm = contient(mat, "paroi.facteur_matrice_en_place") ? valeur(mat, "paroi.facteur_matrice_en_place") : 1.0;
  p[P_EL_g] *= fm;
  p[P_EH_g] *= fm;
  if (mod.get("plastification_commune", false)) {
    // v6.5 : un même facteur f adapte au peuplier étudié la sensibilité publiée de Tg à l'eau des deux constituants
    const double f = valeur(mat, "transition_vitreuse.facteur_eau_en_place");
    p[P_kL] = f * valeur(mat, "transition_vitreuse.lignine_k_publie");
    p[P_kH] = f * valeur(mat, "transition_vitreuse.hemicelluloses_k");
  }
  const double cl = valeur(mat, "composition.lignine"), ch = valeur(mat, "composition.hemicelluloses");
  const double s = cl + ch;
  p[P_xL] = cl / s;
  p[P_xH] = ch / s;
  // module caoutchoutique en place de la matrice : inversion de Halpin–Tsai par dichotomie (échelle logarithmique)
  const double r = valeur(mat, "paroi.rapport_caoutchouc_paroi");
  const double Ec = p[P_E_c], xi = p[P_xi], Vc = p[P_Vc];
  const double Emg = p[P_xL] * p[P_EL_g] + p[P_xH] * p[P_EH_g];
  const double Ewg = halpin_tsai(Ec, Emg, Vc, xi);
  double lo = std::log(1e-3), hi = std::log(Emg);
  for (int k = 0; k < 80; ++k) {
    const double mi = 0.5 * (lo + hi);
    if (halpin_tsai(Ec, std::exp(mi), Vc, xi) < r * Ewg) lo = mi;
    else hi = mi;
  }
  const double Em_r = std::exp(0.5 * (lo + hi));
  p[P_Em_r_ratio] = Em_r / Emg;
  if (mod.get("module_caoutchouc_unique", false) && mod.get("hemicelluloses_ancrees", false)) {
    const double rH = valeur(mat, "paroi.rapport_caoutchouc_hemicelluloses");
    const double rL = (Em_r - rH * p[P_xH] * p[P_EH_g]) / (p[P_xL] * p[P_EL_g]);
    p[P_Em_r_ratio] = std::min(std::max(rL, 1e-4), 1.0);
    p[P_opt_caoutchouc_unique] = 1.0;
  }
  p[P_Vact_m3] = valeur(mat, "paroi.volume_activation_nm3") * 1e-27;
  p[P_Ea_bas] = valeur(mat, "mobilite.Ea_sous_Tg_kJ_mol") * 1e3;
  p[P_Ea_fix] = valeur(mat, "memoire.Ea_fixation_kJ_mol") * 1e3;
  p[P_opt_memoire] = mod.get("fixation", true) ? 1.0 : 0.0;
  p[P_opt_mecano] = mod.get("mecanosorption", true) ? 1.0 : 0.0;
  p[P_opt_fix_sechage] = mod.get("fixation_sechage", true) ? 1.0 : 0.0;
  p[P_opt_transport_epaisseur] = mod.get("transport_vapeur_epaisseur", false) ? 1.0 : 0.0;
  p[P_opt_contacts_elastiques] = valeur(mat, "memoire.fraction_contacts_elastiques");
  p[P_opt_recouvrance_mobilite] = mod.get("recouvrance_mobilite", false) ? 1.0 : 0.0;
  if (mod.get("contact_rugueux", true) || mod.get("contact_memoire", false))
    p[P_lam_ct] = valeur(mat, "contacts.rugosite_paroi_um") / valeur(mat, "contacts.diametre_cellule_um");
  p[P_sig0_ct] = valeur(mat, "contacts.contrainte_adhesion_MPa");
  p[P_opt_collage_total] = mod.get("collage_parois_flambees", false) ? 1.0 : 0.0;
  p[P_s_eD] = mod.get("dispersion_densification", false) ? valeur(mat, "cellules.dispersion_densite_locale") : 0.0;
  p[P_beta_r] = mod.get("transition_large", false) ? valeur(mat, "mobilite.exposant_spectre_relaxation") : 1.0;
  if (mod.get("isotherme_prolongee", false)) p[P_T_iso_max] = std::max(p[P_T_iso_max], 200.0);
  p[P_opt_hemi_liees] = mod.get("hemicelluloses_liees", false) ? 1.0 : 0.0;
  p[P_opt_vaisseaux_couche] = mod.get("vaisseaux_par_couche", false) ? 1.0 : 0.0;
  p[P_opt_ct_memoire] = mod.get("contact_memoire", false) ? 1.0 : 0.0;
  p[P_opt_visco_mem] = mod.get("viscoelasticite_memoire", false) ? 1.0 : 0.0;
  p[P_opt_el_actuelle] = mod.get("elasticite_epaisseur_actuelle", false) ? 1.0 : 0.0;
  p[P_opt_diff_transv] = mod.get("diffusion_transverse", false) ? 1.0 : 0.0;
  if (mod.get("seuil_eyring", false)) {
    p[P_opt_seuil_eyring] = 1.0;
    // σ_0 : le seuil s'annule à la Tg de la lignine sèche (aucune constante ajustée)
    const double TK = p[P_TgL_K];
    p[P_sig_0] = 1.380649e-23 * TK / (valeur(mat, "paroi.volume_activation_nm3") * 1e-27) * 1e-6 *
                 std::log(1.380649e-23 * TK / 6.62607015e-34 * 60.0);
    if (mod.get("seuil_athermique_libre", false)) p[P_sig_0] = valeur(mat, "paroi.seuil_athermique_MPa");
  }
  // effondrement (v6.6) : cellules ouvertes en trois dimensions, σ_el = 0.05 Es ρr², σ_pl = 0.3 σ_ys ρr^1.5
  // (drapeau « effondrement_cellules_ouvertes » : la même option, basculable depuis l'interface)
  if (mod.get("effondrement_cellules_ouvertes", mod.effondrement == "mousse")) {
    p[P_opt_mousse] = 1.0;
    p[P_C_el] = valeur(mat, "cellules.C_flambement_mousse");
    p[P_C_pl] = valeur(mat, "cellules.C_plastique_mousse");
  }
  // v6.7 : interrupteurs de l'étude d'ablation ; ces briques sont en place par défaut
  p[P_f_latente] = mod.get("chaleur_evaporation", true) ? 1.0 : 0.0;
  p[P_opt_sechage] = mod.get("sechage", true) ? 1.0 : 0.0;
  p[P_opt_fermeture] = mod.get("fermeture_vaisseaux", true) ? 1.0 : 0.0;
  p[P_opt_migration] = mod.get("migration_eau", true) ? 1.0 : 0.0;
  p[P_opt_flambement] = mod.get("flambement", true) ? 1.0 : 0.0;
  p[P_opt_charnieres] = mod.get("charnieres", true) ? 1.0 : 0.0;
  p[P_opt_seuil_chaud] = mod.get("seuil_thermique", true) ? 1.0 : 0.0;
  p[P_f_vitesse] = mod.get("sensibilite_vitesse", true) ? 1.0 : 0.1;  // à 0, le calcul implicite n'a plus une seule solution
  p[P_f_rad] = mod.get("diffusion_radiale", false) ? valeur(mat, "eau.facteur_diffusion_radiale") : 1.0;
  p[P_opt_courts] = mod.get("diffusion_temps_courts", false) ? 1.0 : 0.0;
  p[P_a_retrait] = mod.get("retrait", false) ? valeur(mat, "paroi.retrait_radial_par_humidite") : 0.0;
  p[P_rH_ratio] = mod.get("hemicelluloses_ancrees", false) ? valeur(mat, "paroi.rapport_caoutchouc_hemicelluloses") : -1.0;
  if (mod.densification == "additive") p[P_opt_densif] = 0.0;
  else if (mod.densification == "gibson_ashby") p[P_opt_densif] = 1.0;
  else throw std::invalid_argument("densification inconnue : " + mod.densification);
  p[P_opt_C_constant] = mod.get("sensibilite_vitesse_constante", false) ? 1.0 : 0.0;
  p[P_s_fix] = contient(mat, "memoire.dispersion_fixation") ? valeur(mat, "memoire.dispersion_fixation") : 0.0;
  p[P_R_reseau] = mod.get("relaxation_reseau", false) ? valeur(mat, "memoire.rapport_relaxation_reseau") : 0.0;
  return p;
}

Elements elements(const Constantes& mat, const Options& mod, double rho0) {
  const double rs = valeur(mat, "cellules.rho_paroi");
  double rr = rho0 / rs;
  if (mod.get("densite_porteuse", false)) {
    const double rref = valeur(mat, "cellules.rho_reference");
    rr = rref / rs * std::pow(rho0 / rref, valeur(mat, "cellules.exposant_densite_porteuse"));
  }
  const double fv = valeur(mat, "anatomie.fraction_vaisseaux");
  const double D = valeur(mat, "anatomie.diametre_vaisseaux_um"), t = valeur(mat, "anatomie.paroi_vaisseaux_um");
  const double rr_v = 1.0 - std::pow(1.0 - 2.0 * t / D, 2);
  std::vector<std::pair<double, double>> pops;
  if (!mod.get("deux_populations", true)) {
    pops.push_back({1.0, rr});
  } else {
    double rr_f = (rr - fv * rr_v) / (1.0 - fv);
    if (rr_f <= rr_v) rr_f = rr_v;
    pops.push_back({fv, rr_v});
    pops.push_back({1.0 - fv, rr_f});
  }
  const double s = mod.get("dispersion_seuils", true) ? valeur(mat, "anatomie.dispersion_t_sur_l") : 0.0;
  std::vector<double> w, m;
  if (s > 0) {
    const int nk = static_cast<int>(valeur(mat, "anatomie.n_classes"));
    std::vector<double> x;
    if (nk == 5) {
      x = {-2.85697001, -1.35562618, 0.0, 1.35562618, 2.85697001};
      w = {0.01125741, 0.22207592, 0.53333333, 0.22207592, 0.01125741};
    } else {
      x = {-std::sqrt(3.0), 0.0, std::sqrt(3.0)};
      w = {1.0 / 6.0, 2.0 / 3.0, 1.0 / 6.0};
    }
    for (double xk : x) m.push_back(std::exp(s * xk - 0.5 * s * s));
  } else {
    w = {1.0};
    m = {1.0};
  }
  Elements el;
  for (size_t ip = 0; ip < pops.size(); ++ip) {
    for (size_t k = 0; k < w.size(); ++k) {
      el.poids.push_back(pops[ip].first * w[k]);
      el.rr.push_back(std::min(pops[ip].second * m[k], 0.95));
      el.pop.push_back(static_cast<int>(ip));
    }
  }
  // np.sum (sommation par paires : identique à la somme séquentielle pour moins de 9 termes)
  double somme = 0.0;
  for (double v : el.poids) somme += v;
  for (double& v : el.poids) v /= somme;
  // t/l : parois très minces, ou géométrie exacte de l'hexagone (v6.5)
  const bool exacte = mod.get("geometrie_exacte", false);
  for (double v : el.rr)
    el.tl.push_back(exacte ? std::sqrt(3.0) * (1.0 - std::sqrt(1.0 - v)) : std::sqrt(3.0) / 2.0 * v);
  el.rr_bois = rr;
  el.rr_vaisseaux = rr_v;
  el.rr_fibres = pops.back().second;
  el.fraction_vaisseaux = (pops.size() > 1 || mod.get("diffusion_longitudinale", false)) ? fv : 0.0;
  return el;
}

std::vector<double> maillage(double e0_m, int n, const std::string& type) {
  std::vector<double> h(n);
  if (type == "uniforme") {
    std::fill(h.begin(), h.end(), e0_m / n);
    return h;
  }
  const double pi = 3.141592653589793;
  std::vector<double> z(n + 1);
  for (int k = 0; k <= n; ++k) z[k] = 0.5 * e0_m * (1.0 - std::cos(pi * static_cast<double>(k) / n));
  for (int k = 0; k < n; ++k) h[k] = z[k + 1] - z[k];
  return h;
}

}  // namespace densif6
