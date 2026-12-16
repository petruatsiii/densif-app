#include "traces.h"

#include <QElapsedTimer>
#include <QPainter>
#include <QPainterPath>

#include <algorithm>
#include <cmath>

#include "conversion.h"

// ---------------------------------------------------------------------------------------------------------------
// Échelles de couleur et graduations

namespace Echelles {

namespace {
struct Arret {
  double t;
  QColor c;
};

QColor melange(const std::vector<Arret>& a, double t) {
  t = std::clamp(t, 0.0, 1.0);
  for (size_t i = 1; i < a.size(); ++i)
    if (t <= a[i].t || i + 1 == a.size()) {
      const double u = (a[i].t - a[i - 1].t) > 0 ? (t - a[i - 1].t) / (a[i].t - a[i - 1].t) : 0.0;
      const QColor& p = a[i - 1].c;
      const QColor& q = a[i].c;
      return QColor::fromRgbF(static_cast<float>(p.redF() + u * (q.redF() - p.redF())),
                              static_cast<float>(p.greenF() + u * (q.greenF() - p.greenF())),
                              static_cast<float>(p.blueF() + u * (q.blueF() - p.blueF())));
    }
  return a.back().c;
}
}  // namespace

QColor couleur(const QString& palette, double t, bool sombre) {
  if (!std::isfinite(t)) return sombre ? QColor("#2a241d") : QColor("#ece6dc");
  // Palettes à sens fixe (PLAN_V6.md, section 5) : du pâle (peu) au foncé (beaucoup) en clair, l'inverse en sombre.
  static const std::vector<Arret> chaleur = {{0, QColor("#fbeee4")}, {0.5, QColor("#e8743b")}, {1, QColor("#7c2d12")}};
  static const std::vector<Arret> chaleurS = {{0, QColor("#2b211a")}, {0.5, QColor("#b6501d")}, {1, QColor("#ffb27d")}};
  static const std::vector<Arret> eau = {{0, QColor("#eef3fc")}, {0.5, QColor("#5b8ee0")}, {1, QColor("#1e3a8a")}};
  static const std::vector<Arret> eauS = {{0, QColor("#1b2130")}, {0.5, QColor("#3b6fc4")}, {1, QColor("#a9c8f7")}};
  static const std::vector<Arret> bois = {{0, QColor("#f6eee4")}, {0.5, QColor("#b98452")}, {1, QColor("#4a2f14")}};
  static const std::vector<Arret> boisS = {{0, QColor("#2a2119")}, {0.5, QColor("#9a6b3d")}, {1, QColor("#f0cfa6")}};
  static const std::vector<Arret> meca = {{0, QColor("#f1f2f4")}, {0.5, QColor("#7d8794")}, {1, QColor("#1f252c")}};
  static const std::vector<Arret> mecaS = {{0, QColor("#1f2226")}, {0.5, QColor("#69737f")}, {1, QColor("#dfe5ec")}};
  static const std::vector<Arret> mem = {{0, QColor("#f5eefa")}, {0.5, QColor("#a875c9")}, {1, QColor("#4c1d6b")}};
  static const std::vector<Arret> memS = {{0, QColor("#241d29")}, {0.5, QColor("#8a55ad")}, {1, QColor("#e2c9f2")}};
  // divergente : vitreux (bleu ardoise) ← 0 → caoutchoutique (orange)
  static const std::vector<Arret> div = {
      {0, QColor("#24507f")}, {0.5, QColor("#f4efe8")}, {1, QColor("#b23a0b")}};
  static const std::vector<Arret> divS = {
      {0, QColor("#78a9f2")}, {0.5, QColor("#2a241d")}, {1, QColor("#f28b4c")}};
  const std::vector<Arret>* a = &chaleur;
  if (palette == "eau") a = sombre ? &eauS : &eau;
  else if (palette == "bois") a = sombre ? &boisS : &bois;
  else if (palette == "meca") a = sombre ? &mecaS : &meca;
  else if (palette == "memoire") a = sombre ? &memS : &mem;
  else if (palette == "divergent") a = sombre ? &divS : &div;
  else a = sombre ? &chaleurS : &chaleur;
  return melange(*a, t);
}

std::vector<double> graduations(double a, double b, int n) {
  std::vector<double> g;
  if (!(std::isfinite(a) && std::isfinite(b)) || b <= a || n < 1) return g;
  const double brut = (b - a) / n;
  const double p10 = std::pow(10.0, std::floor(std::log10(brut)));
  double pas = p10;
  for (double k : {1.0, 2.0, 2.5, 5.0, 10.0})
    if (brut <= k * p10 * 1.0000001) {
      pas = k * p10;
      break;
    }
  const double debut = std::ceil(a / pas - 1e-9) * pas;
  for (double v = debut; v <= b + pas * 1e-9; v += pas) g.push_back(std::abs(v) < pas * 1e-9 ? 0.0 : v);
  return g;
}

QString texteGraduation(double v, double pas) {
  int dec = 0;
  if (pas > 0 && pas < 1) dec = std::min(6, static_cast<int>(std::ceil(-std::log10(pas) - 1e-9)));
  if (pas > 0 && std::abs(pas * std::pow(10.0, dec) - std::round(pas * std::pow(10.0, dec))) > 1e-6) ++dec;
  QString s = QString::number(v, 'f', dec);
  if (s.startsWith('-')) s.replace(0, 1, QChar(0x2212));
  return s;
}

}  // namespace Echelles

// ---------------------------------------------------------------------------------------------------------------
// Courbe

Courbe::Courbe(QQuickItem* parent) : QQuickPaintedItem(parent) {
  setAntialiasing(true);
  police_.setPixelSize(12);
  connect(this, &Courbe::modifie, this, [this]() {
    bornes();
    update();
  });
}

void Courbe::setSeries(const QVariantList& s) {
  series_ = s;
  s_.clear();
  for (const QVariant& v : s) {
    const QVariantMap m = v.toMap();
    S x;
    x.x = versVecteur(m.value("x"));
    x.y = versVecteur(m.value("y"));
    if (x.x.size() != x.y.size()) x.x.resize(std::min(x.x.size(), x.y.size())), x.y.resize(x.x.size());
    x.couleur = m.value("couleur", QColor(Qt::black)).value<QColor>();
    x.largeur = m.value("largeur", 2.0).toDouble();
    x.pointille = m.value("pointille", false).toBool();
    x.zone = m.value("zone", false).toBool();
    x.points = m.value("points", false).toBool();
    s_.push_back(std::move(x));
  }
  emit modifie();
}

void Courbe::geometryChange(const QRectF& n, const QRectF& o) {
  QQuickPaintedItem::geometryChange(n, o);
  bornes();
  update();
}

void Courbe::bornes() {
  double ax = INFINITY, bx = -INFINITY, ay = INFINITY, by = -INFINITY;
  for (const S& s : s_)
    for (size_t i = 0; i < s.x.size(); ++i) {
      if (!std::isfinite(s.x[i]) || !std::isfinite(s.y[i])) continue;
      if (xLog_ && s.x[i] <= 0) continue;
      if (yLog_ && s.y[i] <= 0) continue;
      ax = std::min(ax, s.x[i]);
      bx = std::max(bx, s.x[i]);
      ay = std::min(ay, s.y[i]);
      by = std::max(by, s.y[i]);
    }
  for (const QVariant& v : marqueurs_) {
    const QVariantMap m = v.toMap();
    const double y = m.value("y").toDouble();
    if (std::isfinite(y)) ay = std::min(ay, y), by = std::max(by, y);
  }
  if (!std::isfinite(ax)) ax = 0, bx = 1;
  if (!std::isfinite(ay)) ay = 0, by = 1;
  if (bx <= ax) bx = ax + 1;
  if (by <= ay) by = ay + (ay == 0 ? 1 : std::abs(ay) * 0.1);
  bx0_ = std::isfinite(xMin_) ? xMin_ : ax;
  bx1_ = std::isfinite(xMax_) ? xMax_ : bx;
  by0_ = std::isfinite(yMin_) ? yMin_ : (yLog_ ? ay : std::min(0.0, ay) == 0.0 && ay >= 0 ? 0.0 : ay);
  by1_ = std::isfinite(yMax_) ? yMax_ : by;
  if (!yLog_ && !std::isfinite(yMax_)) {
    const auto g = Echelles::graduations(by0_, by1_, nGradY_);
    if (g.size() >= 2 && g.back() < by1_) by1_ = g.back() + (g[1] - g[0]);
  }
  if (!yLog_ && !std::isfinite(yMin_) && by0_ < 0) {
    const auto g = Echelles::graduations(by0_, by1_, nGradY_);
    if (g.size() >= 2 && g.front() > by0_) by0_ = g.front() - (g[1] - g[0]);
  }
  if (xLog_) bx0_ = std::max(bx0_, 1e-12), bx1_ = std::max(bx1_, bx0_ * 10);
  if (yLog_) by0_ = std::max(by0_, 1e-12), by1_ = std::max(by1_, by0_ * 10);
  const QFontMetricsF fm(police_);
  const double gauche = fm.horizontalAdvance(QStringLiteral("−0000")) + 10;
  const double haut = titreY_.isEmpty() ? 8 : fm.height() + 10;
  const double bas = fm.height() * (titreX_.isEmpty() ? 1.0 : 2.2) + 10;
  zone_ = QRectF(gauche, haut, std::max(10.0, width() - gauche - 10), std::max(10.0, height() - haut - bas));
  emit geometrieChange();
}

double Courbe::tx(double x) const {
  if (xLog_) return std::log10(std::max(x, 1e-300));
  return x;
}
double Courbe::ty(double y) const {
  if (yLog_) return std::log10(std::max(y, 1e-300));
  return y;
}

double Courbe::pixelX(double x) const {
  return zone_.left() + (tx(x) - tx(bx0_)) / (tx(bx1_) - tx(bx0_)) * zone_.width();
}
double Courbe::pixelY(double y) const {
  return zone_.bottom() - (ty(y) - ty(by0_)) / (ty(by1_) - ty(by0_)) * zone_.height();
}
double Courbe::valeurX(double px) const {
  const double u = tx(bx0_) + (px - zone_.left()) / zone_.width() * (tx(bx1_) - tx(bx0_));
  return xLog_ ? std::pow(10.0, u) : u;
}
double Courbe::valeurY(double py) const {
  const double u = ty(by0_) + (zone_.bottom() - py) / zone_.height() * (ty(by1_) - ty(by0_));
  return yLog_ ? std::pow(10.0, u) : u;
}

double Courbe::valeurSerie(int i, double x) const {
  if (i < 0 || i >= static_cast<int>(s_.size())) return NAN;
  const S& s = s_[static_cast<size_t>(i)];
  if (s.x.size() < 2) return NAN;
  for (size_t k = 1; k < s.x.size(); ++k) {
    const double a = s.x[k - 1], b = s.x[k];
    if ((x >= a && x <= b) || (x <= a && x >= b)) {
      if (a == b) return s.y[k];
      return s.y[k - 1] + (x - a) / (b - a) * (s.y[k] - s.y[k - 1]);
    }
  }
  return NAN;
}

void Courbe::paint(QPainter* p) {
  QElapsedTimer chrono;
  chrono.start();
  p->setRenderHint(QPainter::Antialiasing, true);
  p->setFont(police_);
  const QFontMetricsF fm(police_);
  if (couleurFond_.alpha() > 0) p->fillRect(boundingRect(), couleurFond_);

  // Bandes (phases)
  for (const QVariant& v : bandes_) {
    const QVariantMap m = v.toMap();
    const double a = std::max(zone_.left(), pixelX(m.value("x0").toDouble()));
    const double b = std::min(zone_.right(), pixelX(m.value("x1").toDouble()));
    if (b <= a) continue;
    p->fillRect(QRectF(a, zone_.top(), b - a, zone_.height()), m.value("couleur").value<QColor>());
    const QString t = m.value("texte").toString();
    if (!t.isEmpty() && fm.horizontalAdvance(t) < b - a - 4) {
      p->setPen(couleurTexte_);
      p->drawText(QPointF(a + 4, zone_.top() + fm.ascent() + 2), t);
    }
  }

  // Grille et graduations
  QPen grille(couleurGrille_, 1);
  p->setPen(grille);
  std::vector<double> gy, gx;
  if (yLog_) {
    for (double e = std::floor(std::log10(by0_)); e <= std::ceil(std::log10(by1_)); e += 1) gy.push_back(std::pow(10.0, e));
  } else {
    gy = Echelles::graduations(by0_, by1_, nGradY_);
  }
  if (xLog_) {
    for (double e = std::floor(std::log10(bx0_)); e <= std::ceil(std::log10(bx1_)); e += 1) gx.push_back(std::pow(10.0, e));
  } else {
    gx = Echelles::graduations(bx0_, bx1_, nGradX_);
  }
  const double pasY = gy.size() > 1 ? gy[1] - gy[0] : 1;
  const double pasX = gx.size() > 1 ? gx[1] - gx[0] : 1;
  for (double y : gy) {
    if (y < by0_ - 1e-12 || y > by1_ + 1e-12) continue;
    const double py = std::round(pixelY(y)) + 0.5;
    p->setPen(grille);
    p->drawLine(QPointF(zone_.left(), py), QPointF(zone_.right(), py));
    p->setPen(couleurTexte_);
    const QString t = yLog_ ? QString::number(y, 'g', 3) : Echelles::texteGraduation(y, pasY);
    p->drawText(QRectF(0, py - fm.height() / 2, zone_.left() - 8, fm.height()), Qt::AlignRight | Qt::AlignVCenter, t);
  }
  for (double x : gx) {
    if (x < bx0_ - 1e-12 || x > bx1_ + 1e-12) continue;
    const double px = pixelX(x);
    p->setPen(couleurTexte_);
    const QString t = xLog_ ? QString::number(x, 'g', 3) : Echelles::texteGraduation(x, pasX);
    p->drawText(QRectF(px - 40, zone_.bottom() + 4, 80, fm.height()), Qt::AlignHCenter | Qt::AlignTop, t);
  }
  p->setPen(QPen(couleurTexte_.lighter(130), 1));
  p->drawLine(QPointF(zone_.left(), zone_.bottom() + 0.5), QPointF(zone_.right(), zone_.bottom() + 0.5));
  p->setPen(couleurTexte_);
  if (!titreY_.isEmpty()) p->drawText(QPointF(4, fm.ascent() + 1), titreY_);
  if (!titreX_.isEmpty())
    p->drawText(QRectF(zone_.left(), height() - fm.height() - 2, zone_.width(), fm.height()), Qt::AlignRight, titreX_);

  // Lignes horizontales de repère
  for (const QVariant& v : lignesH_) {
    const QVariantMap m = v.toMap();
    const double y = m.value("y").toDouble();
    if (!(y >= by0_ && y <= by1_)) continue;
    QPen pen(m.value("couleur", couleurTexte_).value<QColor>(), 1);
    if (m.value("pointille", true).toBool()) pen.setDashPattern({4, 4});
    p->setPen(pen);
    const double py = pixelY(y);
    p->drawLine(QPointF(zone_.left(), py), QPointF(zone_.right(), py));
    const QString t = m.value("texte").toString();
    if (!t.isEmpty()) p->drawText(QPointF(zone_.right() - fm.horizontalAdvance(t) - 4, py - 4), t);
  }

  // Séries
  p->save();
  p->setClipRect(zone_.adjusted(-2, -2, 2, 2));
  points_ = 0;
  for (const S& s : s_) {
    if (s.x.size() < 1) continue;
    // Réduction : min et max de chaque colonne de pixels si la série est monotone en x et très dense
    bool monotone = true;
    for (size_t i = 1; i < s.x.size() && monotone; ++i) monotone = s.x[i] >= s.x[i - 1];
    QPolygonF poly;
    if (monotone && s.x.size() > static_cast<size_t>(3 * zone_.width())) {
      int col = INT32_MIN;
      double ymin = 0, ymax = 0, yprem = 0, yder = 0;
      auto vider = [&](int c) {
        if (c == INT32_MIN) return;
        poly << QPointF(c, yprem);
        if (ymin != yprem && ymin != yder) poly << QPointF(c, ymin);
        if (ymax != yprem && ymax != yder) poly << QPointF(c, ymax);
        poly << QPointF(c, yder);
      };
      for (size_t i = 0; i < s.x.size(); ++i) {
        if (!std::isfinite(s.y[i]) || (yLog_ && s.y[i] <= 0)) continue;
        const int c = static_cast<int>(std::floor(pixelX(s.x[i])));
        const double py = pixelY(s.y[i]);
        if (c != col) {
          vider(col);
          col = c;
          ymin = ymax = yprem = yder = py;
        } else {
          ymin = std::min(ymin, py);
          ymax = std::max(ymax, py);
          yder = py;
        }
      }
      vider(col);
    } else {
      poly.reserve(static_cast<int>(s.x.size()));
      for (size_t i = 0; i < s.x.size(); ++i) {
        if (!std::isfinite(s.x[i]) || !std::isfinite(s.y[i])) continue;
        if ((xLog_ && s.x[i] <= 0) || (yLog_ && s.y[i] <= 0)) continue;
        poly << QPointF(pixelX(s.x[i]), pixelY(s.y[i]));
      }
    }
    points_ += poly.size();
    if (s.zone && poly.size() > 1) {
      QPolygonF z = poly;
      z << QPointF(poly.last().x(), zone_.bottom()) << QPointF(poly.first().x(), zone_.bottom());
      QColor c = s.couleur;
      c.setAlphaF(0.10f);
      p->setPen(Qt::NoPen);
      p->setBrush(c);
      p->drawPolygon(z);
      p->setBrush(Qt::NoBrush);
    }
    QPen pen(s.couleur, s.largeur, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin);
    if (s.pointille) pen.setDashPattern({3, 3});
    p->setPen(pen);
    if (s.points) {
      p->setBrush(s.couleur);
      for (const QPointF& q : poly) p->drawEllipse(q, s.largeur + 1, s.largeur + 1);
      p->setBrush(Qt::NoBrush);
    } else {
      p->drawPolyline(poly);
    }
  }
  p->restore();

  // Marqueurs
  for (const QVariant& v : marqueurs_) {
    const QVariantMap m = v.toMap();
    const double x = m.value("x").toDouble(), y = m.value("y").toDouble();
    if (!std::isfinite(x) || !std::isfinite(y)) continue;
    const QPointF q(pixelX(x), pixelY(y));
    const QColor c = m.value("couleur", couleurTexte_).value<QColor>();
    p->setPen(QPen(c, 2));
    p->setBrush(m.value("plein", false).toBool() ? QBrush(c) : QBrush(couleurFond_.alpha() ? couleurFond_ : Qt::white));
    p->drawEllipse(q, 5, 5);
    const QString t = m.value("texte").toString();
    if (!t.isEmpty()) {
      p->setPen(c);
      const double w = fm.horizontalAdvance(t);
      const double xt = q.x() + 8 + w > zone_.right() ? q.x() - 8 - w : q.x() + 8;
      p->drawText(QPointF(xt, q.y() - 6), t);
    }
  }
  dureeMs_ = chrono.nsecsElapsed() / 1e6;
}

// ---------------------------------------------------------------------------------------------------------------
// Carte

Carte::Carte(QQuickItem* parent) : QQuickPaintedItem(parent) {
  connect(this, &Carte::modifie, this, [this]() { update(); });
}

void Carte::setChamp(const QVariantMap& c) {
  champ_ = c;
  v_ = versVecteur(c.value("valeurs"));
  t_ = versVecteur(c.value("t"));
  h0_ = versVecteur(c.value("h0"));
  lignes_ = c.value("lignes").toInt();
  colonnes_ = c.value("colonnes").toInt();
  preparer();
  emit modifie();
}

void Carte::preparer() {
  lo_ = std::isfinite(vMin_) ? vMin_ : champ_.value("min").toDouble();
  hi_ = std::isfinite(vMax_) ? vMax_ : champ_.value("max").toDouble();
  if (centre_) {
    const double a = std::max(std::abs(lo_), std::abs(hi_));
    lo_ = -a;
    hi_ = a;
  }
  if (!(hi_ > lo_)) hi_ = lo_ + 1;
}

double Carte::pixelT(double t) const {
  if (t_.size() < 2) return 0;
  // abscisse par instantané (le temps n'est pas linéaire : la charge, rapide, occupe la place qu'elle mérite)
  auto it = std::lower_bound(t_.begin(), t_.end(), t);
  double k = static_cast<double>(it - t_.begin());
  if (it != t_.begin() && it != t_.end() && *it != *(it - 1)) k = (k - 1) + (t - *(it - 1)) / (*it - *(it - 1));
  return k / static_cast<double>(t_.size() - 1) * width();
}

double Carte::tempsPixel(double px) const {
  if (t_.empty()) return 0;
  const double k = std::clamp(px / std::max(1.0, width()), 0.0, 1.0) * static_cast<double>(t_.size() - 1);
  const size_t i = static_cast<size_t>(std::floor(k));
  if (i + 1 >= t_.size()) return t_.back();
  return t_[i] + (k - static_cast<double>(i)) * (t_[i + 1] - t_[i]);
}

void Carte::paint(QPainter* p) {
  preparer();
  if (lignes_ < 1 || colonnes_ < 1 || static_cast<int>(v_.size()) < lignes_ * colonnes_) return;
  const int W = std::max(1, static_cast<int>(width())), H = std::max(1, static_cast<int>(height()));
  QImage img(W, H, QImage::Format_RGB32);
  // bords des couches (couche 0 en bas)
  std::vector<double> bord(static_cast<size_t>(colonnes_) + 1, 0.0);
  double tot = 0;
  for (int j = 0; j < colonnes_; ++j) tot += (static_cast<int>(h0_.size()) == colonnes_ ? h0_[j] : 1.0);
  double acc = 0;
  for (int j = 0; j < colonnes_; ++j) {
    acc += (static_cast<int>(h0_.size()) == colonnes_ ? h0_[j] : 1.0);
    bord[static_cast<size_t>(j) + 1] = acc / tot;
  }
  std::vector<int> couche(static_cast<size_t>(H));
  for (int y = 0; y < H; ++y) {
    const double f = 1.0 - (y + 0.5) / H;
    int j = static_cast<int>(std::upper_bound(bord.begin(), bord.end(), f) - bord.begin()) - 1;
    couche[static_cast<size_t>(y)] = std::clamp(j, 0, colonnes_ - 1);
  }
  for (int x = 0; x < W; ++x) {
    const int i = std::clamp(static_cast<int>((x + 0.5) / W * lignes_), 0, lignes_ - 1);
    for (int y = 0; y < H; ++y) {
      const double v = v_[static_cast<size_t>(i) * colonnes_ + couche[static_cast<size_t>(y)]];
      img.setPixel(x, y, Echelles::couleur(palette_, (v - lo_) / (hi_ - lo_), sombre_).rgb());
    }
  }
  p->drawImage(QRectF(0, 0, width(), height()), img);
}
