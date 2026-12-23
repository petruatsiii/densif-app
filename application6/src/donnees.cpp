#include "donnees.h"

#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlEngine>
#include <QSettings>
#include <QStandardPaths>
#include <QUrl>

#include <cmath>
#include <set>

#include "chemins.h"
#include "densif6/evaluation.hpp"
#include "sortie_simu.h"
#include "traces.h"

using namespace densif6;

namespace {

QJsonDocument lireJson(const QString& chemin) {
  QFile f(chemin);
  if (!f.open(QIODevice::ReadOnly)) return {};
  return QJsonDocument::fromJson(f.readAll());
}

QVariant opt(const std::optional<double>& x) { return x ? QVariant(*x) : QVariant(); }

QString texte(const std::string& s) { return QString::fromStdString(s); }

QVariantList liste(const std::vector<std::string>& v) {
  QVariantList l;
  for (const auto& s : v) l << texte(s);
  return l;
}

}  // namespace

Donnees* Donnees::instance() {
  static Donnees* d = new Donnees();
  return d;
}

Donnees* Donnees::create(QQmlEngine*, QJSEngine*) {
  Donnees* d = instance();
  QJSEngine::setObjectOwnership(d, QJSEngine::CppOwnership);
  return d;
}

Donnees::Donnees(QObject* parent) : QObject(parent) { charger(); }

QString Donnees::versionApplication() const { return QStringLiteral(DENSIF_VERSION); }

QString Donnees::chemin(const QString& relatif) const { return QDir(dossier_).filePath(relatif); }

void Donnees::charger() {
  dossier_ = Chemins::contenu();
  if (dossier_.isEmpty()) {
    erreur_ = QStringLiteral("Dossier « contenu6 » introuvable à côté de l'application.");
    return;
  }
  try {
    config_ = charger_configuration(QDir(dossier_).filePath("config").toStdString());
    base_ = charger_essais(QDir(dossier_).filePath("donnees").toStdString());
  } catch (const std::exception& ex) {
    erreur_ = QStringLiteral("Contenu illisible : ") + QString::fromUtf8(ex.what());
    return;
  }
  reference_ = std::make_shared<const Modele>(config_.modele_calcul);
  courant_ = reference_;

  intervalles_ = lireJson(QDir(dossier_).filePath("config/intervalles.json")).object().toVariantMap();
  const QJsonObject version = lireJson(chemin("version.json")).object();
  versionContenu_ = version.value("contenu").toString();
  versionModele_ = version.value("modele").toString(texte(base_.version_reference));

  // Essais
  for (const Essai& e : base_.essais) {
    QVariantMap m;
    m["code"] = texte(e.code);
    m["echantillon"] = texte(e.echantillon);
    m["phase"] = texte(e.phase);
    m["H"] = texte(e.H);
    m["etiquette"] = texte(densif6::etiquette(e, false));
    m["etiquetteCourte"] = texte(densif6::etiquette(e, false, true));
    m["T"] = e.T_plateaux_C;
    m["Tinit"] = e.T_initiale_C;
    m["v"] = e.v_mm_min;
    m["tMaintien"] = e.t_maintien_min;
    m["M0"] = opt(e.M0_pct);
    m["M0source"] = texte(e.M0_source);
    m["rho0"] = opt(e.rho0);
    m["e0"] = e.e0_mm;
    m["L0"] = e.L0_mm;
    m["W0"] = e.W0_mm;
    m["eApres"] = opt(e.e_apres_mm);
    m["taux"] = opt(e.taux_compression);
    m["replicat"] = opt(e.replicat);
    m["utilisable"] = e.utilisable;
    m["exclu"] = liste(e.exclu);
    m["notes"] = liste(e.notes);
    m["aCourbe"] = e.mesure.has_value() && !e.mesure->charge_eps.empty();
    m["aMaintien"] = a_maintien(e);
    m["aOuverture"] = e.mesure.has_value() && e.mesure->ouverture.has_value();
    m["aHistorique"] = !e.historique_M.empty();
    essais_ << m;
  }

  // Parcours
  const QDir parcours(chemin("parcours"));
  const QJsonObject doc = lireJson(parcours.filePath("document.json")).object();
  sections_ = doc.value("sections").toArray().toVariantList();
  for (const QVariant& s : sections_)
    if (!s.toMap().value("station").isNull()) stations_ << s;
  glossaire_ = lireJson(parcours.filePath("glossaire.json")).object().value("symboles").toArray().toVariantList();
  const QJsonObject src = lireJson(parcours.filePath("sources.json")).object();
  sources_ = src.value("lignes").toArray().toVariantList();
  aVerifier_ = src.value("a_verifier").toArray().toVariantList();
  charge_ = !essais_.isEmpty() && !stations_.isEmpty();
  if (!charge_) erreur_ = QStringLiteral("Contenu incomplet : essais ou stations absents.");

  // Choix précédents : constantes modifiées et options. Faits avec une autre version du modèle, ils n'ont plus le même
  // sens (constantes remplacées, calibration différente) : on repart de la référence.
  QSettings reglages;
  if (reglages.value("modele/version").toString() != versionModele_) {
    reglages.remove("modele/constantes");
    reglages.remove("modele/options");
    reglages.setValue("modele/version", versionModele_);
  }
  const QJsonObject mod = QJsonDocument::fromJson(reglages.value("modele/constantes").toByteArray()).object();
  for (auto it = mod.begin(); it != mod.end(); ++it)
    if (reference_->materiau.count(it.key().toStdString())) modif_[it.key().toStdString()] = it.value().toDouble();
  const QJsonObject op = QJsonDocument::fromJson(reglages.value("modele/options").toByteArray()).object();
  for (auto it = op.begin(); it != op.end(); ++it)
    if (reference_->options.drapeaux.count(it.key().toStdString()))
      options_modif_[it.key().toStdString()] = it.value().toBool();
  reconstruire();
}

void Donnees::reconstruire() {
  if (!reference_) return;
  Modele m = reference_->avec(modif_);
  for (const auto& kv : options_modif_) m.options.drapeaux[kv.first] = kv.second ? 1.0 : 0.0;
  m.preparer();
  {
    std::lock_guard<std::mutex> l(mx_);
    courant_ = std::make_shared<const Modele>(std::move(m));
  }
  QJsonObject mod, op;
  for (const auto& kv : modif_) mod[texte(kv.first)] = kv.second;
  for (const auto& kv : options_modif_) op[texte(kv.first)] = kv.second;
  QSettings reglages;
  reglages.setValue("modele/constantes", QJsonDocument(mod).toJson(QJsonDocument::Compact));
  reglages.setValue("modele/options", QJsonDocument(op).toJson(QJsonDocument::Compact));
}

std::shared_ptr<const Modele> Donnees::modele() const {
  std::lock_guard<std::mutex> l(mx_);
  return courant_;
}

std::map<std::string, double> Donnees::valeursModifiees() const { return modif_; }

int Donnees::nModifications() const {
  int n = static_cast<int>(modif_.size());
  for (const auto& kv : options_modif_)
    if ((reference_->options.drapeaux.at(kv.first) != 0.0) != kv.second) ++n;
  return n;
}

int Donnees::nCoeurs() const { return n_coeurs(); }

QVariantMap Donnees::projet() const {
  QVariantMap m;
  if (!reference_) return m;
  const Projet& p = reference_->projet;
  m["demiLargeur"] = p.demi_largeur_epaisseur_mm;
  m["miseEnPlace"] = p.mise_en_place_s;
  m["forceSuivi"] = p.force_suivi_N;
  m["dureeSuivi"] = p.duree_suivi_s;
  m["vitesseOuverture"] = p.vitesse_ouverture_mm_min;
  m["delaiPied"] = p.delai_pied_a_coulisse_s;
  m["nCouches"] = p.n_couches;
  m["raideur"] = p.raideur_kN_mm;
  QVariantList etapes;
  for (const auto& e : p.cal_etapes) {
    QVariantMap x;
    x["nom"] = texte(e.nom);
    x["parametres"] = liste(e.parametres);
    etapes << x;
  }
  m["etapes"] = etapes;
  return m;
}

QVariantList Donnees::constantes() const {
  QVariantList l;
  const QJsonObject noms = lireJson(chemin("parcours/noms_constantes.json")).object();
  const QJsonObject groupes = noms.value("groupes").toObject();
  const QJsonObject cn = noms.value("constantes").toObject();
  std::set<std::string> calibrees;
  for (const auto& e : reference_->projet.cal_etapes)
    for (const auto& p : e.parametres) calibrees.insert(p);
  for (const InfoConstante& c : config_.constantes) {
    QVariantMap m;
    const QString ch = texte(c.chemin);
    m["chemin"] = ch;
    const QString g = ch.section('.', 0, 0);
    m["groupe"] = g;
    m["nomGroupe"] = groupes.value(g).toString(g);
    const QJsonArray n = cn.value(ch).toArray();
    m["nom"] = n.isEmpty() ? ch.section('.', 1).replace('_', ' ') : n.at(0).toString();
    m["station"] = n.size() > 1 ? n.at(1).toInt() : -1;
    m["cle"] = ch.section('.', 1);
    m["unite"] = texte(c.unite);
    m["statut"] = texte(c.etiquette);
    m["source"] = texte(c.source);
    m["raison"] = texte(c.raison);
    m["remarque"] = texte(c.remarque);
    m["inactive"] = texte(c.inactive);
    m["reference"] = c.valeur;
    auto it = modif_.find(c.chemin);
    m["valeur"] = it == modif_.end() ? c.valeur : it->second;
    m["modifiee"] = it != modif_.end();
    m["aPlage"] = c.a_plage;
    m["plageMin"] = c.plage_min;
    m["plageMax"] = c.plage_max;
    m["fige"] = c.fige;
    m["calibree"] = calibrees.count(c.chemin) > 0;
    l << m;
  }
  return l;
}

QVariantMap Donnees::constante(const QString& chemin) const {
  for (const QVariant& v : constantes())
    if (v.toMap().value("chemin").toString() == chemin) return v.toMap();
  return {};
}

double Donnees::valeur(const QString& chemin) const {
  const std::string c = chemin.toStdString();
  auto it = modif_.find(c);
  if (it != modif_.end()) return it->second;
  auto r = reference_->materiau.find(c);
  return r == reference_->materiau.end() ? NAN : r->second;
}

void Donnees::setConstante(const QString& chemin, double v) {
  const std::string c = chemin.toStdString();
  auto r = reference_->materiau.find(c);
  if (r == reference_->materiau.end() || !std::isfinite(v)) return;
  if (v == r->second)
    modif_.erase(c);
  else
    modif_[c] = v;
  reconstruire();
  emit modeleChange();
}

void Donnees::reinitialiserConstante(const QString& chemin) {
  if (modif_.erase(chemin.toStdString())) {
    reconstruire();
    emit modeleChange();
  }
}

void Donnees::reinitialiserConstantes() {
  modif_.clear();
  reconstruire();
  emit modeleChange();
}

QVariantList Donnees::options() const {
  QVariantList l;
  const Json& mj = config_.modele;
  std::map<std::string, std::string> aides;
  for (const auto& kv : mj.membres())
    if (kv.first.rfind("_aide_", 0) == 0 && kv.second.est_texte()) aides[kv.first.substr(6)] = kv.second.texte();
  for (const auto& kv : mj.membres()) {
    if (kv.first == "effondrement" && kv.second.est_texte()) {  // deux familles de lois : une option à deux états
      const std::string cle = "effondrement_cellules_ouvertes";
      QVariantMap m;
      m["nom"] = texte(cle);
      m["reference"] = kv.second.texte() == "mousse";
      auto it = options_modif_.find(cle);
      m["valeur"] = it == options_modif_.end() ? kv.second.texte() == "mousse" : it->second;
      m["aide"] = texte(aides["effondrement"]);
      l << m;
      continue;
    }
    if (kv.first.empty() || kv.first[0] == '_' || kv.second.type() != Json::BOOLEEN) continue;
    QVariantMap m;
    m["nom"] = texte(kv.first);
    m["reference"] = kv.second.booleen();
    auto it = options_modif_.find(kv.first);
    m["valeur"] = it == options_modif_.end() ? kv.second.booleen() : it->second;
    // aide de l'option : « _aide_<nom> », ou celle dont tous les mots sont dans le nom (la plus précise)
    std::string aide;
    size_t longueur = 0;
    for (const auto& a : aides) {
      bool tous = true;
      size_t i = 0;
      while (tous && i <= a.first.size()) {
        const size_t j = std::min(a.first.find('_', i), a.first.size());
        tous = kv.first.find(a.first.substr(i, j - i)) != std::string::npos;
        i = j + 1;
      }
      const size_t n = kv.first == a.first ? std::string::npos : a.first.size();
      if (tous && n > longueur) {
        aide = a.second;
        longueur = n;
      }
    }
    m["aide"] = texte(aide);
    l << m;
  }
  return l;
}

void Donnees::setOption(const QString& nom, bool v) {
  const std::string n = nom.toStdString();
  auto it = reference_->options.drapeaux.find(n);
  if (it == reference_->options.drapeaux.end()) return;
  if ((it->second != 0.0) == v)
    options_modif_.erase(n);
  else
    options_modif_[n] = v;
  reconstruire();
  emit modeleChange();
}

void Donnees::reinitialiserOptions() {
  options_modif_.clear();
  reconstruire();
  emit modeleChange();
}

QStringList Donnees::jeux() const {
  QSettings s;
  s.beginGroup("jeux");
  return s.childKeys();
}

bool Donnees::sauverJeu(const QString& nom) {
  if (nom.trimmed().isEmpty()) return false;
  QJsonObject mod, op;
  for (const auto& kv : modif_) mod[texte(kv.first)] = kv.second;
  for (const auto& kv : options_modif_) op[texte(kv.first)] = kv.second;
  QJsonObject o;
  o["constantes"] = mod;
  o["options"] = op;
  o["modele"] = versionModele_;
  QSettings s;
  s.setValue("jeux/" + nom.trimmed(), QJsonDocument(o).toJson(QJsonDocument::Compact));
  emit jeuxChange();
  return true;
}

QString Donnees::versionJeu(const QString& nom) const {
  QSettings s;
  const QJsonObject o = QJsonDocument::fromJson(s.value("jeux/" + nom).toByteArray()).object();
  return o.value("modele").toString(QStringLiteral("6.3.4"));  // jeux enregistrés avant la 2.1.0
}

bool Donnees::chargerJeu(const QString& nom) {
  QSettings s;
  const QJsonObject o = QJsonDocument::fromJson(s.value("jeux/" + nom).toByteArray()).object();
  if (o.isEmpty()) return false;
  modif_.clear();
  options_modif_.clear();
  const QJsonObject mod = o.value("constantes").toObject();
  for (auto it = mod.begin(); it != mod.end(); ++it)
    if (reference_->materiau.count(it.key().toStdString())) modif_[it.key().toStdString()] = it.value().toDouble();
  const QJsonObject op = o.value("options").toObject();
  for (auto it = op.begin(); it != op.end(); ++it)
    if (reference_->options.drapeaux.count(it.key().toStdString()))
      options_modif_[it.key().toStdString()] = it.value().toBool();
  reconstruire();
  emit modeleChange();
  return true;
}

void Donnees::supprimerJeu(const QString& nom) {
  QSettings s;
  s.remove("jeux/" + nom);
  emit jeuxChange();
}

QVariantMap Donnees::essaiInfo(const QString& code) const {
  for (const QVariant& v : essais_)
    if (v.toMap().value("code").toString() == code) return v.toMap();
  return {};
}

QVariantMap Donnees::section(const QString& id) const {
  for (const QVariant& v : sections_)
    if (v.toMap().value("id").toString() == id) return v.toMap();
  return {};
}

QString Donnees::urlEquation(const QString& id, bool sombre) const {
  return QUrl::fromLocalFile(chemin("equations/" + id + (sombre ? "_sombre.svg" : "_clair.svg"))).toString();
}

QString Donnees::urlFigure(const QString& image) const {
  return QUrl::fromLocalFile(chemin("parcours/figures/" + image)).toString();
}

QString Donnees::urlSchema(const QString& image, bool) const { return urlFigure(image); }

QString Donnees::plusProche(double M0, double T, double v, double tMaintienMin) const {
  // Distance normalisée par l'étendue des plans d'expériences (M0 : 10 points, T : 30 °C, v : log, t : 5 min).
  QString meilleur;
  double dmin = INFINITY;
  for (const Essai& e : base_.essais) {
    if (!e.utilisable || !e.M0_pct || !e.mesure || e.mesure->charge_eps.empty()) continue;
    const double dM = (*e.M0_pct - M0) / 10.0, dT = (e.T_plateaux_C - T) / 30.0,
                 dv = std::log(std::max(e.v_mm_min, 1e-3) / std::max(v, 1e-3)) / std::log(10.0),
                 dt = (e.t_maintien_min - tMaintienMin) / 5.0;
    const double d = dM * dM + dT * dT + dv * dv + 0.25 * dt * dt;
    if (d < dmin) {
      dmin = d;
      meilleur = texte(e.code);
    }
  }
  return meilleur;
}

QString Donnees::etiquette(const QString& code, bool avecCode) const {
  const Essai* e = base_.trouver(code.toStdString());
  return e ? texte(densif6::etiquette(*e, avecCode)) : code;
}

QString Donnees::nombre(double x, int decimales) const {
  if (!std::isfinite(x)) return QStringLiteral("—");
  QString s = QString::number(x, 'f', decimales);
  if (s.startsWith('-')) s.replace(0, 1, QChar(0x2212));
  if (s == QString(QChar(0x2212)) + QString::number(0.0, 'f', decimales)) s.remove(0, 1);
  return s;
}

QString Donnees::nombreReglage(double x, int decimales) const {
  if (!std::isfinite(x) || x == 0.0 || std::abs(x) >= std::pow(10.0, -decimales)) return nombre(x, decimales);
  const QStringList p = QString::number(x, 'e', 1).split('e');
  QString exposant;
  for (const QChar c : QString::number(p.value(1).toInt()))
    exposant += c == '-' ? QChar(0x207B) : QStringLiteral("⁰¹²³⁴⁵⁶⁷⁸⁹").at(c.digitValue());
  return p.value(0) + QStringLiteral("·10") + exposant;
}

QVariantList Donnees::grandeurs() const {
  QVariantList l;
  for (const auto& g : SortieSimu::grandeurs()) l << grandeur(g.nom);
  return l;
}

QVariantMap Donnees::grandeur(const QString& nom) const {
  QVariantMap m;
  for (const auto& g : SortieSimu::grandeurs())
    if (g.nom == nom) {
      m["nom"] = g.nom;
      m["titre"] = g.titre;
      m["unite"] = g.unite;
      m["domaine"] = g.domaine;
    }
  return m;
}

QColor Donnees::couleurEchelle(const QString& palette, double t, bool sombre) const {
  return Echelles::couleur(palette, t, sombre);
}
