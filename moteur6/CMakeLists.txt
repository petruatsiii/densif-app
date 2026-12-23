# Moteur de calcul du modèle v6 (C++17, sans Qt). Bibliothèque densif6 ; module Python densif6_core facultatif
# (seulement pour les tests de croisement avec reference_python_v6) ; tests C++ (DENSIF6_TESTS).
cmake_minimum_required(VERSION 3.21)
if(NOT DEFINED PROJECT_NAME)
  project(densif6 VERSION 2.0.0 LANGUAGES CXX)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(densif6 STATIC
  src/json.cpp
  src/parametres.cpp
  src/physique.cpp
  src/essai.cpp
  src/config.cpp
  src/simulation.cpp
  src/evaluation.cpp
  src/levenberg_marquardt.cpp
  src/calibration.cpp
  src/ablation.cpp
)
target_include_directories(densif6 PUBLIC include)
find_package(Threads REQUIRED)
target_link_libraries(densif6 PUBLIC Threads::Threads)
set_target_properties(densif6 PROPERTIES POSITION_INDEPENDENT_CODE ON)
# Pas de -ffast-math. -ffp-contract=off : pas de fusion multiplication-addition (FMA, active par défaut sur
# Apple Silicon) ; l'ordre et l'arrondi des opérations restent ceux du Python de référence, sur toutes les machines.
if(MSVC)
  target_compile_options(densif6 PRIVATE /W4 /fp:precise /utf-8)
  target_compile_options(densif6 INTERFACE /utf-8)
else()
  target_compile_options(densif6 PRIVATE -Wall -Wextra -ffp-contract=off)
endif()

option(DENSIF6_PYTHON "Construire le module Python densif6_core (tests de croisement)" OFF)
if(DENSIF6_PYTHON)
  find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
  find_package(pybind11 CONFIG REQUIRED)
  pybind11_add_module(densif6_core liaison/module.cpp)
  target_link_libraries(densif6_core PRIVATE densif6)
  if(NOT MSVC)
    target_compile_options(densif6_core PRIVATE -ffp-contract=off)
  endif()
  install(TARGETS densif6_core DESTINATION .)
endif()

option(DENSIF6_TESTS "Construire les tests C++ du moteur" OFF)
if(DENSIF6_TESTS)
  enable_testing()
  add_executable(tests_moteur6 tests/main.cpp tests/test_json.cpp tests/test_moteur.cpp tests/test_lm.cpp)
  target_include_directories(tests_moteur6 PRIVATE tests)
  target_link_libraries(tests_moteur6 PRIVATE densif6)
  target_compile_definitions(tests_moteur6 PRIVATE DENSIF6_CONTENU="${CMAKE_CURRENT_SOURCE_DIR}/../contenu6")
  add_test(NAME tests_moteur6 COMMAND tests_moteur6)
endif()
