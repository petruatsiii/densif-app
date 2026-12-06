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
)
target_include_directories(densif PUBLIC include)
target_compile_definitions(densif PRIVATE DENSIF_VERSION="${PROJECT_VERSION}")
set_target_properties(densif PROPERTIES POSITION_INDEPENDENT_CODE ON)
if(MSVC)
  target_compile_options(densif PRIVATE /W4 /fp:precise)
else()
  target_compile_options(densif PRIVATE -Wall -Wextra)
endif()

option(DENSIF_PYTHON "Construire le module Python densif_core" ON)
if(DENSIF_PYTHON)
  find_package(Python REQUIRED COMPONENTS Interpreter Development.Module)
  find_package(pybind11 CONFIG REQUIRED)
  pybind11_add_module(densif_core bindings/module.cpp)
  target_link_libraries(densif_core PRIVATE densif)
  install(TARGETS densif_core DESTINATION .)
endif()

option(DENSIF_TESTS "Construire les tests C++" OFF)
if(DENSIF_TESTS)
  # Outil de test maison (tests_cpp/verif.hpp) : aucune dépendance à télécharger.
  enable_testing()
  add_executable(tests_moteur tests_cpp/main.cpp tests_cpp/test_tridiagonal.cpp tests_cpp/test_version.cpp)
  target_include_directories(tests_moteur PRIVATE tests_cpp)
  target_link_libraries(tests_moteur PRIVATE densif)
  add_test(NAME tests_moteur COMMAND tests_moteur)
endif()
