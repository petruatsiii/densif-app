#pragma once
// Mises à jour.
//  * Application : vérifie la dernière version publiée sur GitHub (page « Releases » du dépôt) et propose
//    l'installateur du système. Seulement sur demande (ou au démarrage si l'utilisateur l'a choisi).
//  * Contenu : un paquet .zip (construit par outils/maj/construire_maj_contenu.py, fichiers non compressés)
//    contient MANIFESTE_CONTENU.json (version de départ, version d'arrivée, empreinte SHA-256 de chaque fichier)
//    et les fichiers de contenu6/ qui changent. L'application l'examine, l'applique dans le dossier utilisateur
//    (le contenu livré n'est jamais modifié), garde la version précédente pour un retour arrière, et vérifie le
//    nouveau contenu (lecture complète et non-régression) avant de l'adopter.
#include <QObject>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

class QNetworkAccessManager;
class QQmlEngine;
class QJSEngine;

class MiseAJour : public QObject {
  Q_OBJECT
  QML_ELEMENT
  QML_SINGLETON
  Q_PROPERTY(QString etatApplication READ etatApplication NOTIFY applicationChange)
  Q_PROPERTY(QString derniereVersion READ derniereVersion NOTIFY applicationChange)
  Q_PROPERTY(QString urlPage READ urlPage NOTIFY applicationChange)
  Q_PROPERTY(QString urlInstallateur READ urlInstallateur NOTIFY applicationChange)
  Q_PROPERTY(bool nouvelleVersion READ nouvelleVersion NOTIFY applicationChange)
  Q_PROPERTY(QVariantMap paquet READ paquet NOTIFY paquetChange)
  Q_PROPERTY(bool contenuUtilisateur READ contenuUtilisateur NOTIFY paquetChange)
  Q_PROPERTY(bool retourPossible READ retourPossible NOTIFY paquetChange)
  Q_PROPERTY(bool redemarrageNecessaire READ redemarrageNecessaire NOTIFY paquetChange)

 public:
  static MiseAJour* create(QQmlEngine*, QJSEngine*);
  QString etatApplication() const { return etat_; }
  QString derniereVersion() const { return derniere_; }
  QString urlPage() const { return page_; }
  QString urlInstallateur() const { return installateur_; }
  bool nouvelleVersion() const { return nouvelle_; }
  QVariantMap paquet() const { return paquet_; }
  bool contenuUtilisateur() const;
  bool retourPossible() const;
  bool redemarrageNecessaire() const { return redemarrer_; }

  Q_INVOKABLE void verifierApplication();
  Q_INVOKABLE QVariantMap examinerPaquet(const QString& url);  // aussi rangé dans « paquet »
  Q_INVOKABLE QString appliquerPaquet(const QString& url);     // message d'erreur, vide si tout va bien
  Q_INVOKABLE QString retourArriere();
  Q_INVOKABLE QString revenirAuContenuLivre();
  Q_INVOKABLE void redemarrer();

  // Lecture d'une archive zip aux fichiers non compressés (méthode « stored ») : chemin → octets.
  static bool lireZip(const QString& chemin, QMap<QString, QByteArray>& fichiers, QString& erreur);

 signals:
  void applicationChange();
  void paquetChange();

 private:
  explicit MiseAJour(QObject* parent = nullptr);
  QNetworkAccessManager* reseau_ = nullptr;
  QString etat_, derniere_, page_, installateur_;
  bool nouvelle_ = false, redemarrer_ = false;
  QVariantMap paquet_;
};
