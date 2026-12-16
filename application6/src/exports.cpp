#include "exports.h"

#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QPageSize>
#include <QPainter>
#include <QPdfWriter>
#include <QQmlEngine>
#include <QStandardPaths>
#include <QTextStream>
#include <QUrl>

#include <cmath>

#include "conversion.h"
#include "donnees.h"
#include "simu.h"
#include "sortie_simu.h"
#include "traces.h"

using namespace densif6;

Exports* Exports::create(QQmlEngine*, QJSEngine*) {
  static Exports* e = new Exports();
  QJSEngine::setObjectOwnership(e, QJSEngine::CppOwnership);
  return e;
}

QString Exports::cheminLocal(const QString& url) const {
  const QUrl u(url);
  return u.isLocalFile() ? u.toLocalFile() : url;
}

QString Exports::dossierDocuments() const {
  return QUrl::fromLocalFile(QStandardPaths::writableLocation(QStandardPaths::DocumentsLocation)).toString();
}

namespace {
QString n(double x, int chiffres = 10) { return std::isfinite(x) ? QString::number(x, 'g', chiffres) : QString(); }

QString entete(const SortieSimu& s) {
  const Essai& e = s.essai;
  Donnees* d = Donnees::instance();
  QString t = QStringLiteral("# densif %1 · modèle %2 · %3\n").arg(d->versionApplication(), d->versionModele(),
                                                                       QDateTime::currentDateTime().toString(Qt::ISODate));
  t += QStringLiteral("# pièce : %1 (%2)\n").arg(qs(etiquette(e, false)), qs(e.code));
  t += QStringLiteral("# e0 = %1 mm ; L0 = %2 mm ; W0 = %3 mm ; rho0 = %4 kg/m3 ; M0 = %5 % ; T plateaux = %6 °C ; "
                      "T initiale = %7 °C ; v = %8 mm/min ; maintien = %9 min\n")
           .arg(n(e.e0_mm), n(e.L0_mm), n(e.W0_mm), n(e.rho0 ? *e.rho0 : NAN), n(e.M0_pct ? *e.M0_pct : NAN),
                n(e.T_plateaux_C), n(e.T_initiale_C), n(e.v_mm_min), n(e.t_maintien_min));
  if (d->nModifications()) t += QStringLiteral("# constantes ou options modifiées par l'utilisateur : %1\n").arg(d->nModifications());
  return t;
}
}  // namespace

QString Exports::csvSimulation(Simu* simu, const QString& url) const {
  if (!simu || !simu->sortie() || !simu->sortie()->r) return QStringLiteral("Aucun résultat à exporter.");
  const SortieSimu& s = *simu->sortie();
  const Resultat& r = *s.r;
  QFile f(cheminLocal(url));
  if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate)) return QStringLiteral("Écriture impossible : ") + f.fileName();
  QTextStream o(&f);
  o.setEncoding(QStringConverter::Utf8);
  o << entete(s);
  o << "t (s);segment;course traverse (mm);course bois (mm);sigma (MPa);T face (°C);T coeur (°C);M moyenne (%)\n";
  const size_t N = static_cast<size_t>(r.N);
  for (size_t k = 0; k < r.t.size(); ++k) {
    double mm = NAN, tf = NAN, tc = NAN;
    if (N && (k + 1) * N <= r.T.size()) {
      tf = r.T[k * N];
      tc = r.T[k * N + N / 2];
      double a = 0, w = 0;
      for (size_t i = 0; i < N; ++i) a += r.M[k * N + i] * r.h0_mm[i], w += r.h0_mm[i];
      mm = 100 * a / w;
    }
    o << n(r.t[k]) << ';' << nom_segment(r.types[static_cast<size_t>(r.iseg[k])]) << ';' << n(r.course_mm[k]) << ';'
      << n(r.course_bois_mm[k]) << ';' << n(r.sigma_MPa[k]) << ';' << n(tf) << ';' << n(tc) << ';' << n(mm) << '\n';
  }
  return {};
}

namespace {
void tracer(QPainter& p, const QRectF& z, const QString& titre, const QString& tx, const QString& ty,
            const std::vector<std::pair<std::vector<double>, std::vector<double>>>& series,
            const std::vector<QColor>& couleurs, const QFont& police) {
  double ax = INFINITY, bx = -INFINITY, ay = 0, by = -INFINITY;
  for (const auto& s : series)
    for (size_t i = 0; i < s.first.size(); ++i)
      if (std::isfinite(s.first[i]) && std::isfinite(s.second[i]))
        ax = std::min(ax, s.first[i]), bx = std::max(bx, s.first[i]), ay = std::min(ay, s.second[i]),
        by = std::max(by, s.second[i]);
  if (!std::isfinite(ax) || bx <= ax || by <= ay) return;
  p.setFont(police);
  const QFontMetricsF fm(police, p.device());
  const QRectF c(z.left() + fm.horizontalAdvance("00000"), z.top() + 2 * fm.height(),
                 z.width() - fm.horizontalAdvance("00000") - 10, z.height() - 4.5 * fm.height());
  auto X = [&](double x) { return c.left() + (x - ax) / (bx - ax) * c.width(); };
  auto Y = [&](double y) { return c.bottom() - (y - ay) / (by - ay) * c.height(); };
  p.setPen(Qt::black);
  QFont gras = police;
  gras.setBold(true);
  p.setFont(gras);
  p.drawText(QPointF(z.left(), z.top() + fm.ascent()), titre);
  p.setFont(police);
  p.setPen(QColor("#5b5650"));
  const auto gy = Echelles::graduations(ay, by, 5), gx = Echelles::graduations(ax, bx, 6);
  for (double y : gy) {
    p.setPen(QPen(QColor("#e7e1d8"), 0));
    p.drawLine(QPointF(c.left(), Y(y)), QPointF(c.right(), Y(y)));
    p.setPen(QColor("#5b5650"));
    p.drawText(QRectF(z.left(), Y(y) - fm.height() / 2, c.left() - z.left() - 4, fm.height()),
               Qt::AlignRight | Qt::AlignVCenter, Echelles::texteGraduation(y, gy.size() > 1 ? gy[1] - gy[0] : 1));
  }
  for (double x : gx)
    p.drawText(QRectF(X(x) - 40, c.bottom() + 2, 80, fm.height()), Qt::AlignHCenter,
               Echelles::texteGraduation(x, gx.size() > 1 ? gx[1] - gx[0] : 1));
  p.drawText(QRectF(c.left(), c.bottom() + fm.height() + 2, c.width(), fm.height()), Qt::AlignRight, tx);
  p.drawText(QPointF(z.left(), c.top() - 4), ty);
  for (size_t k = 0; k < series.size(); ++k) {
    QPolygonF poly;
    for (size_t i = 0; i < series[k].first.size(); ++i)
      if (std::isfinite(series[k].second[i])) poly << QPointF(X(series[k].first[i]), Y(series[k].second[i]));
    p.setPen(QPen(couleurs[k], 1.4));
    p.drawPolyline(poly);
  }
}
}  // namespace

QString Exports::pdfSimulation(Simu* simu, const QString& url) const {
  if (!simu || !simu->sortie() || !simu->sortie()->r) return QStringLiteral("Aucun résultat à exporter.");
  const SortieSimu& s = *simu->sortie();
  const Essai& e = s.essai;
  QPdfWriter w(cheminLocal(url));
  w.setPageSize(QPageSize(QPageSize::A4));
  w.setResolution(300);
  w.setTitle(QStringLiteral("densif — ") + qs(etiquette(e, false)));
  w.setCreator(QStringLiteral("densif ") + Donnees::instance()->versionApplication());
  QPainter p;
  if (!p.begin(&w)) return QStringLiteral("Écriture impossible : ") + cheminLocal(url);
  const double W = w.width(), mm = w.resolution() / 25.4;
  QFont titre(QStringLiteral("Inter Display"));
  titre.setPointSizeF(16);
  QFont police(QStringLiteral("Inter"));
  police.setPointSizeF(8.5);
  double y = 0;
  p.setFont(titre);
  p.drawText(QPointF(0, y + 8 * mm), QStringLiteral("Que prévoit le modèle pour ces conditions ?"));
  y += 14 * mm;
  p.setFont(police);
  const QVariantMap R = simu->resume();
  const QStringList lignes = {
      QStringLiteral("Pièce : %1 (%2)").arg(qs(etiquette(e, false)), qs(e.code)),
      QStringLiteral("e0 %1 mm · L0 %2 mm · W0 %3 mm · ρ0 %4 kg/m³ · M0 %5 % · plateaux %6 °C · pièce %7 °C · %8 mm/min · "
                     "maintien %9 min")
          .arg(n(e.e0_mm, 4), n(e.L0_mm, 4), n(e.W0_mm, 4), n(e.rho0 ? *e.rho0 : NAN, 4), n(e.M0_pct ? *e.M0_pct : NAN, 3),
               n(e.T_plateaux_C, 4), n(e.T_initiale_C, 4), n(e.v_mm_min, 3), n(e.t_maintien_min, 3)),
      QStringLiteral("Contrainte en fin de charge : %1 MPa%2")
          .arg(n(R.value("sigmaFinCharge").toDouble(), 3),
               R.contains("sigmaFinChargeMesure")
                   ? QStringLiteral(" · mesurée %1 MPa (%2)").arg(n(R.value("sigmaFinChargeMesure").toDouble(), 3),
                                                                 R.value("mesureCode").toString())
                   : QString()),
      R.contains("eApres") ? QStringLiteral("Épaisseur après sortie : %1 ± %2 mm%3")
                                 .arg(n(R.value("eApres").toDouble(), 3), n(R.value("demiLargeur").toDouble(), 2),
                                      R.contains("eApresMesure")
                                          ? QStringLiteral(" · mesurée %1 mm").arg(n(R.value("eApresMesure").toDouble(), 3))
                                          : QString())
                           : QString(),
      QStringLiteral("Modèle %1 · application %2 · %3 pas de temps · %4")
          .arg(Donnees::instance()->versionModele(), Donnees::instance()->versionApplication(),
               n(R.value("nPas").toDouble(), 6),
               Donnees::instance()->nModifications() ? QStringLiteral("constantes ou options modifiées")
                                                     : QStringLiteral("constantes de référence")),
  };
  const QFontMetricsF fm(police, &w);
  for (const QString& l : lignes) {
    if (l.isEmpty()) continue;
    p.drawText(QPointF(0, y + fm.ascent()), l);
    y += fm.height() * 1.35;
  }
  y += 4 * mm;
  std::vector<double> ep, sp;
  s.r->charge(ep, sp);
  std::vector<std::pair<std::vector<double>, std::vector<double>>> sc = {{ep, sp}};
  std::vector<QColor> cc = {QColor("#1c1915")};
  const Essai* me = Donnees::instance()->essai(R.value("mesureCode").toString().toStdString());
  if (me && me->mesure && !me->mesure->charge_eps.empty()) {
    sc.push_back({me->mesure->charge_eps, me->mesure->charge_sigma});
    cc.push_back(QColor("#2563c9"));
  }
  const double h = 80 * mm;
  tracer(p, QRectF(0, y, W, h), QStringLiteral("Charge : σ(ε) — noir : prévision ; bleu : mesure"),
         QStringLiteral("écrasement ε"), QStringLiteral("σ (MPa)"), sc, cc, police);
  y += h + 6 * mm;
  if (s.r->a_segment(MAINTIEN)) {
    std::vector<double> tm, sm;
    s.r->maintien(tm, sm);
    const double s0 = sm.empty() ? 1 : sm[0];
    for (double& v : sm) v /= s0;
    std::vector<std::pair<std::vector<double>, std::vector<double>>> sr = {{tm, sm}};
    std::vector<QColor> cr = {QColor("#1c1915")};
    if (me && me->mesure && me->mesure->a_maintien) {
      sr.push_back({me->mesure->maintien_t, me->mesure->maintien_r});
      cr.push_back(QColor("#2563c9"));
    }
    tracer(p, QRectF(0, y, W, h), QStringLiteral("Maintien : σ / σ(fin de charge)"),
           QStringLiteral("temps de maintien (s)"), QStringLiteral("σ / σ fin de charge"), sr, cr, police);
  }
  p.end();
  return {};
}
