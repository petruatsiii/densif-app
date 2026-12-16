#pragma once
// Recherche globale (Ctrl+K) : stations, pages, écrans, constantes, symboles du glossaire, sources, essais.
// Sans accents ni majuscules ; tous les mots tapés doivent apparaître.
#include <QObject>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

class QQmlEngine;
class QJSEngine;

class Recherche : public QObject {
  Q_OBJECT
  QML_ELEMENT
  QML_SINGLETON
 public:
  static Recherche* create(QQmlEngine*, QJSEngine*);
  // {type, titre, detail, ecran, cle}
  Q_INVOKABLE QVariantList chercher(const QString& texte, int max = 30) const;
  Q_INVOKABLE QString normaliser(const QString& s) const;
  // Texte brut d'un fragment HTML du contenu (pour les infobulles et la recherche)
  Q_INVOKABLE QString texteBrut(const QString& html) const;
  int taille() const { return static_cast<int>(index_.size()); }

 private:
  explicit Recherche(QObject* parent = nullptr);
  void construire();
  struct Entree {
    QVariantMap m;
    QString cleTitre, cleTout;
  };
  std::vector<Entree> index_;
};
