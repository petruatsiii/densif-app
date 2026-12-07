#pragma once
// Intégrateur couplé thermique – séchage – mécanique d'une pièce (densif5/resolution/integrateur.py,
// simuler_charge). Objet reprenable : pas() avance d'un pas de temps ; simuler() boucle jusqu'à la fin.
#include <array>
#include <string>
#include <vector>

#include "densif/materiau/parametres.hpp"
#include "densif/mecanique/etats_couches.hpp"
#include "densif/resolution/ouverture.hpp"
#include "densif/resolution/protocole.hpp"
#include "densif/thermique/conduction.hpp"

namespace densif::resolution {

// Pièce : conditions initiales utiles à l'intégrateur (Essai de la référence).
struct Piece {
  double e0_mm = 0.0, rho0 = 0.0, M0_pct = 0.0, T_initiale_C = 0.0, W0_mm = 0.0, L0_mm = 0.0, v_mm_min = 0.0;
  double aire0_mm2() const { return L0_mm * W0_mm; }
};

// Choix numériques et physiques de l'intégrateur (projet.json, modele.json, materiau.json, surcharges).
struct OptionsIntegrateur {
  std::size_t n_couches = 60;
  double dt_s = 0.1, dt_maintien_max_s = 2.0;
  double k_N_mm = 0.0;                 // 0 : presse infiniment raide
  bool mode_moyenne = false;           // mode « moyenne » : T et M moyennes pour la mécanique (diagnostic)
  bool sechage = false;                // modele.hydrique == sechage_surface
  bool visqueux = false;               // modele.viscosite == eyring_log
  bool deux_branches = false;          // modele.contacts_elastiques (E4h)
  bool gonflement_initial = false;     // modele.gonflement_paroi == "initiale"
  double C_visc = 0.0;
  double biot = 0.0, retrait_par_pct = 0.0, mecanosorption = 0.0, temps_fixation_s = 0.0, expansion_laterale = 0.0;
  bool E_ms_vitreux = false;           // viscosite.mecanosorption_module == "vitreux"
};

// Temps de calcul cumulé par bloc (s) et compteurs.
struct Chronos {
  enum Bloc { modules = 0, mecanique = 1, thermique = 2, sechage = 3, n_blocs = 4 };
  std::array<double, n_blocs> secondes{};
  long pas = 0, iterations_newton = 0;
};

struct Resultat {
  std::vector<double> t_s, course_mm, course_bois_mm, sigma_MPa;
  std::vector<std::vector<double>> eps_couches, T_couches, M_couches;  // (n_t, N), T et M au début du pas
  std::vector<double> t_maintien_s, sigma_maintien_MPa;
};

// Ouverture simulée du modèle à deux branches (integrateur._ouverture_deux, E5).
struct OuvertureDeux {
  std::vector<double> course_bois_mm, force_N, t_suivi_s, epaisseur_suivi_mm, eps_p_final;
  double epaisseur_finale_mm = 0.0;
};

class Simulation {
 public:
  Simulation(const Piece& piece, std::vector<Phase> phases, const materiau::Parametres& p,
             const OptionsIntegrateur& o);
  bool termine() const { return i_phase_ >= phases_.size(); }
  // Avance d'un pas de temps (rien si la simulation est terminée). Si un pas est commencé (sous_calcul), le termine.
  void pas();
  // Un seul bloc du pas en cours : « modules » (états des couches : modules, seuils), « mecanique » (Newton),
  // « thermique » (conduction, épaisseurs des couches), « sechage ». Un pas = la suite de ces blocs ; les calculs
  // sont exactement ceux de pas(). Renvoie le nom du bloc calculé ("" si la simulation est terminée).
  std::string sous_calcul();
  // Bloc qui sera calculé au prochain sous_calcul() ("" si terminé).
  std::string prochain_bloc() const;
  // true si un pas est commencé et pas encore terminé.
  bool pas_en_cours() const { return bloc_ != Etape::debut; }
  // États des couches (modules, seuils) du dernier bloc « modules » (vide avant le premier).
  const mecanique::EtatsCouches& etats() const { return et_; }
  double dt_pas() const { return dt_; }
  void simuler();
  // Ouverture (après simuler) : modèle à deux branches → simulation de la remontée, du suivi et de la sortie ;
  // sinon recouvrance couche par couche (E11). Seulement avec la viscosité (comme la référence).
  void ouvrir(const ConstantesOuverture& k);
  bool a_ouverture_couches() const { return ouverture_couches_ok_; }
  bool a_ouverture_deux() const { return ouverture_deux_ok_; }
  const OuvertureCouches& ouverture_couches() const { return ouv_couches_; }
  const OuvertureDeux& ouverture_deux() const { return ouv_deux_; }
  const Piece& piece() const { return piece_; }
  const materiau::Parametres& parametres() const { return p_; }

  const Resultat& resultat() const { return res_; }
  const Chronos& chronos() const { return chronos_; }
  const thermique::Plaque& plaque() const { return plaque_; }
  const std::vector<double>& eps() const { return eps_; }
  const std::vector<double>& eps_p() const { return ps_; }
  double sigma() const { return s_prec_; }
  double t() const { return t_; }
  const std::string& phase() const;
  std::vector<double> z0_mm() const;
  // Fraction de porosité ouverte de chaque couche, comme dans le bloc séchage (la vapeur s'échappe par les lumens
  // encore ouverts : τ = τ_v / f) : f = facteur_porosite(ε, ε_D), ε_D = 1 − α ρr.
  std::vector<double> pores_ouverts() const;

 private:
  void avancer_phase();
  enum class Etape { debut, modules, mecanique, thermique, sechage };
  Etape commencer_pas();          // début du pas (temps, course) : première étape à calculer
  void bloc_modules();
  void bloc_mecanique();
  void bloc_thermique();
  void bloc_sechage();
  Etape apres(Etape e) const;

  Etape bloc_ = Etape::debut;     // prochain bloc du pas en cours (debut : aucun pas commencé)
  double dt_ = 0.0, u_ = 0.0;
  mecanique::EtatsCouches et_;
  std::vector<double> T_meca_, M_meca_;

  Piece piece_;
  std::vector<Phase> phases_;
  materiau::Parametres p_;
  OptionsIntegrateur o_;
  std::size_t i_phase_ = 0;
  double t_ = 0.0;
  thermique::Plaque plaque_;
  double rr_ = 0.0, A_ = 0.0, fA_ = 1.0, tau_v_ = 0.0, eD_pores_ = 0.0, E_ms_ = 0.0;
  std::vector<double> eps_, ps_, q_, sw_, s_fix_, pp_prec_, dM_prec_, dM_signe_, M_gonfl_;
  double s_prec_ = 0.0;
  Resultat res_;
  Chronos chronos_;
  bool ouverture_couches_ok_ = false, ouverture_deux_ok_ = false;
  OuvertureCouches ouv_couches_;
  OuvertureDeux ouv_deux_;
};

}  // namespace densif::resolution
