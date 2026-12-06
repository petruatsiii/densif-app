cmake_minimum_required(VERSION 3.18)
project(densif_core VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
# Pas de -ffast-math : les résultats doivent rester comparables au moteur Python de référence.

add_library(densif STATIC
  src/version.cpp
  src/numerique/tridiagonal.cpp
  src/numerique/levenberg_marquardt.cpp
  src/materiau/tg.cpp
  src/materiau/paroi.cpp
  src/materiau/proprietes_thermiques.cpp
  src/materiau/solide_cellulaire.cpp
  src/thermique/conduction.cpp
  src/thermique/analytique.cpp
  src/hydrique/sechage.cpp
  src/mecanique/etats_couches.cpp
  src/mecanique/couches_serie.cpp
  src/mecanique/viscosite.cpp
  src/resolution/protocole.cpp
  src/resolution/integrateur.cpp
  src/resolution/ouverture.cpp
  src/resolution/cycles.cpp
  src/calibration/residus.cpp
)
target_include_directories(densif PUBLIC include)
find_package(Threads REQUIRED)
target_link_libraries(densif PUBLIC Threads::Threads)
target_compile_definitions(densif PRIVATE DENSIF_VERSION="${PROJECT_VERSION}")
set_target_properties(densif PROPERTIES POSITION_INDEPENDENT_CODE ON)
if(MSVC)
  target_compile_options(densif PRIVATE /W4 /fp:precise)
else()
  # -ffp-contract=off : pas de fusion multiplication-addition (FMA, active par défaut sur Apple Silicon) ;
  # l'ordre et l'arrondi des opérations restent ceux de numpy, sur toutes les machines.
  target_compile_options(densif PRIVATE -Wall -Wextra -ffp-contract=off)
endif()

option(DENSIF_PYTHON "Construire le module Python densif_core" ON)
if(DENSIF_PYTHON)
  find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
  find_package(pybind11 CONFIG REQUIRED)
  # Extension compilée densif_core._noyau ; le paquet densif_core (python/densif_core) la réexporte et ajoute
  # l'orchestration en Python (validation croisée : plis, assemblage, statistiques sur les mesures).
  pybind11_add_module(_noyau bindings/module.cpp bindings/configuration.cpp)
  target_link_libraries(_noyau PRIVATE densif)
  if(NOT MSVC)
    target_compile_options(_noyau PRIVATE -ffp-contract=off)
  endif()
  install(TARGETS _noyau DESTINATION densif_core)
endif()

option(DENSIF_TESTS "Construire les tests C++" OFF)
if(DENSIF_TESTS)
  # Outil de test maison (tests_cpp/verif.hpp) : aucune dépendance à télécharger.
  enable_testing()
  add_executable(tests_moteur tests_cpp/main.cpp tests_cpp/test_tridiagonal.cpp tests_cpp/test_version.cpp
    tests_cpp/test_materiau.cpp tests_cpp/test_thermique.cpp tests_cpp/test_sechage.cpp
    tests_cpp/test_levenberg_marquardt.cpp)
  target_include_directories(tests_moteur PRIVATE tests_cpp)
  target_link_libraries(tests_moteur PRIVATE densif)
  add_test(NAME tests_moteur COMMAND tests_moteur)
endif()
