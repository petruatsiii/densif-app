#pragma once
// Résidus de la calibration sur les courbes (densif5/calibration/courbes.py : _cfg_params, ecarts, ecarts_piece) :
// log10(σ_modèle / σ_mesuré) aux courses retenues, et log10 r(t) des maintiens si la calibration est conjointe.
// Les mesures (courbes, relaxations) sont préparées en Python (données) ; le C++ simule et compare.
#include <string>
#include <vector>

#include "densif/materiau/parametres.hpp"
#include "densif/resolution/integrateur.hpp"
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

}  // namespace densif::calibration
