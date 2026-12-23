#pragma once
// Calculs longs (évaluation, planchers, calibration, validation croisée, sensibilité, extrapolation,
// identifiabilité, intervalles, bilan d'eau) dans un fil à part, avec avancement, journal et annulation.
// Les résultats restent en mémoire pendant la session (un écran quitté puis rouvert les retrouve).
#include <QObject>
#include <QStringList>
#include <QTimer>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

#include <atomic>
#include <memory>
#include <mutex>
#include <thread>

class QQmlEngine;
class QJSEngine;

class Outils : public QObject {
  Q_OBJECT
  QML_ELEMENT
  QML_SINGLETON
  Q_PROPERTY(bool enCours READ enCours NOTIFY etatChange)
  Q_PROPERTY(QString tache READ tache NOTIFY etatChange)
  Q_PROPERTY(double avancement READ avancement NOTIFY avancementChange)
  Q_PROPERTY(QString message READ message NOTIFY avancementChange)
  Q_PROPERTY(QStringList journal READ journal NOTIFY avancementChange)
  Q_PROPERTY(QVariantMap resultats READ resultats NOTIFY resultatsChange)
  Q_PROPERTY(double dureeDerniere READ dureeDerniere NOTIFY resultatsChange)

 public:
  static Outils* instance();
  static Outils* create(QQmlEngine*, QJSEngine*);
  ~Outils() override;

  bool enCours() const { return fil_.joinable(); }
  QString tache() const { return tache_; }
  double avancement() const { return avancement_; }
  QString message() const { return message_; }
  QStringList journal() const;
  QVariantMap resultats() const { return resultats_; }
  double dureeDerniere() const { return duree_; }

  // tache : evaluation, planchers, calibration, validation, sensibilite, extrapolation, identifiabilite, bilan_eau,
  // ablation
  // options : selection (« A20 », « tout »), pas, filtre…
  Q_INVOKABLE bool lancer(const QString& tache, const QVariantMap& options = {});
  Q_INVOKABLE void annuler();
  Q_INVOKABLE void appliquerCalibration();  // constantes de la dernière calibration → modèle courant
  Q_INVOKABLE QString exporterCsv(const QString& tache, const QString& url) const;
  // Bloquant (ligne de commande et tests)
  QVariantMap executer(const QString& tache, const QVariantMap& options);

 signals:
  void etatChange();
  void avancementChange();
  void resultatsChange();
  void termine(const QString& tache, bool reussi, const QString& erreur);

 private:
  explicit Outils(QObject* parent = nullptr);
  void dire(const std::string& s);
  QVariantMap calculer(const QString& tache, const QVariantMap& options);

  std::thread fil_;
  std::atomic<bool> annuler_{false};
  std::atomic<double> av_{0.0};
  mutable std::mutex mx_;
  QStringList journal_;
  std::string message_brut_;
  QTimer sonde_;
  QString tache_, message_;
  double avancement_ = 0, duree_ = 0;
  QVariantMap resultats_;
};
