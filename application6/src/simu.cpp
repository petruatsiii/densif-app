#include "simu.h"

#include <QFile>
#include <QJsonDocument>
#include <QMetaObject>
#include <QTextStream>
#include <QUrl>

#include <algorithm>
#include <chrono>

#include "conversion.h"
#include "densif6/config.hpp"
#include "donnees.h"
#include "sortie_simu.h"

using namespace densif6;

struct Simu::Travail {
  std::thread fil;
  std::atomic<bool> annuler{false};
  std::atomic<double> avancement{0.0};
  QTimer* sonde = nullptr;
};

Simu::Simu(QObject* parent) : QObject(parent) {
  minuterie_.setSingleShot(true);
  connect(&minuterie_, &QTimer::timeout, this, &Simu::lancer);
  connect(Donnees::instance(), &Donnees::modeleChange, this, &Simu::planifier);
}

Simu::~Simu() {
  if (travail_) {
    travail_->annuler = true;
    if (travail_->fil.joinable()) travail_->fil.join();
  }
}

void Simu::setCode(const QString& c) {
  if (c == code_) return;
  code_ = c;
  emit demandeChange();
  planifier();
}

void Simu::setConditions(const QVariantMap& c) {
  if (c == conditions_) return;
  conditions_ = c;
  emit demandeChange();
  planifier();
}

void Simu::setSurcharges(const QVariantMap& s) {
  if (s == surcharges_) return;
  surcharges_ = s;
  emit demandeChange();
  planifier();
}

void Simu::setSegments(const QVariantList& s) {
  if (s == segments_) return;
  segments_ = s;
  emit demandeChange();
  planifier();
}

void Simu::setActif(bool a) {
  if (a == actif_) return;
  actif_ = a;
  emit demandeChange();
  if (a) planifier();
  else minuterie_.stop();  // un calcul demandé avant la mise en veille ne part pas
}

void Simu::relancer() { planifier(); }

void Simu::planifier() {
  if (!actif_) return;
  if (code_.isEmpty() && conditions_.isEmpty()) return;
  minuterie_.start(delai_);
}

void Simu::annuler() {
  minuterie_.stop();
  attente_ = false;
  if (travail_) travail_->annuler = true;
}

namespace {

double nb(const QVariantMap& m, const char* cle, double defaut) {
  const QVariant v = m.value(QString::fromLatin1(cle));
  bool ok = false;
  const double x = v.toDouble(&ok);
  return ok && std::isfinite(x) ? x : defaut;
}

std::shared_ptr<SortieSimu> calculer(std::shared_ptr<const Modele> modele, Essai essai, std::vector<Segment> segs,
                                     bool standard, bool evaluer, bool instantanes, Simu::Travail* t);

}  // namespace

void Simu::lancer() {
  if (travail_) {  // un calcul tourne : on l'annule et on relancera à la fin
    travail_->annuler = true;
    attente_ = true;
    return;
  }
  Donnees* d = Donnees::instance();
  if (!d->charge()) return;
  attente_ = false;
  erreur_.clear();

  // Modèle : celui de Donnees, plus les surcharges locales
  std::shared_ptr<const Modele> modele = d->modele();
  if (!surcharges_.isEmpty()) {
    std::map<std::string, double> v;
    for (auto it = surcharges_.begin(); it != surcharges_.end(); ++it) {
      if (it.key().startsWith("option:")) continue;
      v[it.key().toStdString()] = it.value().toDouble();
    }
    try {
      Modele m = modele->avec(v);
      for (auto it = surcharges_.begin(); it != surcharges_.end(); ++it)
        if (it.key().startsWith("option:")) m.options.drapeaux[it.key().mid(7).toStdString()] = it.value().toBool();
      m.preparer();
      modele = std::make_shared<const Modele>(std::move(m));
    } catch (const std::exception& ex) {
      erreur_ = QString::fromUtf8(ex.what());
      emit resultatChange();
      return;
    }
  }

  // Pièce : mesurée (code), éventuellement modifiée par des conditions, ou libre
  Essai essai;
  bool evaluer = false;
  const Essai* mesure = code_.isEmpty() ? nullptr : d->essai(code_.toStdString());
  const QVariantMap& c = conditions_;
  if (mesure && c.isEmpty()) {
    essai = *mesure;
    evaluer = true;
  } else {
    const double M0 = nb(c, "M0", mesure && mesure->M0_pct ? *mesure->M0_pct : 12.0);
    const double rho0 = nb(c, "rho0", mesure && mesure->rho0 ? *mesure->rho0 : 365.0);
    const double taux = nb(c, "taux", mesure && mesure->taux_compression ? *mesure->taux_compression : 0.60);
    essai = essai_libre(c.value("nom", "libre").toString().toStdString(), nb(c, "e0", mesure ? mesure->e0_mm : 20.0),
                        nb(c, "L0", mesure ? mesure->L0_mm : 83.0), nb(c, "W0", mesure ? mesure->W0_mm : 31.0), rho0,
                        M0, nb(c, "Tinit", mesure ? mesure->T_initiale_C : 95.0),
                        nb(c, "T", mesure ? mesure->T_plateaux_C : 130.0), nb(c, "v", mesure ? mesure->v_mm_min : 20.0),
                        nb(c, "tMaintien", mesure ? mesure->t_maintien_min : 5.0), taux,
                        mesure ? mesure->H : std::string("—"));
    // Les pesées datées de la pièce mesurée servent au profil d'humidité initial tant que M0 n'a pas changé.
    if (mesure && mesure->M0_pct && std::abs(M0 - *mesure->M0_pct) < 1e-9) essai.historique_M = mesure->historique_M;
  }
  std::vector<Segment> segs;
  bool standard = segments_.isEmpty();
  if (!standard) {
    try {
      segs = segments_depuis(
          Json::lire(QJsonDocument::fromVariant(segments_).toJson(QJsonDocument::Compact).toStdString()));
    } catch (const std::exception& ex) {
      erreur_ = QString::fromUtf8(ex.what());
      emit resultatChange();
      return;
    }
    evaluer = false;
  } else {
    segs = protocole_standard(essai, modele->projet);
  }

  auto t = std::make_shared<Travail>();
  travail_ = t;
  avancement_ = 0;
  const quint64 gen = ++generation_;
  t->sonde = new QTimer(this);
  connect(t->sonde, &QTimer::timeout, this, [this, tp = t.get()]() {
    avancement_ = tp->avancement;
    emit avancementChange();
  });
  t->sonde->start(100);
  const bool inst = instantanes_;
  t->fil = std::thread([this, modele, essai, segs, standard, evaluer, inst, tp = t.get(), gen]() {
    std::shared_ptr<SortieSimu> s = calculer(modele, essai, segs, standard, evaluer, inst, tp);
    QMetaObject::invokeMethod(this, [this, s, gen]() { termine(s, gen); }, Qt::QueuedConnection);
  });
  emit etatChange();
}

void Simu::termine(std::shared_ptr<SortieSimu> s, quint64 generation) {
  if (travail_) {
    if (travail_->fil.joinable()) travail_->fil.join();
    delete travail_->sonde;
    travail_.reset();
  }
  if (s && !s->annule && generation == generation_) {
    if (!s->erreur.empty()) {
      erreur_ = qs(s->erreur);
    } else {
      sortie_ = s;
      erreur_.clear();
    }
    avancement_ = 1.0;
    emit avancementChange();
    emit resultatChange();
  }
  emit etatChange();
  if (attente_) lancer();
}

namespace {

std::shared_ptr<SortieSimu> calculer(std::shared_ptr<const Modele> modele, Essai essai, std::vector<Segment> segs,
                                     bool standard, bool evaluer, bool instantanes, Simu::Travail* t) {
  auto s = std::make_shared<SortieSimu>();
  const auto debut = std::chrono::steady_clock::now();
  try {
    s->modele = modele;
    s->essai = essai;
    s->standard = standard;
    Simulation sim(*modele, essai, segs);
    if (instantanes) s->etats.push_back(sim.etat());
    while (!sim.fini()) {
      if (t->annuler) {
        s->annule = true;
        return s;
      }
      sim.pas();
      if (instantanes) s->etats.push_back(sim.etat());
      t->avancement = sim.progression();
    }
    s->chronos = sim.chronos();
    s->r = std::make_shared<Resultat>(sim.resultat());
    // au plus ≈ 900 instantanés (on garde la fin de chaque segment)
    if (s->etats.size() > 900) {
      const size_t pasEchantillon = (s->etats.size() + 899) / 900;
      std::vector<Etat> e;
      for (size_t i = 0; i < s->etats.size(); ++i) {
        const bool finSegment = i + 1 < s->etats.size() && s->etats[i + 1].segment != s->etats[i].segment;
        if (i % pasEchantillon == 0 || finSegment || i + 1 == s->etats.size()) e.push_back(std::move(s->etats[i]));
      }
      s->etats.swap(e);
    }
    if (standard) s->ouverture = s->r->ouverture(essai.aire0_mm2());
    if (evaluer) {
      s->ligne = evaluer_resultat(*modele, essai, s->r, P_TOUT, false);
      s->evalue = true;
    }
  } catch (const std::exception& ex) {
    s->erreur = ex.what();
  }
  s->duree_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - debut).count();
  return s;
}

}  // namespace

// ---------------------------------------------------------------------------------------------------------------
// Lecture des résultats

QString Simu::codeMesure() const {
  if (!code_.isEmpty()) return code_;
  if (!sortie_) return {};
  const Essai& e = sortie_->essai;
  return Donnees::instance()->plusProche(e.M0_pct ? *e.M0_pct : 12.0, e.T_plateaux_C, e.v_mm_min, e.t_maintien_min);
}

double Simu::dureeCalcul() const { return sortie_ ? sortie_->duree_s : 0.0; }

QVariantMap Simu::resume() const {
  QVariantMap m;
  if (!sortie_ || !sortie_->r) return m;
  const SortieSimu& s = *sortie_;
  const Resultat& r = *s.r;
  const Essai& e = s.essai;
  m["e0"] = e.e0_mm;
  m["M0"] = nombreOuNul(e.M0_pct ? *e.M0_pct : NAN);
  m["T"] = e.T_plateaux_C;
  m["Tinit"] = e.T_initiale_C;
  m["v"] = e.v_mm_min;
  m["tMaintien"] = e.t_maintien_min;
  m["rho0"] = nombreOuNul(e.rho0 ? *e.rho0 : NAN);
  m["taux"] = nombreOuNul(e.taux_compression ? *e.taux_compression : NAN);
  m["nPas"] = static_cast<double>(s.chronos.n_pas);
  m["nNewton"] = static_cast<double>(s.chronos.n_newton);
  m["dureeCalcul"] = s.duree_s;
  m["standard"] = s.standard;
  std::vector<double> eps, sig;
  r.charge(eps, sig);
  m["sigmaFinCharge"] = eps.empty() ? QVariant() : QVariant(sig.back());
  m["epsFinCharge"] = eps.empty() ? QVariant() : QVariant(eps.back());
  m["dureeTotale"] = r.t.empty() ? 0.0 : r.t.back();
  int nCharge = 0;
  for (size_t k = 0; k < r.iseg.size(); ++k)
    if (r.types[static_cast<size_t>(r.iseg[k])] == CHARGE) ++nCharge;
  m["nPasCharge"] = nCharge;
  if (s.standard && r.a_segment(SORTIE)) {
    m["eApres"] = s.ouverture.e_apres_mm;
    m["eMin"] = s.ouverture.e_min_mm;
    m["instantane"] = s.ouverture.instantane_mm;
    m["differe"] = s.ouverture.differe_mm;
    m["rOuv"] = s.ouverture.r_ouv;
    // part de l'écrasement qui reste après la sortie, en % de e0
    m["resteEcrase"] = 100.0 * (e.e0_mm - s.ouverture.e_apres_mm) / e.e0_mm;
    m["demiLargeur"] = s.modele->projet.demi_largeur_epaisseur_mm;
  }
  // Mesure de la pièce elle-même, ou de la plus proche
  const QString cm = codeMesure();
  const Essai* me = cm.isEmpty() ? nullptr : Donnees::instance()->essai(cm.toStdString());
  if (me) {
    m["mesureCode"] = cm;
    m["mesureEtiquette"] = qs(etiquette(*me, false));
    m["mesureMemePiece"] = !code_.isEmpty() && conditions_.isEmpty();
    if (me->mesure && !me->mesure->charge_sigma.empty()) m["sigmaFinChargeMesure"] = me->mesure->charge_sigma.back();
    if (me->e_apres_mm) {
      m["eApresMesure"] = *me->e_apres_mm;
      m["resteEcraseMesure"] = 100.0 * (me->e0_mm - *me->e_apres_mm) / me->e0_mm;
      m["e0Mesure"] = me->e0_mm;
    }
    if (me->mesure && me->mesure->ouverture) {
      m["instantaneMesure"] = me->mesure->ouverture->instantane_mm;
      m["differeMesure"] = me->mesure->ouverture->differe_mm;
    }
  }
  if (s.evalue) {
    const LigneEvaluation& l = s.ligne;
    m["rmsCourbe"] = nombreOuNul(l.rms_log);
    m["biaisCourbe"] = nombreOuNul(l.biais_log);
    m["rmsMaintien"] = nombreOuNul(l.maintien_rms);
    if (l.ecart_mm) m["ecartEpaisseur"] = *l.ecart_mm;
  }
  return m;
}

QVariantMap Simu::charge() const {
  if (!sortie_ || !sortie_->r) return {};
  std::vector<double> e, s;
  sortie_->r->charge(e, s);
  return serie(e, s);
}

namespace {
const Essai* essaiMesure(const QString& code) {
  return code.isEmpty() ? nullptr : Donnees::instance()->essai(code.toStdString());
}
}  // namespace

QVariantMap Simu::chargeMesure() const {
  const Essai* e = essaiMesure(codeMesure());
  if (!e || !e->mesure) return {};
  return serie(e->mesure->charge_eps, e->mesure->charge_sigma);
}

QVariantMap Simu::relaxation() const {
  if (!sortie_ || !sortie_->r || !sortie_->r->a_segment(MAINTIEN)) return {};
  std::vector<double> t, s;
  sortie_->r->maintien(t, s);
  if (s.empty() || s[0] == 0.0) return {};
  const double s0 = s[0];
  for (double& v : s) v /= s0;
  return serie(t, s);
}

QVariantMap Simu::relaxationMesure() const {
  const Essai* e = essaiMesure(codeMesure());
  if (!e || !e->mesure || !e->mesure->a_maintien) return {};
  return serie(e->mesure->maintien_t, e->mesure->maintien_r);
}

QVariantMap Simu::suivi() const {
  if (!sortie_ || !sortie_->standard) return {};
  return serie(sortie_->ouverture.suivi_t, sortie_->ouverture.suivi_delta);
}

QVariantMap Simu::suiviMesure() const {
  const Essai* e = essaiMesure(codeMesure());
  if (!e || !e->mesure || !e->mesure->ouverture) return {};
  return serie(e->mesure->ouverture->t, e->mesure->ouverture->delta);
}

QVariantMap Simu::histoire() const {
  if (!sortie_ || !sortie_->r) return {};
  const Resultat& r = *sortie_->r;
  QVariantMap m = serie(r.t, r.sigma_MPa);
  m["course"] = QVariant::fromValue(versListe(r.course_mm));
  m["courseBois"] = QVariant::fromValue(versListe(r.course_bois_mm));
  // Température au centre et sur la face posée, humidité moyenne : depuis les tableaux (pas, couches)
  std::vector<double> tf, tc, mm;
  const size_t N = static_cast<size_t>(r.N);
  if (N > 0) {
    const size_t n = r.T.size() / N;
    tf.resize(n);
    tc.resize(n);
    mm.resize(n);
    for (size_t k = 0; k < n; ++k) {
      tf[k] = r.T[k * N];
      tc[k] = r.T[k * N + N / 2];
      double a = 0, w = 0;
      for (size_t i = 0; i < N; ++i) {
        a += r.M[k * N + i] * r.h0_mm[i];
        w += r.h0_mm[i];
      }
      mm[k] = 100.0 * a / w;
    }
  }
  m["Tface"] = QVariant::fromValue(versListe(tf));
  m["Tcoeur"] = QVariant::fromValue(versListe(tc));
  m["Mmoyenne"] = QVariant::fromValue(versListe(mm));
  return m;
}

QVariantList Simu::phases() const {
  QVariantList l;
  if (!sortie_ || !sortie_->r) return l;
  const Resultat& r = *sortie_->r;
  for (size_t j = 0; j < r.types.size(); ++j) {
    double t0 = NAN, t1 = NAN;
    for (size_t k = 0; k < r.t.size(); ++k)
      if (r.iseg[k] == static_cast<int>(j)) {
        if (!std::isfinite(t0)) t0 = k > 0 ? r.t[k - 1] : 0.0;
        t1 = r.t[k];
      }
    if (!std::isfinite(t0)) continue;
    QVariantMap m;
    m["type"] = r.types[j];
    m["nom"] = QString::fromUtf8(nom_segment(r.types[j]));
    m["debut"] = t0;
    m["fin"] = t1;
    const Segment& g = r.segments[j];
    m["duree"] = t1 - t0;
    m["taux"] = g.taux;
    m["vitesse"] = g.vitesse_mm_min;
    m["force"] = g.force_N;
    l << m;
  }
  return l;
}

int Simu::nInstantanes() const { return sortie_ ? static_cast<int>(sortie_->etats.size()) : 0; }

QVariantList Simu::temps() const {
  QVariantList l;
  if (!sortie_) return l;
  for (const Etat& e : sortie_->etats) l << e.t;
  return l;
}

int Simu::indiceTemps(double t) const {
  if (!sortie_ || sortie_->etats.empty()) return -1;
  const auto& E = sortie_->etats;
  auto it = std::lower_bound(E.begin(), E.end(), t, [](const Etat& e, double x) { return e.t < x; });
  if (it == E.end()) return static_cast<int>(E.size()) - 1;
  return static_cast<int>(it - E.begin());
}

int Simu::indiceFinCharge() const {
  if (!sortie_) return -1;
  const auto& E = sortie_->etats;
  int dernier = -1;
  for (size_t i = 0; i < E.size(); ++i)
    if (E[i].type_segment == CHARGE && !E[i].fini) dernier = static_cast<int>(i);
  return dernier;
}

int Simu::indiceMiCharge() const {
  if (!sortie_) return -1;
  const auto& E = sortie_->etats;
  int premier = -1, dernier = -1;
  for (size_t i = 0; i < E.size(); ++i)
    if (E[i].type_segment == CHARGE && !E[i].fini) {
      if (premier < 0) premier = static_cast<int>(i);
      dernier = static_cast<int>(i);
    }
  if (premier < 0) return static_cast<int>(E.size()) / 2;
  // mi-charge en temps
  const double tm = 0.5 * (E[premier].t + E[dernier].t);
  return indiceTemps(tm);
}

QVariantMap Simu::instantane(int i) const {
  QVariantMap m;
  if (!sortie_ || i < 0 || i >= static_cast<int>(sortie_->etats.size())) return m;
  const Etat& e = sortie_->etats[static_cast<size_t>(i)];
  m["indice"] = i;
  m["t"] = e.t;
  m["dt"] = e.dt;
  m["u"] = e.u;
  m["ub"] = e.ub;
  m["sigma"] = e.sigma;
  m["segment"] = e.segment;
  m["typeSegment"] = e.type_segment;
  m["nomSegment"] = QString::fromUtf8(nom_segment(e.type_segment));
  m["nPas"] = e.n_pas;
  m["fini"] = e.fini;
  m["epaisseur"] = sortie_->essai.e0_mm - e.ub;
  for (const auto& kv : SortieSimu::grandeurs()) m[kv.nom] = QVariant::fromValue(versListe(SortieSimu::valeurs(e, kv.nom)));
  return m;
}

QVariantMap Simu::valeursEn(int i, const QString& nom) const {
  QVariantMap m;
  if (!sortie_ || i < 0 || i >= static_cast<int>(sortie_->etats.size())) return m;
  const std::vector<double> v = SortieSimu::valeurs(sortie_->etats[static_cast<size_t>(i)], nom);
  if (v.empty()) return m;
  m["face"] = v.front();          // couche posée sur le plateau inférieur
  m["coeur"] = v[v.size() / 2];   // couche du milieu
  m["haut"] = v.back();           // couche du haut
  return m;
}

QVariantMap Simu::champ(const QString& nom) const {
  QVariantMap m;
  if (!sortie_ || sortie_->etats.empty()) return m;
  const auto& E = sortie_->etats;
  QList<double> v, t;
  double lo = INFINITY, hi = -INFINITY;
  int colonnes = 0;
  for (const Etat& e : E) {
    const std::vector<double> x = SortieSimu::valeurs(e, nom);
    colonnes = static_cast<int>(x.size());
    for (double y : x) {
      v << y;
      if (std::isfinite(y)) {
        lo = std::min(lo, y);
        hi = std::max(hi, y);
      }
    }
    t << e.t;
  }
  m["valeurs"] = QVariant::fromValue(v);
  m["lignes"] = static_cast<int>(E.size());
  m["colonnes"] = colonnes;
  m["t"] = QVariant::fromValue(t);
  m["h0"] = QVariant::fromValue(versListe(E.front().h0_mm));
  m["min"] = lo;
  m["max"] = hi;
  return m;
}


QVariantMap Simu::serieInstantanes(const QString& nom) const {
  if (!sortie_) return {};
  std::vector<double> x, y;
  for (const Etat& e : sortie_->etats) {
    x.push_back(e.t);
    if (nom == "dt") y.push_back(e.dt);
    else if (nom == "sigma") y.push_back(e.sigma);
    else if (nom == "u") y.push_back(e.u);
    else if (nom == "epaisseur") y.push_back(sortie_->essai.e0_mm - e.ub);
    else if (nom == "nPas") y.push_back(e.n_pas);
    else y.push_back(e.t);
  }
  return serie(x, y);
}
