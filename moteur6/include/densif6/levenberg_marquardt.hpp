#pragma once
// Levenberg-Marquardt borné, pour les moindres carrés de la calibration (≤ quelques dizaines de paramètres).
// Mise à l'échelle par les normes des colonnes du jacobien (comme MINPACK et x_scale="jac" de scipy), amortissement
// de Nielsen, pas projeté sur les bornes. Jacobien par différences finies avant (pas relatif √ε, comme
// scipy « 2-point »), évalué par lots : l'appelant calcule les n points d'un jacobien en parallèle.
#include <functional>
#include <string>
#include <vector>

namespace densif6::lm {

using Point = std::vector<double>;
// Évalue les résidus en chacun des points du lot.
using EvaluateurLot = std::function<std::vector<std::vector<double>>(const std::vector<Point>&)>;
// Avancement : (évaluations, coût = ½ Σ r²).
using Avancement = std::function<void(int, double)>;

struct OptionsLM {
  int max_evaluations = 0;  // 0 : 100 × (n + 1), comme scipy
  double ftol = 1e-8, xtol = 1e-8, gtol = 1e-8;
  double pas_relatif = 1.4901161193847656e-08;  // √ε machine
  bool jacobien_hors_compte = false;  // comme scipy least_squares : max_nfev ne compte pas le jacobien
};

struct ResultatLM {
  Point x;
  std::vector<double> residus;
  std::vector<std::vector<double>> jacobien;  // (m, n) au point final
  double cout = 0.0;
  int iterations = 0, evaluations = 0, evaluations_jacobien = 0;
  std::string arret;
};

ResultatLM levenberg_marquardt(const EvaluateurLot& f, Point x0, const Point& bas, const Point& haut,
                               const OptionsLM& options = {}, const Avancement& avancement = nullptr);

// (JᵀJ)⁻¹ par Cholesky ; renvoie false si la matrice n'est pas définie positive.
bool inverse_JtJ(const std::vector<std::vector<double>>& J, std::vector<std::vector<double>>& inverse);

}  // namespace densif6::lm
