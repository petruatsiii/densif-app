#pragma once
// Propriétés thermiques du bois (densif5/materiau/proprietes_thermiques.py ; Wood Handbook 2010, éq. 4-15 à 4-18).
// Unités SI : W/(m K), J/(kg K), m2/s ; rho0 en kg/m3, M en %, T en °C.
#include "densif/materiau/parametres.hpp"

namespace densif::materiau {

double conductivite(double rho0, double M_pct, const Parametres& p);
double chaleur_massique(double T_C, double M_pct, const Parametres& p);
double diffusivite(double rho0, double M_pct, double T_C, const Parametres& p);

}  // namespace densif::materiau
