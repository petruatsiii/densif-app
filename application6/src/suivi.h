#pragma once
// Suivi du calcul pas à pas : la simulation de la pièce choisie, avancée d'un bloc ou d'un pas à la fois.
// Pour chaque bloc : ce qu'il reçoit (état avant) et ce qu'il renvoie (état après), sur la face et au cœur,
// le temps passé dans chaque bloc et la station du parcours qui lui correspond.
#include <QObject>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

#include <memory>

#include "densif6/simulation.hpp"

class Suivi : public QObject {
  Q_OBJECT
  QML_ELEMENT
  Q_PROPERTY(QString code READ code WRITE setCode NOTIFY codeChange)
  Q_PROPERTY(bool pret READ pret NOTIFY change)
  Q_PROPERTY(bool fini READ fini NOTIFY change)
  Q_PROPERTY(int blocSuivant READ blocSuivant NOTIFY change)
  Q_PROPERTY(int dernierBloc READ dernierBloc NOTIFY change)
  Q_PROPERTY(QVariantMap etat READ etat NOTIFY change)
  Q_PROPERTY(QVariantList chronos READ chronos NOTIFY change)
  Q_PROPERTY(QVariantList echange READ echange NOTIFY change)  // grandeurs du dernier bloc : avant / après
  Q_PROPERTY(double progression READ progression NOTIFY change)
  Q_PROPERTY(QVariantList blocs READ blocs CONSTANT)

 public:
  explicit Suivi(QObject* parent = nullptr);
  QString code() const { return code_; }
  void setCode(const QString& c);
  bool pret() const { return sim_ != nullptr; }
  bool fini() const { return sim_ && sim_->fini(); }
  int blocSuivant() const { return sim_ ? sim_->bloc_suivant() : 0; }
  int dernierBloc() const { return dernier_; }
  QVariantMap etat() const;
  QVariantList chronos() const;
  QVariantList echange() const { return echange_; }
  double progression() const { return sim_ ? sim_->progression() : 0.0; }
  QVariantList blocs() const;

  Q_INVOKABLE void reinitialiser();
  Q_INVOKABLE void unBloc();
  Q_INVOKABLE void unPas();
  Q_INVOKABLE void pas(int n);
  Q_INVOKABLE void finSegment();

 signals:
  void codeChange();
  void change();

 private:
  QString code_;
  std::unique_ptr<densif6::Simulation> sim_;
  int dernier_ = -1;
  QVariantList echange_;
};
