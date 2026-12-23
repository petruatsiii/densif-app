#pragma once
// Lecture des fichiers du contenu (contenu6/config/*.json, contenu6/donnees/essais.json + courbes.bin).
#include <string>
#include <vector>

#include "densif6/essai.hpp"
#include "densif6/json.hpp"
#include "densif6/simulation.hpp"

namespace densif6 {

// Une constante de materiau_v6.json avec ses métadonnées (pour l'interface : statut, source, raison, plage).
struct InfoConstante {
  std::string chemin, unite, etiquette, source, raison, remarque;
  std::string inactive;  // non vide : sans effet avec les options par défaut (et pourquoi)
  double valeur = 0;
  bool a_plage = false, fige = false;
  double plage_min = 0, plage_max = 0;
  Json brut;  // l'entrée complète
};

struct Configuration {
  Json projet, materiau, modele;
  std::vector<InfoConstante> constantes;  // ordre du fichier
  Modele modele_calcul;                   // constantes, options, projet, paramètres prêts
};

// dossier : contenu6/config (projet.json, materiau_v6.json, modele.json). Lève std::runtime_error.
Configuration charger_configuration(const std::string& dossier);
// Construit le modèle depuis les trois documents (après modification éventuelle par l'interface).
Modele modele_depuis(const Json& projet, const Json& materiau, const Json& modele);
Projet projet_depuis(const Json& projet);
std::vector<InfoConstante> constantes_depuis(const Json& materiau);

struct BaseEssais {
  std::string version_reference;
  std::vector<Essai> essais;
  const Essai* trouver(const std::string& code) const;
};
// dossier : contenu6/donnees (essais.json, courbes.bin).
BaseEssais charger_essais(const std::string& dossier);
Essai essai_depuis(const Json& j, const std::vector<double>& courbes);  // courbes vide : sans les tableaux

// Protocole libre (liste de segments au format de config/exemple_simulation.json).
std::vector<Segment> segments_depuis(const Json& j);
Json segments_vers_json(const std::vector<Segment>& segs);

}  // namespace densif6
