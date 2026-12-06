#pragma once
// Module d'Young transverse de la paroi cellulaire Es(T, M) (densif5/materiau/paroi.py). MPa, °C, %.
#include "densif/materiau/parametres.hpp"

namespace densif::materiau {

struct DetailParoi {
  double Es_MPa = NaN, E_matrice_MPa = NaN, E_hemicelluloses_MPa = NaN, E_lignine_MPa = NaN;
};

double module_constituant(double T_C, double M_pct, Constituant c, const Parametres& p);
double halpin_tsai(double E_f, double E_m, double phi, double xi);
double module_matrice(double E_h, double E_l, double f_h, double f_l, Matrice mode);
double module_paroi_en_place(double T_C, double M_pct, const Parametres& p);
DetailParoi module_paroi_constituants(double T_C, double M_pct, const Parametres& p);
// Es selon la loi choisie (modele.json → paroi.loi).
double module_paroi(double T_C, double M_pct, const Parametres& p);

}  // namespace densif::materiau
