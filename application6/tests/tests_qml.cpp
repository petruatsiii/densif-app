// Tests Qt Quick : chaque écran et chaque station s'ouvrent, sans erreur, avec du contenu.
#include <QCoreApplication>
#include <QQmlEngine>
#include <QStandardPaths>
#include <QtQuickTest>

#include "chemins.h"

class Preparation : public QObject {
  Q_OBJECT
 public slots:
  void applicationAvailable() {
    QStandardPaths::setTestModeEnabled(true);
    QCoreApplication::setOrganizationName(QStringLiteral("densif-tests"));
    QCoreApplication::setApplicationName(QStringLiteral("densif-tests"));
    Chemins::forcerContenu(QStringLiteral(DENSIF_CONTENU_SOURCE));
  }
  void qmlEngineAvailable(QQmlEngine*) {}
};

QUICK_TEST_MAIN_WITH_SETUP(densif_qml, Preparation)
#include "tests_qml.moc"
