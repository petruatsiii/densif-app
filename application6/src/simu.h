#pragma once
// Une simulation affichée par un écran : une pièce mesurée (code) ou des conditions libres, le modèle courant
// (constantes et options de Donnees, plus des surcharges locales), un protocole standard ou libre.
// Le calcul se fait dans un fil à part ; une nouvelle demande annule celle en cours (les curseurs restent fluides).
// Tout ce qui s'affiche vient du moteur densif6 : l'interface ne fait aucun calcul physique.
#include <QObject>
#include <QTimer>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

#include <atomic>
#include <memory>
#include <thread>

#include "densif6/evaluation.hpp"
#include "densif6/simulation.hpp"

struct SortieSimu;

class Simu : public QObject {
  Q_OBJECT
  QML_ELEMENT
  Q_PROPERTY(QString code READ code WRITE setCode NOTIFY demandeChange)
  Q_PROPERTY(QVariantMap conditions READ conditions WRITE setConditions NOTIFY demandeChange)
  Q_PROPERTY(QVariantMap surcharges READ surcharges WRITE setSurcharges NOTIFY demandeChange)
  Q_PROPERTY(QVariantList segments READ segments WRITE setSegments NOTIFY demandeChange)
  Q_PROPERTY(bool instantanes MEMBER instantanes_ NOTIFY demandeChange)
  Q_PROPERTY(bool actif READ actif WRITE setActif NOTIFY demandeChange)
  Q_PROPERTY(int delai MEMBER delai_ NOTIFY demandeChange)  // ms entre la dernière demande et le calcul
  Q_PROPERTY(QString codeMesure READ codeMesure NOTIFY resultatChange)
  Q_PROPERTY(bool enCours READ enCours NOTIFY etatChange)
  Q_PROPERTY(bool pret READ pret NOTIFY resultatChange)
  Q_PROPERTY(double avancement READ avancement NOTIFY avancementChange)
  Q_PROPERTY(QString erreur READ erreur NOTIFY resultatChange)
  Q_PROPERTY(double dureeCalcul READ dureeCalcul NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap resume READ resume NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap charge READ charge NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap chargeMesure READ chargeMesure NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap relaxation READ relaxation NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap relaxationMesure READ relaxationMesure NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap suivi READ suivi NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap suiviMesure READ suiviMesure NOTIFY resultatChange)
  Q_PROPERTY(QVariantMap histoire READ histoire NOTIFY resultatChange)
  Q_PROPERTY(QVariantList phases READ phases NOTIFY resultatChange)
  Q_PROPERTY(int nInstantanes READ nInstantanes NOTIFY resultatChange)
  Q_PROPERTY(QVariantList temps READ temps NOTIFY resultatChange)

 public:
  struct Travail;
  explicit Simu(QObject* parent = nullptr);
  ~Simu() override;

  QString code() const { return code_; }
  void setCode(const QString& c);
  QVariantMap conditions() const { return conditions_; }
  void setConditions(const QVariantMap& c);
  QVariantMap surcharges() const { return surcharges_; }
  void setSurcharges(const QVariantMap& s);
  QVariantList segments() const { return segments_; }
  void setSegments(const QVariantList& s);
  bool actif() const { return actif_; }
  void setActif(bool a);

  QString codeMesure() const;
  bool enCours() const { return travail_ != nullptr; }
  bool pret() const { return sortie_ != nullptr; }
  double avancement() const { return avancement_; }
  QString erreur() const { return erreur_; }
  double dureeCalcul() const;
  QVariantMap resume() const;
  QVariantMap charge() const;
  QVariantMap chargeMesure() const;
  QVariantMap relaxation() const;
  QVariantMap relaxationMesure() const;
  QVariantMap suivi() const;
  QVariantMap suiviMesure() const;
  QVariantMap histoire() const;
  QVariantList phases() const;
  int nInstantanes() const;
  QVariantList temps() const;

  Q_INVOKABLE void relancer();
  Q_INVOKABLE void annuler();
  // État de toutes les couches au i-ème instantané (valeurs du moteur, unités de l'affichage).
  Q_INVOKABLE QVariantMap instantane(int i) const;
  Q_INVOKABLE int indiceTemps(double t) const;
  Q_INVOKABLE int indiceFinCharge() const;
  Q_INVOKABLE int indiceMiCharge() const;
  // Carte espace-temps d'une grandeur : {valeurs (instantanés × couches), lignes, colonnes, t, z, min, max}.
  Q_INVOKABLE QVariantMap champ(const QString& nom) const;
  // Grandeur scalaire au fil des instantanés : t, dt, sigma, u, epaisseur, nPas → {x: t, y}
  Q_INVOKABLE QVariantMap serieInstantanes(const QString& nom) const;
  Q_INVOKABLE QVariantMap valeursEn(int i, const QString& nom) const;  // {face, coeur, haut} d'une grandeur

  // Pour le C++ (exports, tests)
  const SortieSimu* sortie() const { return sortie_.get(); }

 signals:
  void demandeChange();
  void etatChange();
  void resultatChange();
  void avancementChange();

 private:
  void planifier();
  void lancer();
  void termine(std::shared_ptr<SortieSimu> s, quint64 generation);

  QString code_;
  QVariantMap conditions_, surcharges_;
  QVariantList segments_;
  bool instantanes_ = false, actif_ = true;
  int delai_ = 60;
  QTimer minuterie_;
  double avancement_ = 0;
  QString erreur_;
  std::shared_ptr<SortieSimu> sortie_;
  std::shared_ptr<Travail> travail_;
  bool attente_ = false;
  quint64 generation_ = 0;
};
