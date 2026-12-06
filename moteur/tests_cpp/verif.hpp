#pragma once
// Outil de test minimal (sans dépendance) : TEST(groupe, nom) { ... } et macros VERIF_*.
#include <cmath>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

namespace verif {
struct Cas {
  std::string nom;
  std::function<void()> f;
};
inline std::vector<Cas>& registre() {
  static std::vector<Cas> r;
  return r;
}
inline int& echecs() {
  static int n = 0;
  return n;
}
struct Inscription {
  Inscription(const std::string& n, std::function<void()> f) { registre().push_back({n, std::move(f)}); }
};
inline void echec(const char* fichier, int ligne, const std::string& msg) {
  ++echecs();
  std::cerr << "  ÉCHEC " << fichier << ":" << ligne << " : " << msg << "\n";
}
}  // namespace verif

#define TEST(G, N)                                                              \
  static void G##_##N();                                                        \
  static verif::Inscription inscription_##G##_##N(#G "." #N, G##_##N);          \
  static void G##_##N()

#define VERIF(c) \
  do { if (!(c)) verif::echec(__FILE__, __LINE__, #c); } while (0)
#define VERIF_EGAL(a, b) \
  do { if (!((a) == (b))) verif::echec(__FILE__, __LINE__, #a " == " #b); } while (0)
#define VERIF_PROCHE(a, b, tol)                                                              \
  do {                                                                                       \
    const double va_ = (a), vb_ = (b);                                                       \
    if (!(std::fabs(va_ - vb_) <= (tol)))                                                    \
      verif::echec(__FILE__, __LINE__, #a " ≈ " #b " : " + std::to_string(va_) + " / " + std::to_string(vb_)); \
  } while (0)
#define VERIF_LEVE(expr, Type)                                       \
  do {                                                               \
    bool leve_ = false;                                              \
    try { expr; } catch (const Type&) { leve_ = true; }              \
    if (!leve_) verif::echec(__FILE__, __LINE__, #expr " doit lever " #Type); \
  } while (0)
