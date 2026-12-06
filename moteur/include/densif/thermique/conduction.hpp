#pragma once
// Conduction 1D transitoire en couches matérielles (densif5/thermique/conduction_1d.py).
// Volumes finis, Euler implicite ; couches numérotées du bas (plateau fixe) vers le haut. Épaisseurs en mm.
#include <cstddef>
#include <utility>
#include <vector>

#include "densif/materiau/parametres.hpp"
#include "densif/thermique/conditions_limites.hpp"

namespace densif::thermique {

// Propriétés fixes (tests) : k et capacité volumique rapportée au volume INITIAL.
struct ProprietesConstantes {
  double k_W_mK = 0.0, rho_c_J_m3K = 0.0;
};

struct Plaque {
  std::vector<double> h0_mm, h_mm, M, T_C;
  double rho0 = 0.0;

  static Plaque uniforme(double e0_mm, double rho0, double M_pct, double T0_C, std::size_t n);
  double epaisseur_mm() const;
  std::vector<double> z_mm() const;
  std::vector<double> m0_kg_m2() const;
};

std::vector<double> capacite_J_m2K(const Plaque& pl, const materiau::Parametres* p, const ProprietesConstantes* props);
std::vector<double> conductivite_W_mK(const Plaque& pl, const materiau::Parametres* p,
                                      const ProprietesConstantes* props);
double energie_J_m2(const Plaque& pl, const materiau::Parametres* p, const ProprietesConstantes* props);

// ⚪ (E1) toutes les couches se déforment de la même façon.
void comprimer_uniforme(Plaque& pl, double epaisseur_mm);

// Avance la plaque de dt. Renvoie les flux entrants (W/m²) par le bas et par le haut.
// p ou props (au moins l'un des deux ; props prioritaire, comme dans la référence).
std::pair<double, double> pas_implicite(Plaque& pl, const ConditionLimite& bas, const ConditionLimite& haut,
                                        double dt_s, const materiau::Parametres* p,
                                        const ProprietesConstantes* props = nullptr);

}  // namespace densif::thermique
