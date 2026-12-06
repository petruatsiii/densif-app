#pragma once
// Résidus de la calibration sur les courbes (densif5/calibration/courbes.py : _cfg_params, ecarts, ecarts_piece) :
// log10(σ_modèle / σ_mesuré) aux courses retenues, et log10 r(t) des maintiens si la calibration est conjointe.
// Les mesures (courbes, relaxations) sont préparées en Python (données) ; le C++ simule et compare.
#include <functional>
#include <string>
#include <vector>

#include "densif/materiau/parametres.hpp"
#include "densif/resolution/integrateur.hpp"
#include "densif/resolution/ouverture.hpp"
#include "densif/resolution/protocole.hpp"

namespace densif::calibration {

// Modèle complet modifiable par nom de paramètre (CHEMINS de courbes.py).
struct Modele {
  materiau::Parametres p;
  resolution::OptionsIntegrateur o;
  resolution::ReglagesProtocole reglages;
  double poids_maintiens = 0.0;
};

// Même effet que de remplacer la « valeur » au chemin CHEMINS[nom] de la configuration puis de la relire.
// Lève std::invalid_argument pour un nom inconnu ou non porté.
void appliquer(Modele& m, const std::string& nom, double valeur);
const std::vector<std::string>& noms_parametres();

struct DonneesPiece {
  resolution::Piece piece;
  resolution::ConditionsEssai conditions;
  std::vector<double> u_mm;                    // courses de traverse retenues (PieceCourbe.u)
  std::vector<double> eps_mes, sig_mes;        // courbe de charge mesurée
  bool maintien = false;                       // calibration conjointe et pièce avec maintien exploitable
  std::vector<double> grille_maintien_s, r_mes;  // instants et relaxation mesurée σ(t)/σ(fin de charge)
};

// np.interp (bornes : valeurs extrêmes).
double interp(double x, const std::vector<double>& xp, const std::vector<double>& fp);

std::vector<double> ecarts_piece(const DonneesPiece& d, const Modele& m);

// Résidus de toutes les pièces, paramètres x = ln(valeur) (comme courbes.calibrer). n_fils <= 1 : en série.
// Chaque pièce écrit sa propre part : résultat identique en série et en parallèle.
std::vector<double> residus(const std::vector<DonneesPiece>& pieces, const Modele& base,
                            const std::vector<std::string>& noms, const std::vector<double>& x, int n_fils);

// Résidus en plusieurs points d'un coup (jacobien) : toutes les paires (point, pièce) réparties sur les fils.
std::vector<std::vector<double>> residus_lot(const std::vector<DonneesPiece>& pieces, const Modele& base,
                                             const std::vector<std::string>& noms,
                                             const std::vector<std::vector<double>>& X, int n_fils);

// Grille en ε de courbes.grille : un tiers des points entre lo et 0.05 (exclu), le reste de 0.05 à hi.
std::vector<double> grille(double lo, double hi, int n);
// courbes.preparer : courses de traverse aux instants où ε_bois balaie la grille (simulation du modèle de base).
void preparer(std::vector<DonneesPiece>& pieces, const Modele& m, double eps_lo, double eps_hi, int n_instants,
              int n_fils);

struct ResultatCalibration {
  std::vector<double> x;                     // ln(valeurs)
  std::vector<double> incertitude_rel;       // écart-type de ln(valeur)
  std::vector<std::vector<double>> correlations;
  bool covariance_ok = false;
  double rms_log10 = 0.0;
  std::vector<double> residus;
  int iterations = 0, evaluations = 0;
  std::string arret;
};

// courbes.calibrer (avec viscosité : un seul tour) : moindres carrés sur les résidus, x = ln(valeurs) bornés.
ResultatCalibration calibrer(const std::vector<DonneesPiece>& pieces, const Modele& base,
                             const std::vector<std::string>& noms, std::vector<double> x0,
                             const std::vector<double>& bas, const std::vector<double>& haut, int n_fils,
                             int max_evaluations = 0,
                             const std::function<void(int, double)>& avancement = nullptr);

// courbes.evaluer : validation avec le calcul couplé complet (pas de 0.01 s au-delà de 100 mm/min), écarts
// log10(σ_modèle/σ_mesuré) sur la grille de 28 points en ε jusqu'à min(hi, ε_fin − 1e-3, ε_mes fin).
struct EvaluationPiece {
  double rms_log = 0.0, biais_log = 0.0;
  std::vector<double> grille_eps, ecarts;
  std::vector<double> eps_bois, sigma_MPa;   // courbe prévue
};
std::vector<EvaluationPiece> evaluer(const std::vector<DonneesPiece>& pieces, const Modele& m, double eps_lo,
                                     double eps_hi, int n_fils);

// maintien.relaxation_prevue interpolée sur la grille de chaque pièce (vide si la pièce n'a pas de grille).
std::vector<std::vector<double>> relaxations(const std::vector<DonneesPiece>& pieces, const Modele& m, int n_fils);

// ouverture.etat_ouverture_complet : maintien d'au moins maintien_minimal_s, état des couches à l'ouverture.
std::vector<resolution::EtatOuverture> etats_ouverture(const std::vector<DonneesPiece>& pieces, const Modele& m,
                                                       const resolution::ConstantesOuverture& k, int n_fils);

// ouverture.calibrer : λ en forme fermée (calibrer_lambda_complete) ; avec la forme M_plus_Mc, M_c balayé de 0 à 30 %
// (calibrer_M_c). e_apres_mm : épaisseurs mesurées (NaN : pièce sans mesure, ignorée).
struct ResultatLambda {
  double lambda = 0.0, M_c_pct = 0.0;
  int n_pieces = 0;
};
ResultatLambda calibrer_lambda(const std::vector<DonneesPiece>& pieces, const std::vector<resolution::EtatOuverture>& etats,
                               const std::vector<double>& e_apres_mm, const resolution::ConstantesOuverture& k);

}  // namespace densif::calibration
