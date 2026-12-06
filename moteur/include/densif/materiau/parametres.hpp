#pragma once
// Paramètres matériau typés, construits en Python depuis config/materiau_peuplier.json et config/modele.json
// (bindings/configuration.cpp reproduit la lecture de densif5 : valeurs, surcharges de calibration, choix des lois).
// Aucun analyseur JSON en C++. Une valeur absente du fichier vaut NaN (elle n'est lue que si la loi choisie s'en sert).
#include <cmath>
#include <limits>

namespace densif::materiau {

constexpr double NaN = std::numeric_limits<double>::quiet_NaN();

enum class Constituant { lignine = 0, hemicelluloses = 1 };
enum class LoiTg { kwei, gordon_taylor_v4 };
enum class EauConstituants { bois, partage };
enum class LoiParoi { en_place, constituants };
enum class Matrice { reuss, voigt };
enum class Effondrement { proportionnel, flambement, plastique, minimum };
enum class LoiDensification { gibson_ashby, additive };

struct Kwei {
  double Tg_sec_C = NaN, k = NaN, q = NaN;
};

// Loi « en_place » (densif5/materiau/paroi.py, module_paroi_en_place), surcharges de calibration déjà appliquées.
struct ParoiEnPlace {
  double Es_v_MPa = NaN;   // module vitreux de référence
  double r = NaN;          // plancher caoutchoutique / module à Tg (r >= 1 : pas de plancher)
  double w_C = NaN;        // largeur de la sigmoïde du plancher
  double s = NaN;          // pente vitreuse d ln Es / dT* (négative)
  double T_star_ref_C = NaN;
  double Tg_sec_C = NaN, k = NaN, q = NaN;  // Kwei de la transition retenue (lignine en place par défaut)
  double s_r = 0.0;        // pente supplémentaire au-dessus de Tg (E4b)
  double largeur_transition_C = 5.0;
  bool s_calibree = false; // pente vitreuse issue de ramollissement_vitreux_par_C (surcharge « s_v » possible)
};

struct Parametres {
  // Transitions vitreuses (tg.py)
  double Tg_eau_C = NaN;
  Kwei tg[2];
  LoiTg loi_tg[2] = {LoiTg::kwei, LoiTg::kwei};
  EauConstituants eau = EauConstituants::bois;
  double partage[2] = {NaN, NaN};
  double gt_Tg_sec_C = NaN, gt_k = NaN;  // Gordon-Taylor v4

  // Paroi « constituants » (paroi.py) ; fractions volumiques normalisées
  double f_cellulose = NaN, f_hemicelluloses = NaN, f_lignine = NaN;
  double E_sec_MPa[2] = {NaN, NaN}, E_caoutchouc_MPa[2] = {NaN, NaN}, M_ref_pct[2] = {NaN, NaN};
  double T_ref_C = NaN, pente_vitreuse_par_C = NaN, largeur_transition_C = NaN;
  double E_cellulose_transverse_MPa = NaN, halpin_tsai_xi = NaN;
  LoiParoi loi_paroi = LoiParoi::constituants;
  Matrice matrice = Matrice::reuss;
  ParoiEnPlace en_place;

  // Propriétés thermiques (proprietes_thermiques.py, Wood Handbook 2010)
  double cond_A = NaN, cond_B = NaN, cond_C = NaN;
  double c0_a = NaN, c0_b = NaN, c_eau = NaN, Ac_b1 = NaN, Ac_b2 = NaN, Ac_b3 = NaN;

  // Solide cellulaire (mecanique/elastique.py, effondrement.py)
  double C_module = NaN, C_flambement = NaN, C_plastique = NaN, deformation_ecoulement_paroi = NaN, kappa = NaN;
  bool exposant_densite_actif = false;
  double exposant_densite = 3.0, rho_rel_reference = NaN;
  Effondrement effondrement = Effondrement::flambement;
  double rho_paroi = NaN, alpha_densification = NaN;

  // Loi de couche et couches en série (mecanique/loi_couche.py etats_couches, couches_serie.py, densification.py)
  double D_densification = NaN, dispersion_effondrement = NaN, exposant_densification = NaN;
  double dispersion_densite = 0.0;
  double beta_effondrement = 0.0, eps_t_effondrement = 0.02, pic_effondrement = 0.0, longueur_bande_mm = 0.0;
  double fermeture_lumens = 0.0, exposant_contact_paroi = 1.0, M_saturation_parois_pct = NaN;
  double chi_D = 0.0;                       // ramollissement_densification (surcharge « chi_D »)
  double psi = 1.0;                         // fraction_ramollissement_instantane
  double psi_r = 1.0;                       // fraction_transition_instantanee (surcharge « psi_r »)
  bool s_E_present = false, s_rE_present = false;
  double s_E = NaN, s_rE = NaN;             // pentes propres au module élastique (E14), surcharges « s_E », « s_rE »
  bool module_effondre_elastique = true;    // paroi_en_place.module_effondre == "elastique"
  LoiDensification loi_densification = LoiDensification::gibson_ashby;
  bool gonflement_paroi = false;

  // Hydrique (hydrique/sechage.py)
  double diffusivite_vapeur_m2_s = NaN;
  double diffusivite_vapeur_transverse_m2_s = 0.0;
  double coefficient_biot = 0.0;
};

}  // namespace densif::materiau
