#pragma once
// Exports : CSV (point décimal, séparateur « ; », en-tête avec unités et versions) et PDF (QPdfWriter : courbes
// vectorielles, conditions, chiffres clés). Rien n'est calculé ici : on écrit ce que la Simu a reçu du moteur.
#include <QObject>
#include <QtQml/qqmlregistration.h>

#include "simu.h"
class QQmlEngine;
class QJSEngine;

class Exports : public QObject {
  Q_OBJECT
  QML_ELEMENT
  QML_SINGLETON
 public:
  static Exports* create(QQmlEngine*, QJSEngine*);
  // Renvoient un message d'erreur, vide si tout va bien.
  Q_INVOKABLE QString csvSimulation(Simu* s, const QString& url) const;
  Q_INVOKABLE QString pdfSimulation(Simu* s, const QString& url) const;
  Q_INVOKABLE QString cheminLocal(const QString& url) const;
  Q_INVOKABLE QString dossierDocuments() const;

 private:
  explicit Exports(QObject* parent = nullptr) : QObject(parent) {}
};
