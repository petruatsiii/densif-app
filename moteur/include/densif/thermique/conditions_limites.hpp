#pragma once
// Conditions aux limites thermiques d'une face (densif5/thermique/conditions_limites.py).
// Milieu extérieur à T_ext et conductance surfacique U (W/(m² K)) entre ce milieu et la face.
#include <cmath>
#include <limits>

namespace densif::thermique {

struct ConditionLimite {
  enum class Type { contact, convection, adiabatique };
  Type type = Type::adiabatique;
  double T_ext_C = 0.0;
  double parametre = 0.0;  // contact : résistance (m² K/W, 0 = parfait) ; convection : h (W/(m² K))

  static ConditionLimite contact(double T, double R = 0.0) { return {Type::contact, T, R}; }
  static ConditionLimite convection(double T, double h) { return {Type::convection, T, h}; }
  static ConditionLimite adiabatique(double T = 0.0) { return {Type::adiabatique, T, 0.0}; }

  double U_W_m2K() const {
    switch (type) {
      case Type::contact: return parametre <= 0 ? std::numeric_limits<double>::infinity() : 1.0 / parametre;
      case Type::convection: return parametre;
      default: return 0.0;
    }
  }
};

// Conductance (W/(m² K)) entre le milieu extérieur et le centre de la couche de bord (épaisseur h_m, en m).
inline double conductance_bord(const ConditionLimite& cl, double h_m, double k_W_mK) {
  const double U = cl.U_W_m2K();
  if (U == 0.0) return 0.0;
  return 1.0 / (h_m / (2.0 * k_W_mK) + (std::isinf(U) ? 0.0 : 1.0 / U));
}

}  // namespace densif::thermique
