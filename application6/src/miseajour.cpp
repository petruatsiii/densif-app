#include "miseajour.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QDirIterator>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QProcess>
#include <QQmlEngine>
#include <QUrl>
#include <QVersionNumber>
#include <QtEndian>

#include "chemins.h"
#include "densif6/config.hpp"
#include "donnees.h"

namespace {
const char* const DEPOT = "petruatsiii/densif-app";
const char* const MANIFESTE = "MANIFESTE_CONTENU.json";

QString local(const QString& url) {
  const QUrl u(url);
  return u.isLocalFile() ? u.toLocalFile() : url;
}

bool copierDossier(const QString& de, const QString& vers) {
  QDir().mkpath(vers);
  QDirIterator it(de, QDir::Files | QDir::NoDotAndDotDot, QDirIterator::Subdirectories);
  while (it.hasNext()) {
    const QString f = it.next();
    const QString rel = QDir(de).relativeFilePath(f);
    const QString cible = QDir(vers).filePath(rel);
    QDir().mkpath(QFileInfo(cible).absolutePath());
    QFile::remove(cible);
    if (!QFile::copy(f, cible)) return false;
  }
  return true;
}

QVersionNumber version(QString v) {
  if (v.startsWith('v')) v.remove(0, 1);
  return QVersionNumber::fromString(v.replace('-', '.'));
}
}  // namespace

MiseAJour* MiseAJour::create(QQmlEngine*, QJSEngine*) {
  static MiseAJour* m = new MiseAJour();
  QJSEngine::setObjectOwnership(m, QJSEngine::CppOwnership);
  return m;
}

MiseAJour::MiseAJour(QObject* parent) : QObject(parent) {
  etat_ = QStringLiteral("pas encore vérifié");
}

bool MiseAJour::contenuUtilisateur() const {
  return Donnees::instance()->dossierContenu() == Chemins::contenuUtilisateur();
}

bool MiseAJour::retourPossible() const {
  return Chemins::contenuComplet(QDir(Chemins::utilisateur()).filePath("contenu6.avant_maj"));
}

void MiseAJour::verifierApplication() {
  if (!reseau_) reseau_ = new QNetworkAccessManager(this);
  etat_ = QStringLiteral("vérification…");
  emit applicationChange();
  QNetworkRequest req(QUrl(QStringLiteral("https://api.github.com/repos/%1/releases/latest").arg(DEPOT)));
  req.setRawHeader("Accept", "application/vnd.github+json");
  req.setHeader(QNetworkRequest::UserAgentHeader, QStringLiteral("densif/") + DENSIF_VERSION);
  req.setTransferTimeout(15000);
  QNetworkReply* r = reseau_->get(req);
  connect(r, &QNetworkReply::finished, this, [this, r]() {
    r->deleteLater();
    if (r->error() != QNetworkReply::NoError) {
      const int code = r->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
      etat_ = code == 404 ? QStringLiteral("aucune version publiée pour l'instant")
                          : QStringLiteral("vérification impossible (%1)").arg(r->errorString());
      emit applicationChange();
      return;
    }
    const QJsonObject o = QJsonDocument::fromJson(r->readAll()).object();
    derniere_ = o.value("tag_name").toString();
    page_ = o.value("html_url").toString();
    installateur_.clear();
#if defined(Q_OS_WIN)
    const QString ext = QStringLiteral(".exe");
#elif defined(Q_OS_MACOS)
    const QString ext = QStringLiteral(".dmg");
#else
    const QString ext = QStringLiteral(".AppImage");
#endif
    for (const QJsonValue& a : o.value("assets").toArray())
      if (a.toObject().value("name").toString().endsWith(ext))
        installateur_ = a.toObject().value("browser_download_url").toString();
    nouvelle_ = version(derniere_) > version(QStringLiteral(DENSIF_VERSION));
    etat_ = nouvelle_ ? QStringLiteral("nouvelle version disponible : %1").arg(derniere_)
                      : QStringLiteral("à jour (dernière version publiée : %1)").arg(derniere_);
    emit applicationChange();
  });
}

bool MiseAJour::lireZip(const QString& chemin, QMap<QString, QByteArray>& fichiers, QString& erreur) {
  QFile f(chemin);
  if (!f.open(QIODevice::ReadOnly)) {
    erreur = QStringLiteral("fichier illisible");
    return false;
  }
  const QByteArray z = f.readAll();
  auto u16 = [&](qsizetype i) { return qFromLittleEndian<quint16>(z.constData() + i); };
  auto u32 = [&](qsizetype i) { return qFromLittleEndian<quint32>(z.constData() + i); };
  // fin du répertoire central
  qsizetype fin = -1;
  for (qsizetype i = z.size() - 22; i >= std::max<qsizetype>(0, z.size() - 22 - 65535); --i)
    if (u32(i) == 0x06054b50) {
      fin = i;
      break;
    }
  if (fin < 0) {
    erreur = QStringLiteral("ce n'est pas une archive zip");
    return false;
  }
  const int n = u16(fin + 10);
  qsizetype p = u32(fin + 16);
  for (int k = 0; k < n; ++k) {
    if (p + 46 > z.size() || u32(p) != 0x02014b50) {
      erreur = QStringLiteral("répertoire de l'archive abîmé");
      return false;
    }
    const int methode = u16(p + 10);
    const quint32 taille = u32(p + 20), tailleNette = u32(p + 24);
    const int ln = u16(p + 28), le = u16(p + 30), lc = u16(p + 32);
    const qsizetype local = u32(p + 42);
    const QString nom = QString::fromUtf8(z.mid(p + 46, ln));
    p += 46 + ln + le + lc;
    if (nom.endsWith('/')) continue;
    if (methode != 0 || taille != tailleNette) {
      erreur = QStringLiteral("fichier compressé dans l'archive (%1) : construire le paquet avec "
                              "outils/maj/construire_maj_contenu.py")
                   .arg(nom);
      return false;
    }
    if (local + 30 > z.size() || u32(local) != 0x04034b50) {
      erreur = QStringLiteral("entrée de l'archive abîmée");
      return false;
    }
    const qsizetype debut = local + 30 + u16(local + 26) + u16(local + 28);
    if (debut + taille > z.size()) {
      erreur = QStringLiteral("archive tronquée");
      return false;
    }
    if (nom.contains("..") || nom.startsWith('/') || nom.contains(':')) {
      erreur = QStringLiteral("chemin refusé dans l'archive : ") + nom;
      return false;
    }
    fichiers[nom] = z.mid(debut, taille);
  }
  return true;
}

QVariantMap MiseAJour::examinerPaquet(const QString& url) {
  QVariantMap r;
  QMap<QString, QByteArray> fichiers;
  QString erreur;
  r["fichier"] = local(url);
  if (!lireZip(local(url), fichiers, erreur)) {
    r["erreur"] = erreur;
  } else if (!fichiers.contains(MANIFESTE)) {
    r["erreur"] = QStringLiteral("pas de %1 dans le paquet").arg(MANIFESTE);
  } else {
    const QJsonObject m = QJsonDocument::fromJson(fichiers.value(MANIFESTE)).object();
    const QString de = m.value("de").toString(), vers = m.value("vers").toString();
    const QString actuel = Donnees::instance()->versionContenu();
    r["de"] = de;
    r["vers"] = vers;
    r["actuel"] = actuel;
    r["modele"] = m.value("modele").toString();
    r["description"] = m.value("description").toString();
    QVariantList liste;
    QStringList problemes;
    const QJsonObject emp = m.value("fichiers").toObject();
    for (auto it = emp.begin(); it != emp.end(); ++it) {
      QVariantMap x;
      x["chemin"] = it.key();
      x["sha256"] = it.value().toString();
      const QByteArray contenu = fichiers.value("contenu6/" + it.key());
      const bool present = fichiers.contains("contenu6/" + it.key());
      const bool ok = present &&
                      QCryptographicHash::hash(contenu, QCryptographicHash::Sha256).toHex() == it.value().toString();
      x["ok"] = ok;
      x["taille"] = contenu.size();
      x["nouveau"] = !QFile::exists(QDir(Donnees::instance()->dossierContenu()).filePath(it.key()));
      if (!ok) problemes << (present ? QStringLiteral("empreinte fausse : ") : QStringLiteral("absent : ")) + it.key();
      if (it.key().startsWith("donnees/"))
        problemes << QStringLiteral("un paquet de contenu ne modifie jamais les données mesurées : ") + it.key();
      liste << x;
    }
    r["fichiers"] = liste;
    if (version(de) != version(actuel))
      problemes << QStringLiteral("ce paquet part du contenu %1, l'application a le contenu %2").arg(de, actuel);
    if (!(version(vers) > version(actuel))) problemes << QStringLiteral("le paquet n'apporte pas de version plus récente");
    if (!m.value("modele").toString().isEmpty() && m.value("modele").toString() != Donnees::instance()->versionModele())
      problemes << QStringLiteral("le paquet est fait pour le modèle %1 (application : %2)")
                       .arg(m.value("modele").toString(), Donnees::instance()->versionModele());
    r["problemes"] = problemes;
    r["applicable"] = problemes.isEmpty();
  }
  paquet_ = r;
  emit paquetChange();
  return r;
}

QString MiseAJour::appliquerPaquet(const QString& url) {
  const QVariantMap ex = examinerPaquet(url);
  if (ex.contains("erreur")) return ex.value("erreur").toString();
  if (!ex.value("applicable").toBool()) return ex.value("problemes").toStringList().join("\n");
  QMap<QString, QByteArray> fichiers;
  QString erreur;
  lireZip(local(url), fichiers, erreur);
  const QString util = Chemins::utilisateur();
  const QString neuf = QDir(util).filePath("contenu6.nouveau");
  QDir(neuf).removeRecursively();
  // 1. copie du contenu actuel, 2. fichiers du paquet par-dessus, 3. version.json, 4. vérification
  if (!copierDossier(Donnees::instance()->dossierContenu(), neuf)) return QStringLiteral("copie du contenu impossible");
  for (auto it = fichiers.begin(); it != fichiers.end(); ++it) {
    if (!it.key().startsWith("contenu6/")) continue;
    const QString cible = QDir(neuf).filePath(it.key().mid(9));
    QDir().mkpath(QFileInfo(cible).absolutePath());
    QFile f(cible);
    if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate) || f.write(it.value()) != it.value().size())
      return QStringLiteral("écriture impossible : ") + cible;
  }
  {
    QFile v(QDir(neuf).filePath("version.json"));
    QJsonObject o;
    if (v.open(QIODevice::ReadOnly)) o = QJsonDocument::fromJson(v.readAll()).object();
    v.close();
    o["contenu"] = ex.value("vers").toString();
    if (v.open(QIODevice::WriteOnly | QIODevice::Truncate)) v.write(QJsonDocument(o).toJson());
  }
  if (!Chemins::contenuComplet(neuf)) return QStringLiteral("le contenu mis à jour est incomplet ; rien n'a changé");
  try {
    densif6::charger_configuration(QDir(neuf).filePath("config").toStdString());
    densif6::charger_essais(QDir(neuf).filePath("donnees").toStdString());
  } catch (const std::exception& e) {
    QDir(neuf).removeRecursively();
    return QStringLiteral("le contenu mis à jour ne se lit pas (%1) ; rien n'a changé").arg(QString::fromUtf8(e.what()));
  }
  // non-régression du nouveau contenu (processus séparé : même exécutable, --contenu). Tout échec la refuse.
  QProcess p;
  p.start(qEnvironmentVariable("DENSIF_EXECUTABLE", QCoreApplication::applicationFilePath()),
          {"--non-regression", "--contenu", neuf});
  const bool fini = p.waitForFinished(600000);
  if (!fini || p.exitStatus() != QProcess::NormalExit || p.exitCode() != 0) {
    const QString sortie = QString::fromUtf8(p.readAllStandardOutput() + p.readAllStandardError());
    p.kill();
    QDir(neuf).removeRecursively();
    return QStringLiteral("la non-régression échoue avec le nouveau contenu ; rien n'a changé.\n") + sortie.right(800);
  }
  // adoption : l'ancien contenu utilisateur devient le point de retour
  const QString actuel = Chemins::contenuUtilisateur();
  const QString avant = QDir(util).filePath("contenu6.avant_maj");
  QDir(avant).removeRecursively();
  if (QDir(actuel).exists()) QDir().rename(actuel, avant);
  else copierDossier(Donnees::instance()->dossierContenu(), avant);
  if (!QDir().rename(neuf, actuel)) return QStringLiteral("remplacement du contenu impossible");
  redemarrer_ = true;
  emit paquetChange();
  return {};
}

QString MiseAJour::retourArriere() {
  const QString util = Chemins::utilisateur();
  const QString avant = QDir(util).filePath("contenu6.avant_maj");
  if (!Chemins::contenuComplet(avant)) return QStringLiteral("aucune version précédente gardée");
  const QString actuel = Chemins::contenuUtilisateur();
  QDir(actuel).removeRecursively();
  if (!QDir().rename(avant, actuel)) return QStringLiteral("retour impossible");
  redemarrer_ = true;
  emit paquetChange();
  return {};
}

QString MiseAJour::revenirAuContenuLivre() {
  const QString actuel = Chemins::contenuUtilisateur();
  if (QDir(actuel).exists() && !QDir(actuel).removeRecursively()) return QStringLiteral("suppression impossible");
  redemarrer_ = true;
  emit paquetChange();
  return {};
}

void MiseAJour::redemarrer() {
  const QString appimage = qEnvironmentVariable("APPIMAGE");
  QProcess::startDetached(appimage.isEmpty() ? QCoreApplication::applicationFilePath() : appimage, {});
  QCoreApplication::quit();
}
