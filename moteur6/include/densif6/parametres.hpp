#pragma once
// Paramètres du noyau : un tableau de doubles indexé comme physique/parametres.py (NOMS), et les populations de
// cellules d'une pièce (elements). Les valeurs viennent de config/materiau_v6.json (Constantes) et de
// config/modele.json (Options), passés ici déjà lus (le moteur ne lit pas de JSON).
#include <map>
#include <string>
#include <vector>

namespace densif6 {

enum P : int {
  P_Tg_eau_K, P_TgL_K, P_kL, P_qL, P_TgH_K, P_kH, P_qH, P_w_C,
  P_tau_g, P_C1, P_C2, P_Ea_bas, P_t_el, P_t_eff,
  P_E_c, P_EL_g, P_EH_g, P_Tref_star, P_s_g, P_Em_r_ratio, P_xi, P_Vc, P_xL, P_xH, P_sig_y100, P_Vact_m3,
  P_C_E, P_n_E, P_C_el, P_C_pl, P_D_dens, P_alpha, P_rho_s, P_n_min,
  P_tau_fix180, P_rapport_sec, P_Ea_fix,
  P_mu,
  P_kA, P_kB, P_kC, P_c0a, P_c0b, P_c_eau, P_Ab1, P_Ab2, P_Ab3,
  P_Qs0, P_Qs_dec, P_Dva0, P_K_L, P_f_T, P_mu_g, P_n_ferm, P_rho_v_amb, P_T_iso_max,
  P_opt_memoire, P_opt_mecano, P_opt_fix_sechage, P_opt_transport_epaisseur, P_opt_contacts_elastiques,
  P_opt_recouvrance_mobilite, P_lam_ct, P_sig0_ct, P_R_reseau, P_s_fix, P_opt_C_constant, P_opt_collage_total,
  P_opt_densif, P_s_eD, P_beta_r, P_opt_hemi_liees, P_rH_ratio, P_opt_vaisseaux_couche, P_opt_ct_memoire,
  // v6.5 (audit de cohérence)
  P_opt_visco_mem, P_opt_caoutchouc_unique, P_opt_el_actuelle, P_opt_diff_transv, P_a_retrait, P_opt_seuil_eyring,
  P_sig_0,
  // v6.6 (extrapolation)
  P_opt_mousse, P_f_rad, P_opt_courts,
  // v6.7 : briques que l'étude d'ablation retire une à une (toutes en place par défaut)
  P_f_latente, P_opt_sechage, P_opt_fermeture, P_opt_migration, P_opt_flambement, P_opt_charnieres, P_f_vitesse,
  P_opt_seuil_chaud,
  N_PARAM
};

const std::vector<std::string>& noms_parametres();

using Param = std::vector<double>;

// Constantes du matériau : chemin « bloc.nom » → valeur (ex. « paroi.seuil_paroi_MPa »).
using Constantes = std::map<std::string, double>;

// Options de modele.json. Booléens en 0/1 ; « densification » et « effondrement » sont des chaînes.
struct Options {
  std::map<std::string, double> drapeaux;
  std::string densification = "additive";      // additive | gibson_ashby
  std::string effondrement = "nid_abeilles";   // nid_abeilles (v6.0–6.5) | mousse (cellules ouvertes, v6.6)
  bool get(const std::string& cle, bool defaut) const;
};

double valeur(const Constantes& c, const std::string& chemin);  // lève std::out_of_range si absente
bool contient(const Constantes& c, const std::string& chemin);

double halpin_tsai(double Ef, double Em, double Vf, double xi);

// Tableau des paramètres (comme parametres.construire).
Param construire(const Constantes& mat, const Options& mod);

// Populations et classes de cellules d'une pièce de masse volumique anhydre rho0 (comme parametres.elements).
struct Elements {
  std::vector<double> poids, rr, tl;
  std::vector<int> pop;
  double rr_bois = 0, rr_vaisseaux = 0, rr_fibres = 0, fraction_vaisseaux = 0;
};
Elements elements(const Constantes& mat, const Options& mod, double rho0);

// Épaisseurs initiales des couches (m) : « tchebychev » ou « uniforme » (simulation.maillage).
std::vector<double> maillage(double e0_m, int n, const std::string& type = "tchebychev");

}  // namespace densif6
