#pragma once
// État mécanique de toutes les couches à un instant (densif5/mecanique/couches_serie.py EtatsCouches, et
// loi_couche.py etats_couches). Contraintes en MPa (compression > 0), déformations nominales, épaisseurs en mm.
// Un vecteur vide représente l'absence de la grandeur (None dans la référence).
#include <vector>

#include "densif/materiau/parametres.hpp"

namespace densif::mecanique {

using materiau::LoiDensification;

struct EtatsCouches {
  std::vector<double> E, sc, eD;
  double m = 1.0, D = 2.3, delta = 0.2, rho_rel = 0.25, alpha = 1.4, dispersion = 0.0;
  LoiDensification loi = LoiDensification::gibson_ashby;
  double beta = 0.0, eps_t = 0.02;
  std::vector<double> b_dens;        // E4f : amplitude du contact des parois (vide : σc/D)
  double pic = 0.0, l_bande_mm = 0.0;
  std::vector<double> ep_voisin;     // E4f : ε_p moyenne du voisinage (pas précédent)
  double fermeture_lumens = 0.0;     // E4h
  std::vector<double> p_pores, p_pores_prec;  // E4f : surpression de vapeur piégée (MPa)
  std::vector<double> d_ms, d_libre;          // E6 : mécanosorption et déformation libre du pas
  std::vector<double> E_r;                    // E14 : module des parois effondrées (vide : E)

  std::size_t n() const { return E.size(); }
};

// Moyenne de x sur une épaisseur ℓ autour de chaque couche (noyau gaussien tronqué, E4f). Renvoie x si ℓ <= 0,
// si h est vide ou s'il y a moins de deux couches ; *modifie indique si la moyenne a été appliquée.
std::vector<double> moyenne_non_locale(const std::vector<double>& x, const std::vector<double>& h_mm, double l_mm,
                                       bool* modifie = nullptr);

// loi_couche.etats_couches : T et M par couche (M peut avoir une seule valeur), h_mm (seuil non local, vide sinon),
// M_gonflement (vide : humidité actuelle).
EtatsCouches etats_couches(const std::vector<double>& T_C, const std::vector<double>& M_pct, double rho_rel,
                           const materiau::Parametres& p, const std::vector<double>& h_mm = {},
                           const std::vector<double>& M_gonflement = {});

// densification.py
double eps_D(double rho_rel, const materiau::Parametres& p);
double eps_1(double rho_rel, const materiau::Parametres& p);
double facteur_densification(double eps, double rho_rel, const materiau::Parametres& p);

}  // namespace densif::mecanique
