#pragma once
// Séchage des couches chaudes, limité par la chaleur (densif5/hydrique/sechage.py, E3b à E4f).
// Unités : T en °C, M en %, pressions en kPa (pression des pores en MPa), dimensions en mm, temps en s.
#include <cstddef>
#include <vector>

#include "densif/materiau/parametres.hpp"

namespace densif::thermique {
struct Plaque;
}

namespace densif::hydrique {

constexpr double P_ATM_KPA = 101.325;
constexpr double T_EBULLITION_C = 100.0;

double p_sat_kPa(double T_C);                   // Antoine (eau)
double M_isotherme(double h, double T_C);       // Hailwood-Horrobin, Simpson (1973), T plafonnée à 100 °C
double M_equilibre_vapeur_atm(double T_C);      // +inf sous 100 °C
double temps_echappement_s(double W_mm, double L_mm, double D_v_m2_s);
double chaleur_latente_J_kg(double T_C);
double facteur_porosite(double eps, double eps_D, double exposant = 2.0);
double activite_eau(double M_pct, double T_C, int iterations = 30);
double rho_vapeur_sat(double T_C);
double conductivite_vapeur(double T_C, double M_pct, double ouvert, double D_vt_m2_s);
double pression_pores_MPa(double T_C, double M_pct, double eps, double eps_D, double biot);

// Évapore dans chaque couche une part de l'eau au-dessus de l'équilibre (cinétique τ, une valeur par couche),
// dans la limite de la chaleur sensible au-dessus de 100 °C. Modifie plaque.M et plaque.T_C.
// Renvoie l'eau évaporée (kg/m²).
double secher(thermique::Plaque& plaque, const materiau::Parametres& p, double dt_s, const std::vector<double>& tau_s);

}  // namespace densif::hydrique
