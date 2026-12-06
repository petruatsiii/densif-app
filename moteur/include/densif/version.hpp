#pragma once
#include <string>

namespace densif {
// Version du moteur C++ (définie dans moteur/CMakeLists.txt).
std::string version();
// Version du modèle physique reproduit (référence Python, densif5.VERSION).
std::string version_modele();
}  // namespace densif
