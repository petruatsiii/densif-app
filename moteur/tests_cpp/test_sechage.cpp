// Séchage limité par la chaleur (densif5/hydrique/sechage.py) : cas limites et bilan d'énergie.
#include <cmath>
#include <vector>

#include "densif/hydrique/sechage.hpp"
#include "densif/thermique/conduction.hpp"
#include "parametres_test.hpp"
#include "verif.hpp"

using namespace densif;

TEST(Sechage, PressionSaturante) {
  VERIF(std::fabs(hydrique::p_sat_kPa(100.0) - 101.325) < 1.0);  // Antoine, plage haute : 101.89 kPa
  VERIF(hydrique::p_sat_kPa(130.0) > hydrique::p_sat_kPa(110.0));
  VERIF(std::isinf(hydrique::M_equilibre_vapeur_atm(90.0)));
  VERIF(hydrique::M_equilibre_vapeur_atm(170.0) < hydrique::M_equilibre_vapeur_atm(130.0));
}

TEST(Sechage, ActiviteInverseIsotherme) {
  for (double h : {0.2, 0.5, 0.8}) {
    const double M = hydrique::M_isotherme(h, 60.0);
    VERIF(std::fabs(hydrique::activite_eau(M, 60.0) - h) < 1e-8);
  }
  VERIF_PROCHE(hydrique::activite_eau(40.0, 60.0), 1.0, 0.0);  // au-delà de la saturation des parois
}

TEST(Sechage, RienSous100C) {
  const auto p = parametres_test();
  auto pl = thermique::Plaque::uniforme(20.0, 370.0, 12.0, 95.0, 10);
  VERIF_PROCHE(hydrique::secher(pl, p, 0.1, std::vector<double>(10, 50.0)), 0.0, 0.0);
  for (double M : pl.M) VERIF_PROCHE(M, 12.0, 0.0);
}

TEST(Sechage, ChaleurLatenteEtLimite) {
  const auto p = parametres_test();
  auto pl = thermique::Plaque::uniforme(20.0, 370.0, 12.0, 150.0, 10);
  const auto C0 = thermique::capacite_J_m2K(pl, &p, nullptr);
  const double eau = hydrique::secher(pl, p, 1e6, std::vector<double>(10, 0.0));  // τ = 0 : séchage immédiat
  VERIF(eau > 0);
  // Énergie : la chaleur sensible perdue = chaleur latente de l'eau évaporée (à T initiale) ; T >= 100 °C
  const double L = hydrique::chaleur_latente_J_kg(150.0);
  VERIF(std::fabs(C0[0] * (150.0 - pl.T_C[0]) - (eau / 10.0) * L) / (eau / 10.0 * L) < 1e-12);
  for (double T : pl.T_C) VERIF(T >= 100.0 - 1e-9);
  VERIF(pl.M[0] < 12.0);
}

TEST(Sechage, FacteurPorosite) {
  VERIF_PROCHE(hydrique::facteur_porosite(0.0, 0.6), 1.0, 0.0);
  VERIF_PROCHE(hydrique::facteur_porosite(0.3, 0.6), 0.25, 1e-15);
  VERIF_PROCHE(hydrique::facteur_porosite(0.7, 0.6), 1e-6, 0.0);
  VERIF_PROCHE(hydrique::pression_pores_MPa(150.0, 12.0, 0.3, 0.6, 0.0), 0.0, 0.0);
}
