#pragma once
// Tracés : Courbe (polylignes, axes, bandes, marqueurs) et Carte (carte espace-temps d'une grandeur par couche).
// Dessinés en C++ (QQuickPaintedItem) ; le curseur et les étiquettes mobiles sont des éléments QML posés dessus,
// placés avec pixelX/pixelY, si bien que déplacer le curseur ne redessine pas les courbes.
// Réduction au pixel : au-delà de 3 points par colonne de pixels, on garde le min et le max de chaque colonne.
#include <QColor>
#include <QFont>
#include <QImage>
#include <QQuickPaintedItem>
#include <QVariant>
#include <QtQml/qqmlregistration.h>

#include <vector>

namespace Echelles {
// t ∈ [0, 1] → couleur de la palette (chaleur, eau, bois, meca, memoire, divergent) dans le thème clair ou sombre
QColor couleur(const QString& palette, double t, bool sombre);
// Graduations « rondes » entre a et b (au plus n environ)
std::vector<double> graduations(double a, double b, int n);
QString texteGraduation(double v, double pas);
}  // namespace Echelles

class Courbe : public QQuickPaintedItem {
  Q_OBJECT
  QML_ELEMENT
  Q_PROPERTY(QVariantList series READ series WRITE setSeries NOTIFY modifie)
  Q_PROPERTY(QVariantList bandes MEMBER bandes_ NOTIFY modifie)     // {x0, x1, couleur, texte}
  Q_PROPERTY(QVariantList marqueurs MEMBER marqueurs_ NOTIFY modifie)  // {x, y, couleur, texte, plein}
  Q_PROPERTY(QVariantList lignesH MEMBER lignesH_ NOTIFY modifie)   // {y, couleur, texte, pointille}
  Q_PROPERTY(double xMin MEMBER xMin_ NOTIFY modifie)
  Q_PROPERTY(double xMax MEMBER xMax_ NOTIFY modifie)
  Q_PROPERTY(double yMin MEMBER yMin_ NOTIFY modifie)
  Q_PROPERTY(double yMax MEMBER yMax_ NOTIFY modifie)
  Q_PROPERTY(bool xLog MEMBER xLog_ NOTIFY modifie)
  Q_PROPERTY(bool yLog MEMBER yLog_ NOTIFY modifie)
  Q_PROPERTY(QString titreX MEMBER titreX_ NOTIFY modifie)
  Q_PROPERTY(QString titreY MEMBER titreY_ NOTIFY modifie)
  Q_PROPERTY(QColor couleurTexte MEMBER couleurTexte_ NOTIFY modifie)
  Q_PROPERTY(QColor couleurGrille MEMBER couleurGrille_ NOTIFY modifie)
  Q_PROPERTY(QColor couleurFond MEMBER couleurFond_ NOTIFY modifie)
  Q_PROPERTY(QFont police MEMBER police_ NOTIFY modifie)
  Q_PROPERTY(int nGraduationsX MEMBER nGradX_ NOTIFY modifie)
  Q_PROPERTY(int nGraduationsY MEMBER nGradY_ NOTIFY modifie)
  // Zone de tracé (pixels) et bornes effectives, pour placer les éléments QML
  Q_PROPERTY(QRectF zone READ zone NOTIFY geometrieChange)
  Q_PROPERTY(double x0 READ x0 NOTIFY geometrieChange)
  Q_PROPERTY(double x1 READ x1 NOTIFY geometrieChange)
  Q_PROPERTY(double y0 READ y0 NOTIFY geometrieChange)
  Q_PROPERTY(double y1 READ y1 NOTIFY geometrieChange)
  Q_PROPERTY(int pointsDessines READ pointsDessines NOTIFY geometrieChange)
  Q_PROPERTY(double dureeDessinMs READ dureeDessinMs NOTIFY geometrieChange)

 public:
  explicit Courbe(QQuickItem* parent = nullptr);
  void paint(QPainter* p) override;

  QVariantList series() const { return series_; }
  void setSeries(const QVariantList& s);
  QRectF zone() const { return zone_; }
  double x0() const { return bx0_; }
  double x1() const { return bx1_; }
  double y0() const { return by0_; }
  double y1() const { return by1_; }
  int pointsDessines() const { return points_; }
  double dureeDessinMs() const { return dureeMs_; }

  Q_INVOKABLE double pixelX(double x) const;
  Q_INVOKABLE double pixelY(double y) const;
  Q_INVOKABLE double valeurX(double px) const;
  Q_INVOKABLE double valeurY(double py) const;
  // Valeur d'une série à l'abscisse x (interpolation linéaire de l'affichage ; NaN hors de la série)
  Q_INVOKABLE double valeurSerie(int i, double x) const;

 signals:
  void modifie();
  void geometrieChange();

 protected:
  void geometryChange(const QRectF& n, const QRectF& o) override;

 private:
  struct S {
    std::vector<double> x, y;
    QColor couleur;
    double largeur = 2;
    bool pointille = false, zone = false, points = false;
  };
  void bornes();
  double tx(double x) const;
  double ty(double y) const;
  QVariantList series_, bandes_, marqueurs_, lignesH_;
  std::vector<S> s_;
  double xMin_ = NAN, xMax_ = NAN, yMin_ = NAN, yMax_ = NAN;
  bool xLog_ = false, yLog_ = false;
  QString titreX_, titreY_;
  QColor couleurTexte_{0x5b, 0x56, 0x50}, couleurGrille_{0xe7, 0xe1, 0xd8}, couleurFond_{Qt::transparent};
  QFont police_;
  int nGradX_ = 6, nGradY_ = 5;
  QRectF zone_;
  double bx0_ = 0, bx1_ = 1, by0_ = 0, by1_ = 1;
  int points_ = 0;
  double dureeMs_ = 0;
};

class Carte : public QQuickPaintedItem {
  Q_OBJECT
  QML_ELEMENT
  Q_PROPERTY(QVariantMap champ READ champ WRITE setChamp NOTIFY modifie)  // sortie de Simu.champ()
  Q_PROPERTY(QString palette MEMBER palette_ NOTIFY modifie)
  Q_PROPERTY(bool sombre MEMBER sombre_ NOTIFY modifie)
  Q_PROPERTY(double vMin MEMBER vMin_ NOTIFY modifie)  // NaN : min du champ
  Q_PROPERTY(double vMax MEMBER vMax_ NOTIFY modifie)
  Q_PROPERTY(bool centre MEMBER centre_ NOTIFY modifie)  // palette divergente centrée sur 0
  Q_PROPERTY(double vMinEffectif READ vMinEffectif NOTIFY modifie)
  Q_PROPERTY(double vMaxEffectif READ vMaxEffectif NOTIFY modifie)
  Q_PROPERTY(double tMax READ tMax NOTIFY modifie)

 public:
  explicit Carte(QQuickItem* parent = nullptr);
  void paint(QPainter* p) override;
  QVariantMap champ() const { return champ_; }
  void setChamp(const QVariantMap& c);
  double vMinEffectif() const { return lo_; }
  double vMaxEffectif() const { return hi_; }
  double tMax() const { return t_.empty() ? 0 : t_.back(); }
  Q_INVOKABLE double pixelT(double t) const;  // abscisse d'un temps
  Q_INVOKABLE double tempsPixel(double px) const;

 signals:
  void modifie();

 private:
  void preparer();
  QVariantMap champ_;
  QString palette_ = QStringLiteral("chaleur");
  bool sombre_ = false, centre_ = false;
  double vMin_ = NAN, vMax_ = NAN, lo_ = 0, hi_ = 1;
  std::vector<double> v_, t_, h0_;
  int lignes_ = 0, colonnes_ = 0;
};
