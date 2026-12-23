#pragma once
// Le contenu (contenu6/) et le modèle courant, partagés par tous les écrans.
// Aucun calcul physique ici : lecture des fichiers, constantes modifiées par l'utilisateur, options.
#include <QObject>
#include <QColor>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

#include <memory>
#include <mutex>

#include "densif6/config.hpp"
#include "densif6/simulation.hpp"

class QQmlEngine;
class QJSEngine;

class Donnees : public QObject {
  Q_OBJECT
  QML_ELEMENT
  QML_SINGLETON
  Q_PROPERTY(bool charge READ charge CONSTANT)
  Q_PROPERTY(QString erreur READ erreur CONSTANT)
  Q_PROPERTY(QString dossierContenu READ dossierContenu CONSTANT)
  Q_PROPERTY(QString versionApplication READ versionApplication CONSTANT)
  Q_PROPERTY(QString versionModele READ versionModele CONSTANT)
  Q_PROPERTY(QString versionContenu READ versionContenu CONSTANT)
  Q_PROPERTY(QVariantList essais READ essais CONSTANT)
  Q_PROPERTY(QVariantList sections READ sections CONSTANT)
  Q_PROPERTY(QVariantList stations READ stations CONSTANT)
  Q_PROPERTY(QVariantList glossaire READ glossaire CONSTANT)
  Q_PROPERTY(QVariantList sources READ sources CONSTANT)
  Q_PROPERTY(QVariantList aVerifier READ aVerifier CONSTANT)
  Q_PROPERTY(QVariantMap intervallesEnregistres READ intervallesEnregistres CONSTANT)  // config/intervalles.json
  Q_PROPERTY(QVariantList constantes READ constantes NOTIFY modeleChange)
  Q_PROPERTY(QVariantList options READ options NOTIFY modeleChange)
  Q_PROPERTY(int nModifications READ nModifications NOTIFY modeleChange)
  Q_PROPERTY(QStringList jeux READ jeux NOTIFY jeuxChange)
  Q_PROPERTY(QVariantMap projet READ projet CONSTANT)
  Q_PROPERTY(int nCoeurs READ nCoeurs CONSTANT)

 public:
  static Donnees* instance();
  static Donnees* create(QQmlEngine*, QJSEngine*);

  bool charge() const { return charge_; }
  QString erreur() const { return erreur_; }
  QString dossierContenu() const { return dossier_; }
  QString versionApplication() const;
  QString versionModele() const { return versionModele_; }
  QString versionContenu() const { return versionContenu_; }
  QVariantList essais() const { return essais_; }
  QVariantList sections() const { return sections_; }
  QVariantList stations() const { return stations_; }
  QVariantList glossaire() const { return glossaire_; }
  QVariantList sources() const { return sources_; }
  QVariantList aVerifier() const { return aVerifier_; }
  QVariantMap intervallesEnregistres() const { return intervalles_; }
  QVariantList constantes() const;
  QVariantList options() const;
  int nModifications() const;
  QStringList jeux() const;
  QVariantMap projet() const;
  int nCoeurs() const;

  // Pour le C++ : base d'essais et modèle courant (copie partagée, sûre entre fils).
  const densif6::BaseEssais& base() const { return base_; }
  const densif6::Essai* essai(const std::string& code) const { return base_.trouver(code); }
  std::shared_ptr<const densif6::Modele> modele() const;
  std::shared_ptr<const densif6::Modele> modeleReference() const { return reference_; }
  std::map<std::string, double> valeursModifiees() const;
  const densif6::Configuration& configuration() const { return config_; }

  Q_INVOKABLE QVariantMap essaiInfo(const QString& code) const;
  Q_INVOKABLE QVariantMap section(const QString& id) const;
  Q_INVOKABLE QVariantMap constante(const QString& chemin) const;
  Q_INVOKABLE double valeur(const QString& chemin) const;
  Q_INVOKABLE void setConstante(const QString& chemin, double v);
  Q_INVOKABLE void reinitialiserConstante(const QString& chemin);
  Q_INVOKABLE void reinitialiserConstantes();
  Q_INVOKABLE void setOption(const QString& nom, bool v);
  Q_INVOKABLE void reinitialiserOptions();
  Q_INVOKABLE bool sauverJeu(const QString& nom);
  Q_INVOKABLE QString versionJeu(const QString& nom) const;  // modèle avec lequel le jeu a été enregistré
  Q_INVOKABLE bool chargerJeu(const QString& nom);
  Q_INVOKABLE void supprimerJeu(const QString& nom);
  Q_INVOKABLE QString urlEquation(const QString& id, bool sombre) const;
  Q_INVOKABLE QString urlFigure(const QString& image) const;
  Q_INVOKABLE QString urlSchema(const QString& image, bool sombre) const;
  // Pièce mesurée la plus proche de conditions données (écart normalisé sur M0, T, v, maintien).
  Q_INVOKABLE QString plusProche(double M0, double T, double v, double tMaintienMin) const;
  Q_INVOKABLE QString etiquette(const QString& code, bool avecCode = true) const;
  Q_INVOKABLE QString nombre(double x, int decimales) const;
  // Comme nombre(), mais en puissance de dix quand les décimales ne suffisent pas (1.0·10⁻¹¹)
  Q_INVOKABLE QString nombreReglage(double x, int decimales) const;
  // Grandeurs par couche des instantanés : {nom, titre, unite, domaine}
  Q_INVOKABLE QVariantList grandeurs() const;
  Q_INVOKABLE QVariantMap grandeur(const QString& nom) const;
  // Couleur d'une échelle (chaleur, eau, bois, meca, memoire, divergent) pour t ∈ [0, 1]
  Q_INVOKABLE QColor couleurEchelle(const QString& palette, double t, bool sombre) const;  // point décimal, quelle que soit la locale

 signals:
  void modeleChange();
  void jeuxChange();

 private:
  explicit Donnees(QObject* parent = nullptr);
  void charger();
  void reconstruire();
  QString chemin(const QString& relatif) const;

  bool charge_ = false;
  QString erreur_, dossier_, versionModele_, versionContenu_;
  densif6::Configuration config_;
  densif6::BaseEssais base_;
  std::shared_ptr<const densif6::Modele> reference_;
  mutable std::mutex mx_;
  std::shared_ptr<const densif6::Modele> courant_;
  std::map<std::string, double> modif_;
  std::map<std::string, bool> options_modif_;
  QVariantList essais_, sections_, stations_, glossaire_, sources_, aVerifier_;
  QVariantMap intervalles_;
};
