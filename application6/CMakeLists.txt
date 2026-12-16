# Application Qt Quick densif (v6). Qt 6.8 LTS, liaison dynamique (LGPL). Aucun calcul physique en QML.
cmake_minimum_required(VERSION 3.21)
find_package(Qt6 6.5 REQUIRED COMPONENTS Core Gui Qml Quick QuickControls2 Network Svg)
qt_standard_project_setup(REQUIRES 6.5)

set(DENSIF_SOURCES
  src/chemins.cpp src/chemins.h
  src/conversion.h
  src/donnees.cpp src/donnees.h
  src/sortie_simu.cpp src/sortie_simu.h
  src/simu.cpp src/simu.h
  src/traces.cpp src/traces.h
  src/outils.cpp src/outils.h
  src/suivi.cpp src/suivi.h
  src/recherche.cpp src/recherche.h
  src/exports.cpp src/exports.h
  src/miseajour.cpp src/miseajour.h
  src/verification.cpp src/verification.h
)

file(GLOB_RECURSE DENSIF_QML RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} CONFIGURE_DEPENDS qml/*.qml)
file(GLOB DENSIF_POLICES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} CONFIGURE_DEPENDS ressources/polices/*.otf ressources/polices/*.ttf)
file(GLOB DENSIF_ICONES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} CONFIGURE_DEPENDS ressources/icones/*.svg)
set_source_files_properties(qml/Theme.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)
set_source_files_properties(qml/Etat.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)
set_source_files_properties(qml/Stations.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)

# Bibliothèque partagée par l'exécutable et les tests (Qt Test, Qt Quick Test)
qt_add_library(densif_appli STATIC)
qt_add_qml_module(densif_appli
  URI Densif
  VERSION 1.0
  QML_FILES ${DENSIF_QML}
  SOURCES ${DENSIF_SOURCES}
  RESOURCES ${DENSIF_POLICES} ${DENSIF_ICONES}
)
target_link_libraries(densif_appli PUBLIC densif6 Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2 Qt6::Network Qt6::Svg)
target_include_directories(densif_appli PUBLIC src)
target_compile_definitions(densif_appli PUBLIC
  DENSIF_VERSION="${PROJECT_VERSION}"
  DENSIF_CONTENU_SOURCE="${CMAKE_CURRENT_SOURCE_DIR}/../contenu6")
if(MSVC)
  target_compile_options(densif_appli PRIVATE /W4 /utf-8 /fp:precise)
else()
  target_compile_options(densif_appli PRIVATE -Wall -Wextra -ffp-contract=off)
endif()

qt_add_executable(densif WIN32 MACOSX_BUNDLE src/main.cpp)
if(WIN32)
  target_sources(densif PRIVATE ressources/densif.rc)
endif()
target_link_libraries(densif PRIVATE densif_appli densif_appliplugin)
set_target_properties(densif PROPERTIES
  MACOSX_BUNDLE_GUI_IDENTIFIER be.uclouvain.densif
  MACOSX_BUNDLE_BUNDLE_NAME densif
  MACOSX_BUNDLE_BUNDLE_VERSION ${PROJECT_VERSION}
  MACOSX_BUNDLE_SHORT_VERSION_STRING ${PROJECT_VERSION}
  MACOSX_BUNDLE_ICON_FILE densif.icns)
if(APPLE)
  set(ICNS ${CMAKE_CURRENT_SOURCE_DIR}/ressources/densif.icns)
  if(EXISTS ${ICNS})
    target_sources(densif PRIVATE ${ICNS})
    set_source_files_properties(${ICNS} PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
  endif()
endif()

# Le contenu (contenu6/) à côté de l'exécutable pendant le développement
add_custom_command(TARGET densif POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E echo "contenu : ${CMAKE_CURRENT_SOURCE_DIR}/../contenu6")

# Installation : exécutable + contenu6 (Windows : à côté ; macOS : dans Resources ; Linux : share/densif)
include(GNUInstallDirs)
install(TARGETS densif BUNDLE DESTINATION . RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
if(APPLE)
  install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../contenu6 DESTINATION densif.app/Contents/Resources)
elseif(WIN32)
  install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../contenu6 DESTINATION ${CMAKE_INSTALL_BINDIR})
else()
  install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../contenu6 DESTINATION ${CMAKE_INSTALL_DATADIR}/densif)
  install(FILES ressources/densif.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)
  install(FILES ressources/icones/densif.svg DESTINATION ${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps)
endif()
qt_generate_deploy_qml_app_script(TARGET densif OUTPUT_SCRIPT DEPLOIEMENT NO_UNSUPPORTED_PLATFORM_ERROR)
install(SCRIPT ${DEPLOIEMENT})

option(DENSIF6_TESTS_APPLICATION "Tests de l'application (Qt Test, Qt Quick Test)" ON)
if(DENSIF6_TESTS_APPLICATION)
  find_package(Qt6 COMPONENTS Test QuickTest)
  if(Qt6Test_FOUND AND Qt6QuickTest_FOUND)
    enable_testing()
    qt_add_executable(tests_application tests/tests_application.cpp)
    target_link_libraries(tests_application PRIVATE densif_appli densif_appliplugin Qt6::Test)
    target_compile_definitions(tests_application PRIVATE DENSIF_SOURCE_QML="${CMAKE_CURRENT_SOURCE_DIR}/qml"
                                                         DENSIF_EXECUTABLE="$<TARGET_FILE:densif>")
    add_dependencies(tests_application densif)
    add_test(NAME tests_application COMMAND tests_application)
    set_tests_properties(tests_application PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
    qt_add_executable(tests_qml tests/tests_qml.cpp)
    target_link_libraries(tests_qml PRIVATE densif_appli densif_appliplugin Qt6::QuickTest)
    target_compile_definitions(tests_qml PRIVATE QUICK_TEST_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}/tests/qml")
    add_test(NAME tests_qml COMMAND tests_qml)
    set_tests_properties(tests_qml PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
  endif()
endif()
