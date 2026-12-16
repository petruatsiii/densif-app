// densif — application de bureau du modèle v6 de densification du peuplier (Qt Quick, moteur C++ densif6).
#include <QCommandLineParser>
#include <QDir>
#include <QFontDatabase>
#include <QGuiApplication>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include <QQuickWindow>
#include <QTimer>

#include <cstdio>
#include <memory>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif

#include "chemins.h"
#include "donnees.h"
#include "verification.h"

int main(int argc, char* argv[]) {
  // --verifier et --non-regression n'ouvrent pas de fenêtre : application sans interface graphique (ni écran, ni
  // greffon de plateforme nécessaire, par exemple dans l'intégration continue ou sur un serveur).
  bool ligneDeCommande = false;
  for (int i = 1; i < argc; ++i) {
    const QByteArray a(argv[i]);
    if (a == "--verifier" || a == "--non-regression" || a == "--help" || a == "-h" || a == "--version" || a == "-v")
      ligneDeCommande = true;
  }
  std::unique_ptr<QCoreApplication> application(ligneDeCommande ? new QCoreApplication(argc, argv)
                                                                 : new QGuiApplication(argc, argv));
  QCoreApplication& app = *application;
  QCoreApplication::setOrganizationName(QStringLiteral("densif"));
  QCoreApplication::setApplicationName(QStringLiteral("densif"));
  QCoreApplication::setApplicationVersion(QStringLiteral(DENSIF_VERSION));
  if (!ligneDeCommande)
    QGuiApplication::setWindowIcon(QIcon(QStringLiteral(":/qt/qml/Densif/ressources/icones/densif.svg")));

  QCommandLineParser args;
  args.setApplicationDescription(QStringLiteral("Modèle 1D de densification thermo-hydro-mécanique du peuplier"));
  args.addHelpOption();
  args.addVersionOption();
  QCommandLineOption verifier(QStringLiteral("verifier"), QStringLiteral("Vérifie le contenu et le moteur, puis quitte."));
  QCommandLineOption nonRegression(QStringLiteral("non-regression"),
                                   QStringLiteral("Compare le moteur aux sorties de référence du Python, puis quitte."));
  QCommandLineOption contenu(QStringLiteral("contenu"), QStringLiteral("Dossier contenu6 à utiliser."),
                             QStringLiteral("dossier"));
  QCommandLineOption capture(QStringLiteral("capture"),
                             QStringLiteral("Ouvre un écran, enregistre une image de la fenêtre et quitte (écran:fichier.png)."),
                             QStringLiteral("ecran:fichier"));
  QCommandLineOption sombre(QStringLiteral("sombre"), QStringLiteral("Thème sombre (avec --capture)."));
  QCommandLineOption taille(QStringLiteral("taille"), QStringLiteral("Taille de la fenêtre (avec --capture)."),
                            QStringLiteral("LxH"));
  args.addOptions({verifier, nonRegression, contenu, capture, sombre, taille});
  args.process(app);
  if (args.isSet(contenu)) Chemins::forcerContenu(QDir(args.value(contenu)).absolutePath());

#ifdef Q_OS_WIN
  // Application fenêtrée : en ligne de commande, les messages vont à la console qui l'a lancée.
  // (seulement si la sortie n'est pas déjà redirigée vers un fichier ou un tube)
  const HANDLE sortie = GetStdHandle(STD_OUTPUT_HANDLE);
  const bool redirigee = sortie && sortie != INVALID_HANDLE_VALUE && GetFileType(sortie) != FILE_TYPE_UNKNOWN;
  if ((args.isSet(verifier) || args.isSet(nonRegression)) && !redirigee && AttachConsole(ATTACH_PARENT_PROCESS)) {
    freopen("CONOUT$", "w", stdout);
    freopen("CONOUT$", "w", stderr);
  }
#endif
  if (args.isSet(verifier)) return Verification::verifier(stdout);
  if (args.isSet(nonRegression)) return Verification::nonRegression(stdout);

  for (const QString& f : QDir(QStringLiteral(":/qt/qml/Densif/ressources/polices")).entryList())
    QFontDatabase::addApplicationFont(QStringLiteral(":/qt/qml/Densif/ressources/polices/") + f);
  QFont police(QStringLiteral("Inter"));
  police.setPixelSize(14);
  police.setHintingPreference(QFont::PreferNoHinting);
  QGuiApplication::setFont(police);
  QQuickStyle::setStyle(QStringLiteral("Basic"));

  QQmlApplicationEngine engine;
  QVariantMap demarrage;
  if (args.isSet(capture)) {
    const QString c = args.value(capture);
    demarrage["capture"] = c.section(':', 0, 0);
    demarrage["fichier"] = c.section(':', 1);
    demarrage["sombre"] = args.isSet(sombre);
    const QString t = args.value(taille);
    demarrage["largeur"] = t.isEmpty() ? 1440 : t.section('x', 0, 0).toInt();
    demarrage["hauteur"] = t.isEmpty() ? 900 : t.section('x', 1, 1).toInt();
  }
  engine.setInitialProperties({{QStringLiteral("demarrage"), demarrage}});
  QObject::connect(&engine, &QQmlApplicationEngine::objectCreationFailed, &app, []() { QCoreApplication::exit(1); },
                   Qt::QueuedConnection);
  engine.loadFromModule("Densif", "Main");
  return app.exec();
}
