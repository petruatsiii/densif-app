#pragma once
// Calibration par mécanisme et outils de validation (calibration/identification.py, plis.py, identifiabilite.py,
// analyse/intervalles.py, commandes « valider » et « extrapoler » de main.py).
#include <atomic>
#include <functional>
#include <map>
#include <string>
#include <vector>

#include "densif6/evaluation.hpp"

namespace densif6 {

using Journal = std::function<void(const std::string&)>;

// partie : charge, maintien, ouverture, ou ensemble (v6.5 : les trois, chacune à son échelle)
std::vector<double> residus(const std::vector<LigneEvaluation>& lignes, const std::string& partie, const Projet& pr);
int parties_etape(const std::string& partie);

struct ResultatEtape {
  int tour = 0;
  std::string etape;
  std::vector<std::string> noms;
  std::map<std::string, double> params, incertitude_rel;
  std::vector<std::vector<double>> correlation;
  double rms = NAN;
  std::vector<std::string> en_butee;
  int n_pieces = 0, evaluations = 0;
};

struct ResultatCalibration {
  std::map<std::string, double> params;
  std::vector<ResultatEtape> etapes;
};

ResultatEtape calibrer_etape(const std::vector<const Essai*>& essais, const Modele& m, const Projet::Etape& etape,
                             const Journal& j = nullptr, const std::atomic<bool>* annuler = nullptr);
ResultatCalibration calibrer(const std::vector<const Essai*>& essais, const Modele& m, const Journal& j = nullptr,
                             const std::atomic<bool>* annuler = nullptr);

struct Pli {
  std::string nom;
  std::vector<const Essai*> calibration, test;
};
std::vector<Pli> plis_replicats(const std::vector<Essai>& essais, double vitesse = 20.0);
std::vector<const Essai*> autres_vitesses(const std::vector<Essai>& essais, double vitesse = 20.0);

struct ResultatPli {
  std::string nom;
  ResultatCalibration calibration;
  std::vector<LigneEvaluation> lignes;
  Synthese synthese;
};
struct Validation {
  std::vector<ResultatPli> plis;
  std::vector<LigneEvaluation> autres_vitesses;
  Synthese synthese_A, synthese_autres_phases, synthese_autres_vitesses;
  Planchers plancher;
};
Validation validation_croisee(const std::vector<Essai>& essais, const Modele& m, const Journal& j = nullptr,
                              const std::atomic<bool>* annuler = nullptr);

struct TestExtrapolation {
  std::string nom;
  int n_test = 0;
  Synthese synthese;
  std::vector<std::string> en_butee;
};
std::vector<std::string> noms_extrapolation();
// filtre : sous-chaîne du nom des tests à lancer (vide : tous)
std::vector<TestExtrapolation> extrapoler(const std::vector<Essai>& essais, const Modele& m,
                                          const std::string& filtre = "", const Journal& j = nullptr,
                                          const std::atomic<bool>* annuler = nullptr);

struct Identifiabilite {
  std::vector<std::string> noms;
  std::map<std::string, std::map<std::string, double>> sensibilite;  // bloc → constante → S
  std::vector<std::vector<double>> correlation;
  std::vector<double> incertitude_rel;
  double conditionnement = NAN;
};
Identifiabilite identifiabilite(const std::vector<const Essai*>& essais, const Modele& m,
                                const std::vector<std::string>& noms, double pas = 0.02, const Journal& j = nullptr,
                                const std::atomic<bool>* annuler = nullptr);

// Sensibilité locale : variation des grandeurs de synthèse pour ±pas relatif sur chaque constante.
struct Sensibilite {
  std::string nom;
  double valeur = 0;
  Synthese moins, plus;
};
std::vector<Sensibilite> sensibilite(const std::vector<const Essai*>& essais, const Modele& m,
                                     const std::vector<std::string>& noms, double pas = 0.1,
                                     const Journal& j = nullptr, const std::atomic<bool>* annuler = nullptr);

// Plage d'épaisseur (analyse/intervalles.py)
struct Couverture {
  int n = 0;
  double dans_plage = NAN, dans_2_plages = NAN;
};
struct Intervalles {
  double demi_largeur = 0.25, ecart_median = NAN, ecart_rms = NAN;
  int n = 0, n_pieces = 0;
  std::map<std::string, Couverture> couverture;  // phase_A, autres_planches, autres_vitesses
};
Intervalles intervalles(const Validation& v, const Projet& pr);

}  // namespace densif6
