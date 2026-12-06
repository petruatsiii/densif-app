#pragma once
// Paramètres de test : valeurs de reference_python/config/materiau_peuplier.json (calibration E14) et modele.json.
#include "densif/materiau/parametres.hpp"

inline densif::materiau::Parametres parametres_test() {
  using namespace densif::materiau;
  Parametres p;
  p.Tg_eau_C = -137.0;
  p.tg[0] = {205.0, 10.0, 585.0};
  p.tg[1] = {180.0, 13.0, 355.0};
  p.partage[0] = 0.5;
  p.partage[1] = 2.0;
  p.gt_Tg_sec_C = 200.0;
  p.gt_k = 2.373;
  p.f_cellulose = 0.45 / 0.9;
  p.f_hemicelluloses = 0.2 / 0.9;
  p.f_lignine = 0.25 / 0.9;
  p.loi_paroi = LoiParoi::en_place;
  p.en_place = {9255.492324, 1.0, 10.0, -0.009008, -100.0, 235.0, 8.959352, 585.0, 0.031647, 5.0};
  p.cond_A = 0.01864;
  p.cond_B = 0.1941;
  p.cond_C = 0.004064;
  p.c0_a = 0.1031;
  p.c0_b = 0.003867;
  p.c_eau = 4.18;
  p.Ac_b1 = -0.06191;
  p.Ac_b2 = 0.000236;
  p.Ac_b3 = -0.000133;
  p.C_module = 1.5;
  p.C_flambement = 0.143;
  p.C_plastique = 0.5;
  p.deformation_ecoulement_paroi = 0.03;
  p.kappa = 0.030652;
  p.rho_paroi = 1500.0;
  p.alpha_densification = 1.038733;
  p.diffusivite_vapeur_m2_s = 1e-5;
  return p;
}
