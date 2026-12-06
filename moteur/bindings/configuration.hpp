#pragma once
#include <pybind11/pybind11.h>

#include "densif/materiau/parametres.hpp"

namespace densif::bindings {
// Construit les paramètres typés depuis les dictionnaires de configuration de la référence (densif5.configuration :
// config["materiau"], config["modele"]) et les surcharges de calibration (params, comme dans densif5).
materiau::Parametres parametres_depuis_config(const pybind11::dict& mat, const pybind11::dict& modele,
                                              const pybind11::object& params);
}
