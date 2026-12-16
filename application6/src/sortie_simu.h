#pragma once
// Résultat complet d'une Simu (gardé en C++ ; l'interface en lit des morceaux).
#include <QString>

#include <memory>
#include <string>
#include <vector>

#include "densif6/evaluation.hpp"
#include "densif6/simulation.hpp"

struct SortieSimu {
  std::shared_ptr<const densif6::Modele> modele;
  densif6::Essai essai;
  std::shared_ptr<densif6::Resultat> r;
  densif6::Resultat::Ouverture ouverture;
  densif6::LigneEvaluation ligne;
  densif6::Chronos chronos;
  std::vector<densif6::Etat> etats;
  bool standard = true, evalue = false, annule = false;
  std::string erreur;
  double duree_s = 0;

  struct Grandeur {
    QString nom, titre, unite, domaine;  // domaine : chaleur, eau, bois, meca, memoire
  };
  // Grandeurs par couche lisibles dans un instantané (unités de l'affichage : °C, %, MPa, kg/m³, mm, s)
  static const std::vector<Grandeur>& grandeurs();
  static std::vector<double> valeurs(const densif6::Etat& e, const QString& nom);
};
