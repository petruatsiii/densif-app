#include "outils.h"

#include <QElapsedTimer>
#include <QFile>
#include <QMetaObject>
#include <QQmlEngine>
#include <QTextStream>
#include <QUrl>

#include <cmath>

#include "conversion.h"
#include "densif6/ablation.hpp"
#include "densif6/calibration.hpp"
#include "donnees.h"

using namespace densif6;

namespace {

QVariant opt(const std::optional<double>& x) { return x ? nombreOuNul(*x) : QVariant(); }

QVariantMap versMap(const LigneEvaluation& l) {
  QVariantMap m;
  m["code"] = qs(l.code);
  m["conditions"] = qs(l.conditions);
  m["H"] = qs(l.H);
  m["phase"] = qs(l.phase);
  m["T"] = l.T;
  m["v"] = l.v_mm_min;
  m["tMaintien"] = l.t_maintien_min;
  m["M0"] = nombreOuNul(l.M0);
  m["replicat"] = opt(l.replicat);
  m["pli"] = qs(l.pli);
  m["rmsCourbe"] = nombreOuNul(l.rms_log);
  m["biaisCourbe"] = nombreOuNul(l.biais_log);
  m["rmsMaintien"] = nombreOuNul(l.maintien_rms);
  m["biaisMaintien"] = nombreOuNul(l.maintien_biais);
  m["ePrevu"] = nombreOuNul(l.e_apres_prevu_mm);
  m["eMesure"] = opt(l.e_apres_mesure_mm);
  m["ecart"] = opt(l.ecart_mm);
  m["instantanePrevu"] = nombreOuNul(l.instantane_prevu_mm);
  m["instantaneMesure"] = opt(l.instantane_mesure_mm);
  m["differePrevu"] = nombreOuNul(l.differe_prevu_mm);
  m["differeMesure"] = opt(l.differe_mesure_mm);
  m["suiviRms"] = opt(l.suivi_rms_mm);
  m["remonteeRms"] = opt(l.remontee_rms_log);
  return m;
}

QVariantList versListe(const std::vector<LigneEvaluation>& v) {
  QVariantList l;
  for (const auto& x : v) l << versMap(x);
  return l;
}

QVariantMap versMap(const Synthese& s) {
  QVariantMap m;
  m["n"] = s.n;
  m["courbe"] = nombreOuNul(s.courbe_rms_log);
  m["courbeBiais"] = nombreOuNul(s.courbe_biais_log);
  m["maintien"] = nombreOuNul(s.maintien_rms);
  m["eApres"] = nombreOuNul(s.e_apres_rms_mm);
  m["eApresBiais"] = nombreOuNul(s.e_apres_biais_mm);
  m["instantane"] = nombreOuNul(s.instantane_rms_mm);
  m["differe"] = nombreOuNul(s.differe_rms_mm);
  m["suivi"] = nombreOuNul(s.suivi_rms_mm);
  m["remontee"] = nombreOuNul(s.remontee_rms_log);
  m["eauBiais"] = nombreOuNul(s.eau_biais_pts);
  m["eau"] = nombreOuNul(s.eau_rms_pts);
  QVariantList f;
  for (int k = 0; k < N_CRITERES; ++k) {
    QVariantMap c;
    c["nom"] = QString::fromUtf8(noms_criteres()[static_cast<size_t>(k)]);
    c["rms"] = nombreOuNul(s.forme[static_cast<size_t>(k)].rms);
    c["biais"] = nombreOuNul(s.forme[static_cast<size_t>(k)].biais);
    c["n"] = s.forme[static_cast<size_t>(k)].n;
    c["log"] = critere_log(k);
    f << c;
  }
  m["forme"] = f;
  return m;
}

QVariantMap versMap(const Planchers& p) {
  QVariantMap m;
  m["courbe"] = nombreOuNul(p.courbe_rms_log);
  m["maintien"] = nombreOuNul(p.maintien_rms);
  m["eApres"] = nombreOuNul(p.e_apres_rms_mm);
  m["dispersion"] = nombreOuNul(p.e_apres_dispersion_mm);
  m["instantane"] = nombreOuNul(p.instantane_rms_mm);
  m["differe"] = nombreOuNul(p.differe_rms_mm);
  return m;
}

QVariantMap versMap(const std::map<std::string, double>& p) {
  QVariantMap m;
  for (const auto& kv : p) m[qs(kv.first)] = nombreOuNul(kv.second);
  return m;
}

QVariantList matrice(const std::vector<std::vector<double>>& c) {
  QVariantList l;
  for (const auto& r : c) {
    QVariantList x;
    for (double v : r) x << nombreOuNul(v);
    l << QVariant(x);
  }
  return l;
}

QVariantMap versMap(const ResultatCalibration& R) {
  QVariantMap m;
  m["params"] = versMap(R.params);
  QVariantList et;
  for (const auto& e : R.etapes) {
    QVariantMap x;
    x["tour"] = e.tour;
    x["etape"] = qs(e.etape);
    QVariantList n;
    for (const auto& s : e.noms) n << qs(s);
    x["noms"] = n;
    x["params"] = versMap(e.params);
    x["incertitude"] = versMap(e.incertitude_rel);
    x["correlation"] = matrice(e.correlation);
    x["rms"] = nombreOuNul(e.rms);
    QVariantList b;
    for (const auto& s : e.en_butee) b << qs(s);
    x["enButee"] = b;
    x["nPieces"] = e.n_pieces;
    x["evaluations"] = e.evaluations;
    et << x;
  }
  m["etapes"] = et;
  return m;
}

}  // namespace

Outils* Outils::instance() {
  static Outils* o = new Outils();
  return o;
}

Outils* Outils::create(QQmlEngine*, QJSEngine*) {
  Outils* o = instance();
  QJSEngine::setObjectOwnership(o, QJSEngine::CppOwnership);
  return o;
}

Outils::Outils(QObject* parent) : QObject(parent) {
  sonde_.setInterval(150);
  connect(&sonde_, &QTimer::timeout, this, [this]() {
    avancement_ = av_;
    {
      std::lock_guard<std::mutex> l(mx_);
      message_ = qs(message_brut_);
    }
    emit avancementChange();
  });
}

Outils::~Outils() {
  annuler_ = true;
  if (fil_.joinable()) fil_.join();
}

QStringList Outils::journal() const {
  std::lock_guard<std::mutex> l(mx_);
  return journal_;
}

void Outils::dire(const std::string& s) {
  std::lock_guard<std::mutex> l(mx_);
  message_brut_ = s;
  journal_ << qs(s);
  while (journal_.size() > 400) journal_.removeFirst();
}

void Outils::annuler() { annuler_ = true; }

bool Outils::lancer(const QString& tache, const QVariantMap& options) {
  if (fil_.joinable()) return false;
  annuler_ = false;
  av_ = 0;
  avancement_ = 0;
  tache_ = tache;
  {
    std::lock_guard<std::mutex> l(mx_);
    journal_.clear();
    message_brut_.clear();
  }
  sonde_.start();
  emit etatChange();
  fil_ = std::thread([this, tache, options]() {
    QElapsedTimer chrono;
    chrono.start();
    QVariantMap r;
    QString erreur;
    try {
      r = calculer(tache, options);
    } catch (const std::exception& ex) {
      erreur = QString::fromUtf8(ex.what());
    }
    const double duree = chrono.elapsed() / 1000.0;
    QMetaObject::invokeMethod(
        this,
        [this, tache, r, erreur, duree]() {
          if (fil_.joinable()) fil_.join();
          sonde_.stop();
          avancement_ = 1.0;
          if (erreur.isEmpty()) {
            QVariantMap x = r;
            x["duree"] = duree;
            resultats_[tache] = x;
            duree_ = duree;
            emit resultatsChange();
          }
          {
            std::lock_guard<std::mutex> l(mx_);
            message_ = erreur.isEmpty() ? QStringLiteral("terminé en %1 s").arg(duree, 0, 'f', 1) : erreur;
          }
          emit avancementChange();
          emit etatChange();
          emit termine(tache, erreur.isEmpty(), erreur);
        },
        Qt::QueuedConnection);
  });
  return true;
}

QVariantMap Outils::executer(const QString& tache, const QVariantMap& options) {
  annuler_ = false;
  return calculer(tache, options);
}

QVariantMap Outils::calculer(const QString& tache, const QVariantMap& options) {
  Donnees* d = Donnees::instance();
  const std::shared_ptr<const Modele> m = d->modele();
  const std::vector<Essai>& E = d->base().essais;
  const QString sel = options.value("selection", "A20").toString();
  std::vector<const Essai*> L;
  for (const Essai& e : E) {
    if (!e.utilisable) continue;
    if (sel == "A20" && !(e.phase == "A" && e.v_mm_min == m->projet.cal_vitesse_mm_min)) continue;
    if (sel.startsWith("phase") && e.phase != sel.mid(5).toStdString()) continue;
    L.push_back(&e);
  }
  const Journal jr = [this](const std::string& s) { dire(s); };
  const Avancement av = [this](int f, int n, const std::string& code) {
    av_ = n > 0 ? static_cast<double>(f) / n : 0.0;
    std::lock_guard<std::mutex> l(mx_);
    message_brut_ = std::to_string(f) + " / " + std::to_string(n) + " · " + code;
  };
  QVariantMap r;
  r["selection"] = sel;
  r["nPieces"] = static_cast<int>(L.size());
  r["nModifications"] = d->nModifications();

  if (tache == "evaluation") {
    dire("évaluation de " + std::to_string(L.size()) + " pièces sur " + std::to_string(n_coeurs()) + " cœurs");
    const auto lignes = evaluer(*m, L, P_TOUT, false, av, &annuler_);
    r["lignes"] = versListe(lignes);
    r["synthese"] = versMap(synthese(lignes));
  } else if (tache == "planchers") {
    dire("planchers de répétabilité (écarts entre réplicats mesurés)");
    r["planchers"] = versMap(planchers(E, m->projet));
  } else if (tache == "calibration") {
    dire("calibration sur " + std::to_string(L.size()) + " pièces");
    const ResultatCalibration R = calibrer(L, *m, jr, &annuler_);
    r["calibration"] = versMap(R);
    QVariantMap avant;
    for (const auto& kv : R.params) avant[qs(kv.first)] = m->materiau.at(kv.first);
    r["avant"] = avant;
  } else if (tache == "validation") {
    const Validation V = validation_croisee(E, *m, jr, &annuler_);
    QVariantList plis;
    for (const auto& p : V.plis) {
      QVariantMap x;
      x["nom"] = qs(p.nom);
      x["calibration"] = versMap(p.calibration);
      x["lignes"] = versListe(p.lignes);
      x["synthese"] = versMap(p.synthese);
      plis << x;
    }
    r["plis"] = plis;
    r["autresVitesses"] = versListe(V.autres_vitesses);
    r["syntheseA"] = versMap(V.synthese_A);
    r["syntheseAutresPhases"] = versMap(V.synthese_autres_phases);
    r["syntheseAutresVitesses"] = versMap(V.synthese_autres_vitesses);
    r["plancher"] = versMap(V.plancher);
    const Intervalles I = intervalles(V, m->projet);
    QVariantMap iv;
    iv["demiLargeur"] = I.demi_largeur;
    iv["ecartMedian"] = nombreOuNul(I.ecart_median);
    iv["ecartRms"] = nombreOuNul(I.ecart_rms);
    iv["n"] = I.n;
    QVariantMap cv;
    for (const auto& kv : I.couverture) {
      QVariantMap c;
      c["n"] = kv.second.n;
      c["dansPlage"] = nombreOuNul(kv.second.dans_plage);
      c["dans2Plages"] = nombreOuNul(kv.second.dans_2_plages);
      cv[qs(kv.first)] = c;
    }
    iv["couverture"] = cv;
    r["intervalles"] = iv;
  } else if (tache == "sensibilite") {
    std::vector<std::string> noms;
    for (const auto& et : m->projet.cal_etapes)
      for (const auto& p : et.parametres) noms.push_back(p);
    const double pas = options.value("pas", 0.1).toDouble();
    const auto S = sensibilite(L, *m, noms, pas, jr, &annuler_);
    QVariantList l;
    for (const auto& s : S) {
      QVariantMap x;
      x["nom"] = qs(s.nom);
      x["valeur"] = s.valeur;
      x["moins"] = versMap(s.moins);
      x["plus"] = versMap(s.plus);
      l << x;
    }
    r["pas"] = pas;
    r["lignes"] = l;
    r["reference"] = versMap(synthese(evaluer(*m, L, P_TOUT, false, nullptr, &annuler_)));
  } else if (tache == "extrapolation") {
    const auto T = extrapoler(E, *m, options.value("filtre").toString().toStdString(), jr, &annuler_);
    QVariantList l;
    for (const auto& t : T) {
      QVariantMap x;
      x["nom"] = qs(t.nom);
      x["nTest"] = t.n_test;
      x["synthese"] = versMap(t.synthese);
      QVariantList b;
      for (const auto& s : t.en_butee) b << qs(s);
      x["enButee"] = b;
      l << x;
    }
    r["tests"] = l;
  } else if (tache == "identifiabilite") {
    std::vector<std::string> noms;
    for (const auto& et : m->projet.cal_etapes)
      for (const auto& p : et.parametres)
        if (!(m->figees.count(p) && m->figees.at(p))) noms.push_back(p);
    const Identifiabilite I = identifiabilite(L, *m, noms, options.value("pas", 0.02).toDouble(), jr, &annuler_);
    QVariantList n;
    for (const auto& s : I.noms) n << qs(s);
    r["noms"] = n;
    QVariantMap sens;
    for (const auto& b : I.sensibilite) sens[qs(b.first)] = versMap(b.second);
    r["sensibilite"] = sens;
    r["correlation"] = matrice(I.correlation);
    QVariantList inc;
    for (double v : I.incertitude_rel) inc << nombreOuNul(v);
    r["incertitude"] = inc;
    r["conditionnement"] = nombreOuNul(I.conditionnement);
  } else if (tache == "ablation") {
    // Niveau 1 de l'étude (constantes inchangées), sur le modèle en cours ; les conclusions sont celles de l'étude
    // complète du modèle de référence (constantes recalibrées, conditions jamais vues), lues dans le contenu.
    const Json A = Json::lire_fichier((d->dossierContenu() + "/parcours/ablation.json").toStdString());
    const std::vector<Brique> B = briques_depuis(A["briques"]);
    dire(std::to_string(B.size()) + " briques retirées une à une, " + std::to_string(L.size()) + " pièces");
    const auto R = ablation(*m, L, B, static_cast<int>(A["n_couches"].nombre()), av, &annuler_);
    r["reference"] = versMap(R.front().synthese);
    QVariantList l;
    for (size_t k = 0; k < B.size(); ++k) {
      const LigneAblation& a = R[k + 1];
      const Json& j = A["briques"][k];
      QVariantMap x;
      x["cle"] = qs(a.cle);
      x["station"] = B[k].station;
      x["nom"] = qs(B[k].nom);
      x["remplacement"] = qs(B[k].remplacement);
      x["erreur"] = qs(a.erreur);
      x["instables"] = static_cast<int>(a.instables.size());
      if (a.erreur.empty()) {
        x["courbe"] = nombreOuNul(a.synthese.courbe_rms_log);
        x["maintien"] = nombreOuNul(a.synthese.maintien_rms);
        x["eApres"] = nombreOuNul(a.synthese.e_apres_rms_mm);
        x["eau"] = nombreOuNul(a.synthese.eau_rms_pts);
      }
      x["conclusion"] = qs(j.texte_ou("conclusion", ""));
      l << x;
    }
    r["lignes"] = l;
  } else if (tache == "bilan_eau") {
    dire("bilan d'eau sur " + std::to_string(L.size()) + " pièces");
    const auto B = bilan_eau(*m, L, av, &annuler_);
    QVariantList l;
    double s = 0, s2 = 0;
    int n = 0;
    for (const auto& b : B) {
      QVariantMap x;
      x["code"] = qs(b.code);
      x["conditions"] = qs(b.conditions);
      x["H"] = qs(b.H);
      x["M0"] = nombreOuNul(b.M0);
      x["MFin"] = nombreOuNul(b.M_fin_prevue);
      x["pertePrevue"] = nombreOuNul(b.perte_prevue_pts);
      x["perteMesuree"] = nombreOuNul(b.perte_mesuree_pts);
      if (std::isfinite(b.perte_prevue_pts) && std::isfinite(b.perte_mesuree_pts)) {
        x["ecart"] = b.perte_prevue_pts - b.perte_mesuree_pts;
        s += b.perte_prevue_pts - b.perte_mesuree_pts;
        s2 += std::pow(b.perte_prevue_pts - b.perte_mesuree_pts, 2);
        ++n;
      }
      l << x;
    }
    r["lignes"] = l;
    r["ecartMoyen"] = n ? QVariant(s / n) : QVariant();
    r["ecartRms"] = n ? QVariant(std::sqrt(s2 / n)) : QVariant();
    r["n"] = n;
  } else {
    throw std::runtime_error("outil inconnu : " + tache.toStdString());
  }
  if (annuler_) throw std::runtime_error("calcul annulé");
  return r;
}

void Outils::appliquerCalibration() {
  const QVariantMap c = resultats_.value("calibration").toMap().value("calibration").toMap().value("params").toMap();
  for (auto it = c.begin(); it != c.end(); ++it) Donnees::instance()->setConstante(it.key(), it.value().toDouble());
}

QString Outils::exporterCsv(const QString& tache, const QString& url) const {
  const QVariantMap r = resultats_.value(tache).toMap();
  QVariantList lignes = r.value("lignes").toList();
  if (tache == "validation") {
    for (const QVariant& p : r.value("plis").toList()) {
      for (const QVariant& l : p.toMap().value("lignes").toList()) {
        QVariantMap x = l.toMap();
        x["pli"] = p.toMap().value("nom");
        lignes << x;
      }
    }
    for (const QVariant& l : r.value("autresVitesses").toList()) {
      QVariantMap x = l.toMap();
      x["pli"] = QStringLiteral("autres vitesses");
      lignes << x;
    }
  }
  if (lignes.isEmpty()) return QStringLiteral("Rien à exporter : lancer d'abord le calcul.");
  const QString chemin = QUrl(url).isLocalFile() ? QUrl(url).toLocalFile() : url;
  QFile f(chemin);
  if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate)) return QStringLiteral("Écriture impossible : ") + chemin;
  QTextStream o(&f);
  o.setEncoding(QStringConverter::Utf8);
  o << "# densif " << Donnees::instance()->versionApplication() << " · modèle " << Donnees::instance()->versionModele()
    << " · " << tache << " · " << r.value("nPieces").toInt() << " pièces"
    << (r.value("nModifications").toInt() ? " · constantes modifiées" : "") << "\n";
  QStringList cles = lignes.first().toMap().keys();
  if (tache == "validation" && !cles.contains("pli")) cles << "pli";
  o << cles.join(';') << "\n";
  for (const QVariant& l : lignes) {
    const QVariantMap x = l.toMap();
    QStringList c;
    for (const QString& k : cles) {
      const QVariant v = x.value(k);
      if (v.typeId() == QMetaType::Double) c << QString::number(v.toDouble(), 'g', 10);
      else c << v.toString().replace(';', ',');
    }
    o << c.join(';') << "\n";
  }
  return {};
}
