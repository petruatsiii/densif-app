#pragma once
// Protocoles libres (E12) : densif5/resolution/cycles.py (simuler). Segments : charge (ou recharge), maintien
// (course bloquée), décharge jusqu'à une force, maintien à force constante, sortie. La mise en place précède
// toujours le premier segment. Physique de la charge et du maintien : celle de l'intégrateur.
#include <string>
#include <vector>

#include "densif/materiau/parametres.hpp"
#include "densif/resolution/integrateur.hpp"
#include "densif/resolution/ouverture.hpp"
#include "densif/resolution/protocole.hpp"

namespace densif::resolution {

struct Segment {
  enum class Type { charge, maintien, decharge, maintien_force, sortie };
  Type type = Type::charge;
  double taux = 0.0;               // charge : course visée / e0
  double vitesse_mm_min = -1.0;    // charge : < 0 → vitesse de la pièce
  double duree_s = 0.0;            // maintien, maintien_force
  double force_N = 0.0;            // decharge
  double delai_s = 10.0;           // sortie
};

struct PhotoSegment {
  int segment = 0;
  double t_s = 0.0;
  std::vector<double> T_C, M, eps, h_mm, rho_kg_m3;
};

struct ResultatCycles {
  std::vector<double> t_s, course_mm, ecrasement_mm, sigma_MPa;
  std::vector<int> segment;
  std::vector<PhotoSegment> fin_segments;
  bool a_epaisseur_finale = false;
  double epaisseur_finale_mm = 0.0;
  double e0_mm = 0.0;
  std::vector<double> z0_mm;
};

// Contrôle de la suite de segments (lire_segments) : lève std::invalid_argument avec un message en français.
void verifier_segments(const std::vector<Segment>& segments);

// mise_en_place : phase de mise en place (nom vide si absente) ; contact : condition des plateaux pendant la charge.
ResultatCycles simuler_cycles(const Piece& piece, const Phase& mise_en_place, const thermique::ConditionLimite& contact,
                              const std::vector<Segment>& segments, const materiau::Parametres& p,
                              const OptionsIntegrateur& o, const ConstantesOuverture& k);

}  // namespace densif::resolution
