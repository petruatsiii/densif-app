#pragma once
// Étude d'ablation (analyse/ablation.py, v6.7), niveau 1 : retirer UNE brique du modèle, garder tout le reste et les
// mêmes constantes, et comparer aux essais. Les briques viennent du contenu (contenu6/parcours/ablation.json).
#include <atomic>
#include <map>
#include <string>
#include <vector>

#include "densif6/evaluation.hpp"
#include "densif6/json.hpp"

namespace densif6 {

struct Brique {
  std::string cle, nom, remplacement;
  int station = 0;
  std::map<std::string, double> valeurs, facteurs;  // constantes imposées ; constantes multipliées
  std::map<std::string, double> options;            // drapeaux de modele.json
  double mise_en_place_s = -1;                      // durée de la pose imposée (< 0 : inchangée)
};
std::vector<Brique> briques_depuis(const Json& liste);
// Copie du modèle sans la brique ; n_couches > 0 : maillage imposé (20 dans l'étude).
Modele sans_brique(const Modele& m, const Brique& b, int n_couches = 0);

struct LigneAblation {
  std::string cle;
  Synthese synthese;
  std::vector<std::string> instables;  // pièces dont la contrainte perd plus de 20 % d'un pas à l'autre en charge
  std::string erreur;                  // non vide : variante incalculable
};
// Première ligne : le modèle complet (clé « reference »).
std::vector<LigneAblation> ablation(const Modele& m, const std::vector<const Essai*>& essais,
                                    const std::vector<Brique>& briques, int n_couches = 20,
                                    const Avancement& av = nullptr, const std::atomic<bool>* annuler = nullptr);

}  // namespace densif6
