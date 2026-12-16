#pragma once
// Petites conversions moteur → QML (aucun calcul physique).
#include <QList>
#include <QString>
#include <QVariant>

#include <cmath>
#include <string>
#include <vector>

inline QList<double> versListe(const std::vector<double>& v) { return QList<double>(v.begin(), v.end()); }

inline QVariantMap serie(const std::vector<double>& x, const std::vector<double>& y) {
  QVariantMap m;
  m["x"] = QVariant::fromValue(versListe(x));
  m["y"] = QVariant::fromValue(versListe(y));
  return m;
}

inline QVariant nombreOuNul(double x) { return std::isfinite(x) ? QVariant(x) : QVariant(); }

inline QString qs(const std::string& s) { return QString::fromStdString(s); }

// QVariant (QList<double>, QVariantList, tableau JS converti) → vecteur
inline std::vector<double> versVecteur(const QVariant& v) {
  std::vector<double> out;
  if (v.canConvert<QList<double>>()) {
    const QList<double> l = v.value<QList<double>>();
    out.assign(l.begin(), l.end());
    if (!out.empty() || v.toList().isEmpty()) return out;
  }
  const QVariantList l = v.toList();
  out.reserve(l.size());
  for (const QVariant& x : l) out.push_back(x.toDouble());
  return out;
}
