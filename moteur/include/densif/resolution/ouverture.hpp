#pragma once
// Ouverture de la presse (E5, E9–E13) : recouvrance prévue après la charge et le maintien.
//  - densif5/calibration/ouverture.py : etat_ouverture_complet, parts, _g_contact, ouverture_complete ;
//  - densif5/mecanique/recouvrance.py et resolution/integrateur.ouverture_couches : recouvrance couche par couche.
// La simulation mécanique de l'ouverture à deux branches (_ouverture_deux) est dans Simulation::ouvrir.
#include <string>
#include <utility>
#include <vector>

#include "densif/materiau/parametres.hpp"

namespace densif::resolution {

struct ConstantesOuverture {
  double lambda = materiau::NaN;   // solide_cellulaire.recouvrance_contacts
  double phi = 0.62, tau = 6.9, beta = 0.72, p = 1.4, q = 1.0, contact_log = 1.0;
  std::string forme_humidite = "aucune";  // aucune, M, M_plus_Mc
  double M_c_pct = 0.0, M_ref_pct = 10.0;
  double F_suivi_N = 200.0, t_suivi_s = 60.0, t_sortie_s = 10.0, maintien_minimal_s = 1.0;
  double T_ambiante_C = 20.0, h_air_ambiant_W_m2K = 10.0;
};

// État à l'ouverture (fin du maintien) : écrasement du bois, relaxation r = σ_ouv / σ_max, couches.
struct EtatOuverture {
  double u_bois_mm = 0.0, r_ouv = 1.0, sigma_ouv_MPa = 0.0, sigma_max_MPa = 0.0;
  std::vector<double> h0_mm, eps_couches, M_couches, T_couches;  // vides : pas d'état des couches
};

double kww(double t, double tau, double beta);
double poids_humidite(double M, const ConstantesOuverture& k);
double facteur_humidite(const EtatOuverture& e, const ConstantesOuverture& k);
double g_contact(double aire0_mm2, const EtatOuverture& e, const ConstantesOuverture& k);
// (part instantanée, part différée) de la recouvrance (mm).
std::pair<double, double> parts(double aire0_mm2, const EtatOuverture& e, const ConstantesOuverture& k, double lam);

struct CourbesOuverture {
  std::vector<double> remontee_delta_mm, remontee_F_N, suivi_t_s, suivi_delta_mm;
  double R_mm = 0.0, instantane_mm = 0.0, differe_suivi_mm = 0.0, epaisseur_fin_suivi_mm = 0.0,
         epaisseur_apres_mm = 0.0;
};
CourbesOuverture ouverture_complete(double e0_mm, double aire0_mm2, const EtatOuverture& e,
                                    const ConstantesOuverture& k, double lam);

struct OuvertureCouches {
  std::vector<double> recouvrance_couches_mm, recouvrance_instantanee_couches_mm, eps_couches_apres,
      h_couches_apres_mm, rho_couches_apres_kg_m3, M_couches_ouverture, eps_couches_ouverture;
  double epaisseur_apres_mm = 0.0;
};
OuvertureCouches ouverture_couches(double rho0, double aire0_mm2, const std::vector<double>& h0_mm,
                                   const std::vector<double>& eps, const std::vector<double>& M, double s_max,
                                   double s_ouv, const ConstantesOuverture& k);

}  // namespace densif::resolution
