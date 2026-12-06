#pragma once
// Protocole d'un essai : suite de phases (densif5/resolution/protocole.py). t = 0 au début de la compression.
#include <string>
#include <vector>

#include "densif/thermique/conditions_limites.hpp"

namespace densif::resolution {

struct Phase {
  std::string nom;  // mise_en_place, charge, maintien
  double t_debut_s = 0.0, duree_s = 0.0;
  thermique::ConditionLimite bas, haut;
  double course_debut_mm = 0.0, course_fin_mm = 0.0;

  double t_fin_s() const { return t_debut_s + duree_s; }
  double course(double t_s) const;
};

// Réglages du protocole (projet.json → protocole, materiau.json → contact), lus par les bindings.
struct ReglagesProtocole {
  double resistance_contact_m2K_W = 0.0;
  bool contact_pose_convection = false;   // protocole.h_contact_pose_W_m2K présent
  double h_contact_pose_W_m2K = 0.0;
  bool contact_pose_resistance = false;   // materiau.contact.resistance_pose_m2K_W présent (prioritaire)
  double resistance_pose_m2K_W = 0.0;
  double h_air_W_m2K = 20.0;
  double mise_en_place_s = 0.0;
};

// Conditions de l'essai utiles au protocole.
struct ConditionsEssai {
  double T_plateaux_C = 0.0, v_mm_min = 0.0, t_maintien_min = 0.0, e0_mm = 0.0;
  double taux_compression = 0.60;
};

std::vector<Phase> phases(const ConditionsEssai& e, const ReglagesProtocole& r, bool avec_maintien = true);

}  // namespace densif::resolution
