#pragma once
#include <pybind11/pybind11.h>

#include "densif/materiau/parametres.hpp"
#include "densif/resolution/integrateur.hpp"
#include "densif/resolution/protocole.hpp"

namespace densif::bindings {
// Construit les paramètres typés depuis les dictionnaires de configuration de la référence (densif5.configuration :
// config["materiau"], config["modele"]) et les surcharges de calibration (params, comme dans densif5).
materiau::Parametres parametres_depuis_config(const pybind11::dict& mat, const pybind11::dict& modele,
                                              const pybind11::object& params);

// Réglages du protocole (projet["protocole"], materiau["contact"]) et conditions de l'essai (objet Essai).
resolution::ReglagesProtocole reglages_protocole(const pybind11::dict& projet, const pybind11::dict& mat);
resolution::ConditionsEssai conditions_essai(const pybind11::object& essai);
resolution::Piece piece(const pybind11::object& essai);
// Constantes de l'ouverture (calibration/ouverture.constantes, reglage_humidite, protocole).
resolution::ConstantesOuverture constantes_ouverture(const pybind11::dict& config);

// Paramètre de calibration lu dans materiau.json au chemin courbes.CHEMINS[nom].
struct InfoParametre {
  bool present = false;
  double valeur = 0.0, bas = 0.0, haut = 0.0;  // plage_litterature
  bool plage = false, fige = false;            // fige : étiquette « MES » ou "fige": true
};
InfoParametre info_parametre(const pybind11::dict& mat, const std::string& nom);
// Options de resolution/integrateur.simuler_charge (n, dt : None → projet.json ; mode : "couches" ou "moyenne").
resolution::OptionsIntegrateur options_integrateur(const pybind11::dict& config, const pybind11::object& params,
                                                   const std::string& mode, const pybind11::object& n,
                                                   const pybind11::object& dt, const pybind11::object& essai);
}
