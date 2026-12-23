# Construction unique : moteur de calcul (moteur6), application Qt Quick (application6), tests.
cmake_minimum_required(VERSION 3.21)
project(densif VERSION 2.2.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

option(DENSIF6_APPLICATION "Construire l'application Qt Quick" ON)
add_subdirectory(moteur6)
if(DENSIF6_APPLICATION)
  add_subdirectory(application6)
endif()
