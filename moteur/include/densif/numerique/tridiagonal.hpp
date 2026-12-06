#pragma once
#include <cstddef>
#include <vector>

namespace densif::numerique {

// Résout A x = d, A tridiagonale de taille n : sous-diagonale a (a[0] inutilisé), diagonale b, sur-diagonale c
// (c[n-1] inutilisé). Algorithme de Thomas, sans pivot : valable pour les matrices à diagonale dominante (cas des
// schémas implicites de conduction et de diffusion du modèle). Lève std::invalid_argument si les tailles sont
// incohérentes et std::runtime_error si un pivot est nul.
std::vector<double> resoudre_tridiagonal(const std::vector<double>& a, const std::vector<double>& b,
                                         const std::vector<double>& c, const std::vector<double>& d);

// Variante sans allocation : écrit la solution dans x (taille n) et utilise w (taille n) comme mémoire de travail.
void resoudre_tridiagonal(const double* a, const double* b, const double* c, const double* d, double* x, double* w,
                          std::size_t n);

}  // namespace densif::numerique
