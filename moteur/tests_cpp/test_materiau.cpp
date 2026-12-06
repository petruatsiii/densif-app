// Cas limites des lois matériau (repris de reference_python/tests/test_physique_materiau.py et test_elastique_paroi.py).
#include <cmath>

#include "densif/materiau/paroi.hpp"
#include "densif/materiau/proprietes_thermiques.hpp"
#include "densif/materiau/solide_cellulaire.hpp"
#include "densif/materiau/tg.hpp"
#include "parametres_test.hpp"
#include "verif.hpp"

using namespace densif::materiau;

TEST(Materiau, TgBoisSec) {
  const auto p = parametres_test();
  VERIF_PROCHE(Tg(0.0, Constituant::lignine, p), 205.0, 1e-12);
  VERIF_PROCHE(Tg(0.0, Constituant::hemicelluloses, p), 180.0, 1e-12);
}

TEST(Materiau, TgDecroitAvecHumidite) {
  const auto p = parametres_test();
  for (auto c : {Constituant::lignine, Constituant::hemicelluloses})
    for (int i = 0; i < 49; ++i) VERIF(Tg(25.0 * (i + 1) / 49.0, c, p) < Tg(25.0 * i / 49.0, c, p));
  VERIF(Tg(15.0, Constituant::hemicelluloses, p) < Tg(15.0, Constituant::lignine, p));
}

TEST(Materiau, KweiSansQEgaleGordonTaylor) {
  for (int i = 0; i <= 6; ++i) {
    const double w = 0.05 * i;
    VERIF_PROCHE(kwei(w, 200, -137, 2.0, 0.0), gordon_taylor(w, 200, -137, 2.0), 1e-12);
  }
  // Fraction d'eau bornée à 0.6
  VERIF_PROCHE(kwei(0.9, 200, -137, 2.0, 100.0), kwei(0.6, 200, -137, 2.0, 100.0), 0.0);
}

TEST(Materiau, TReduiteSigne) {
  const auto p = parametres_test();
  VERIF(T_reduite(170.0, 20.0, Constituant::lignine, p) > 0);
  VERIF(T_reduite(20.0, 9.0, Constituant::lignine, p) < 0);
}

TEST(Materiau, ProprietesThermiques) {
  const auto p = parametres_test();
  const double a = diffusivite(370.0, 10.0, 60.0, p);
  VERIF(0.8e-7 < a && a < 2.5e-7);
  VERIF(conductivite(450, 10, p) > conductivite(350, 10, p));
  VERIF(conductivite(400, 20, p) > conductivite(400, 5, p));
  VERIF_PROCHE(conductivite(400, 40, p), conductivite(400, 25, p), 0.0);  // M bornée à 25 %
}

TEST(Materiau, ParoiEnPlaceRamollit) {
  auto p = parametres_test();
  // Es décroît avec T et avec M (plastification), vitreux ~ Es_v à T* = T*_ref
  VERIF(module_paroi(170.0, 10.0, p) < module_paroi(100.0, 10.0, p));
  VERIF(module_paroi(150.0, 15.0, p) < module_paroi(150.0, 5.0, p));
  p.en_place.s_r = 0.0;
  const double Tg_ = kwei(fraction_eau(10.0), 235.0, -137.0, 8.959352, 585.0);
  VERIF_PROCHE(module_paroi(Tg_ - 100.0, 10.0, p), 9255.492324, 1e-8);
  // Plancher caoutchoutique (r < 1) : jamais en dessous de r × module à Tg
  p.en_place.r = 0.2;
  const double Er = 0.2 * 9255.492324 * std::exp(-0.009008 * 100.0);
  VERIF(module_paroi(Tg_ + 200.0, 10.0, p) >= Er * (1 - 1e-12));
}

TEST(Materiau, HalpinTsaiEtMatrice) {
  VERIF_PROCHE(halpin_tsai(1000.0, 1000.0, 0.4, 2.0), 1000.0, 1e-9);  // même module : inchangé
  VERIF_PROCHE(module_matrice(100.0, 100.0, 0.2, 0.25, Matrice::reuss), 100.0, 1e-12);
  VERIF(module_matrice(10.0, 1000.0, 0.5, 0.5, Matrice::reuss) < module_matrice(10.0, 1000.0, 0.5, 0.5, Matrice::voigt));
}

TEST(Materiau, SolideCellulaire) {
  auto p = parametres_test();
  VERIF_PROCHE(module_elastique(1000.0, 0.25, p), 1.5 * 1000.0 * std::pow(0.25, 3), 1e-12);
  // Rapport σ_c / E* du flambement indépendant de Es : C_el / C_E ≈ 0.095
  VERIF_PROCHE(rapport_contrainte_module(0.25, p, Effondrement::flambement), 0.143 / 1.5, 1e-12);
  VERIF_PROCHE(contrainte_effondrement(1000.0, 0.25, p, Effondrement::proportionnel),
               0.030652 * module_elastique(1000.0, 0.25, p), 1e-12);
  const double el = contrainte_effondrement(1000.0, 0.25, p, Effondrement::flambement);
  const double pl = contrainte_effondrement(1000.0, 0.25, p, Effondrement::plastique);
  VERIF_PROCHE(contrainte_effondrement(1000.0, 0.25, p, Effondrement::minimum), std::min(el, pl), 0.0);
  // Exposant de densité : n = 3 redonne Gibson-Ashby, quelle que soit la référence
  p.exposant_densite_actif = true;
  p.exposant_densite = 3.0;
  p.rho_rel_reference = 0.245;
  VERIF_PROCHE(module_elastique(1000.0, 0.3, p), 1.5 * 1000.0 * std::pow(0.3, 3), 1e-9);
}
