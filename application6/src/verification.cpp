#include "verification.h"

#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <mutex>
#include <thread>

#include "chemins.h"
#include "densif6/evaluation.hpp"
#include "densif6/physique.hpp"
#include "donnees.h"

using namespace densif6;

namespace Verification {

int verifier(FILE* o) {
  Donnees* d = Donnees::instance();
  std::fprintf(o, "densif %s\ncontenu : %s\n", qPrintable(d->versionApplication()), qPrintable(d->dossierContenu()));
  if (!d->charge()) {
    std::fprintf(o, "ÉCHEC : %s\n", qPrintable(d->erreur()));
    return 1;
  }
  std::fprintf(o, "modèle %s · contenu %s · %lld essais · %lld stations · %lld sources · %lld symboles\n",
               qPrintable(d->versionModele()), qPrintable(d->versionContenu()),
               static_cast<long long>(d->essais().size()), static_cast<long long>(d->stations().size()),
               static_cast<long long>(d->sources().size()), static_cast<long long>(d->glossaire().size()));
  int erreurs = 0;
  // équations et figures citées par le document
  std::function<void(const QVariantList&)> parcourir = [&](const QVariantList& blocs) {
    for (const QVariant& b : blocs) {
      const QVariantMap m = b.toMap();
      if (m.value("type") == "equation") {
        for (bool s : {false, true}) {
          const QString f = QDir(d->dossierContenu())
                                .filePath("equations/" + m.value("id").toString() + (s ? "_sombre.svg" : "_clair.svg"));
          if (!QFile::exists(f)) {
            std::fprintf(o, "  manque : %s\n", qPrintable(f));
            ++erreurs;
          }
        }
      }
      if (m.contains("image")) {
        const QString f = QDir(d->dossierContenu()).filePath("parcours/figures/" + m.value("image").toString());
        if (!QFile::exists(f)) {
          std::fprintf(o, "  manque : %s\n", qPrintable(f));
          ++erreurs;
        }
      }
      parcourir(m.value("blocs").toList());
    }
  };
  for (const QVariant& s : d->sections()) parcourir(s.toMap().value("blocs").toList());
  // une simulation
  const Essai* e = d->essai("D8a.2");
  if (!e) e = &d->base().essais.front();
  QElapsedTimer t;
  t.start();
  try {
    const Resultat r = simuler(*d->modele(), *e);
    std::fprintf(o, "simulation %s : %zu pas en %.3f s · épaisseur après sortie %.4f mm\n", e->code.c_str(),
                 r.t.size(), t.elapsed() / 1000.0, r.epaisseur_apres_mm());
  } catch (const std::exception& ex) {
    std::fprintf(o, "ÉCHEC de la simulation : %s\n", ex.what());
    ++erreurs;
  }
  std::fprintf(o, erreurs ? "ÉCHEC : %d problème(s)\n" : "OK\n", erreurs);
  return erreurs ? 1 : 0;
}

int nonRegression(FILE* o) {
  Donnees* d = Donnees::instance();
  if (!d->charge()) {
    std::fprintf(o, "ÉCHEC : %s\n", qPrintable(d->erreur()));
    return 1;
  }
  QFile f(QDir(d->dossierContenu()).filePath("references/references.json"));
  if (!f.open(QIODevice::ReadOnly)) {
    std::fprintf(o, "ÉCHEC : références absentes (%s)\n", qPrintable(f.fileName()));
    return 1;
  }
  const QJsonObject ref = QJsonDocument::fromJson(f.readAll()).object();
  const QJsonArray pieces = ref.value("pieces").toArray();
  const double tolS = ref.value("tolerances").toObject().value("sigma_relative_au_max").toDouble(1e-3);
  const double tolE = ref.value("tolerances").toObject().value("epaisseur_mm").toDouble(1e-3);
  std::shared_ptr<const Modele> m = d->modeleReference();
  std::fprintf(o, "non-régression : %lld pièces contre le Python %s (Δσ ≤ %g σmax, épaisseurs ≤ %g mm)\n",
               static_cast<long long>(pieces.size()), qPrintable(ref.value("version_reference").toString()), tolS, tolE);
  struct Ligne {
    std::string code;
    double ds = NAN, de = NAN, di = NAN, dd = NAN;
    bool ok = false;
    std::string erreur;
  };
  std::vector<Ligne> L(static_cast<size_t>(pieces.size()));
  std::atomic<int> suivant{0};
  QElapsedTimer chrono;
  chrono.start();
  auto travail = [&]() {
    for (;;) {
      const int i = suivant++;
      if (i >= pieces.size()) return;
      const QJsonObject p = pieces.at(i).toObject();
      Ligne& l = L[static_cast<size_t>(i)];
      l.code = p.value("code").toString().toStdString();
      const Essai* e = d->essai(l.code);
      if (!e) {
        l.erreur = "essai absent du contenu";
        continue;
      }
      try {
        const Resultat r = simuler(*m, *e);
        std::vector<double> tr, sr;
        for (const auto& v : p.value("t").toArray()) tr.push_back(v.toDouble());
        for (const auto& v : p.value("sigma").toArray()) sr.push_back(v.toDouble());
        double smax = 1e-9, ds = 0;
        for (double s : sr) smax = std::max(smax, s);
        for (size_t k = 0; k < tr.size(); ++k) ds = std::max(ds, std::abs(interp(tr[k], r.t.data(), r.sigma_MPa.data(), r.t.size()) - sr[k]));
        l.ds = ds / smax;
        const Resultat::Ouverture ov = r.ouverture(e->aire0_mm2());
        l.de = std::abs(ov.e_apres_mm - p.value("e_apres_mm").toDouble());
        l.di = std::abs(ov.instantane_mm - p.value("instantane_mm").toDouble());
        l.dd = std::abs(ov.differe_mm - p.value("differe_mm").toDouble());
        l.ok = l.ds <= tolS && l.de <= tolE && l.di <= tolE && l.dd <= tolE;
      } catch (const std::exception& ex) {
        l.erreur = ex.what();
      }
    }
  };
  std::vector<std::thread> fils;
  for (int k = 0; k < std::max(1, n_coeurs()); ++k) fils.emplace_back(travail);
  for (auto& t : fils) t.join();
  int echecs = 0;
  double pire = 0, pireE = 0;
  for (const Ligne& l : L) {
    if (!l.ok) {
      ++echecs;
      std::fprintf(o, "  ÉCHEC %s : Δσ/σmax %.3g · Δe %.3g mm · Δinst %.3g · Δdiff %.3g %s\n", l.code.c_str(), l.ds,
                   l.de, l.di, l.dd, l.erreur.c_str());
    }
    if (std::isfinite(l.ds)) pire = std::max(pire, l.ds);
    if (std::isfinite(l.de)) pireE = std::max({pireE, l.de, l.di, l.dd});
  }
  std::fprintf(o, "pire écart : Δσ/σmax = %.3g ; épaisseurs %.3g mm ; %.1f s\n", pire, pireE, chrono.elapsed() / 1000.0);
  std::fprintf(o, echecs ? "ÉCHEC : %d pièce(s)\n" : "OK : toutes les pièces dans les tolérances\n", echecs);
  return echecs ? 1 : 0;
}

}  // namespace Verification
