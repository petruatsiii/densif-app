#pragma once
// Transitions vitreuses (densif5/materiau/tg.py). Températures en °C, humidité du bois M en %.
#include "densif/materiau/parametres.hpp"

namespace densif::materiau {

constexpr double K0 = 273.15;

// Kwei (1984) : Tg (°C) d'un polymère plastifié par l'eau, fraction massique d'eau w (bornée à [0, 0.6]).
double kwei(double w_eau, double Tg_sec_C, double Tg_eau_C, double k, double q);
double gordon_taylor(double w_eau, double Tg_sec_C, double Tg_eau_C, double k);
double fraction_eau(double M_pct);
// Tg (°C) du constituant à l'humidité du bois M (%) selon la loi choisie (modele.json → tg).
double Tg(double M_pct, Constituant c, const Parametres& p);
// T* = T − Tg(M).
double T_reduite(double T_C, double M_pct, Constituant c, const Parametres& p);

}  // namespace densif::materiau
