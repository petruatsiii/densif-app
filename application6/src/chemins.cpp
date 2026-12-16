#include "chemins.h"

#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QStandardPaths>
#include <QVersionNumber>

namespace {
QString force;
}

namespace Chemins {

void forcerContenu(const QString& dossier) { force = dossier; }

QString utilisateur() {
  QString d = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
  if (d.isEmpty()) d = QDir::home().filePath(".densif");
  QDir().mkpath(d);
  return d;
}

bool contenuComplet(const QString& dossier) {
  const QDir d(dossier);
  for (const char* f : {"version.json", "config/projet.json", "config/materiau_v6.json", "config/modele.json",
                        "donnees/essais.json", "donnees/courbes.bin", "parcours/document.json"})
    if (!QFileInfo::exists(d.filePath(QString::fromLatin1(f)))) return false;
  return true;
}

QString contenuLivre() {
  const QDir app(QCoreApplication::applicationDirPath());
  const QStringList candidats = {app.filePath("contenu6"), app.filePath("../Resources/contenu6"),
                                 app.filePath("../share/densif/contenu6"), app.filePath("../contenu6"),
                                 QStringLiteral(DENSIF_CONTENU_SOURCE)};
  for (const QString& c : candidats)
    if (contenuComplet(c)) return QDir(c).canonicalPath();
  return {};
}

QString contenuUtilisateur() { return QDir(utilisateur()).filePath("contenu6"); }

QVersionNumber versionContenu(const QString& dossier) {
  QFile f(QDir(dossier).filePath("version.json"));
  if (!f.open(QIODevice::ReadOnly)) return {};
  QString v = QJsonDocument::fromJson(f.readAll()).object().value("contenu").toString();
  return QVersionNumber::fromString(v.replace('-', '.'));
}

QString contenu() {
  if (!force.isEmpty()) return force;
  const QString u = contenuUtilisateur();
  const QString l = contenuLivre();
  // Le contenu mis à jour n'est pris que s'il est complet et plus récent que celui de l'application
  // (une nouvelle version de l'application apporte son propre contenu).
  if (contenuComplet(u) && (l.isEmpty() || versionContenu(u) > versionContenu(l))) return u;
  return l;
}

}  // namespace Chemins
