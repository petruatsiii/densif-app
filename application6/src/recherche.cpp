#include "recherche.h"

#include <QQmlEngine>
#include <QRegularExpression>
#include <QTextDocumentFragment>

#include <algorithm>

#include "donnees.h"

Recherche* Recherche::create(QQmlEngine*, QJSEngine*) {
  static Recherche* r = new Recherche();
  QJSEngine::setObjectOwnership(r, QJSEngine::CppOwnership);
  return r;
}

Recherche::Recherche(QObject* parent) : QObject(parent) { construire(); }

QString Recherche::normaliser(const QString& s) const {
  const QString d = s.normalized(QString::NormalizationForm_D).toLower();
  QString o;
  o.reserve(d.size());
  for (const QChar c : d)
    if (c.category() != QChar::Mark_NonSpacing) o += c;
  o.replace(QChar(0x2019), '\'');
  return o;
}

QString Recherche::texteBrut(const QString& html) const {
  return QTextDocumentFragment::fromHtml(html).toPlainText().simplified();
}

void Recherche::construire() {
  Donnees* d = Donnees::instance();
  auto ajouter = [this](const QString& type, const QString& titre, const QString& detail, const QString& ecran,
                        const QVariant& cle, const QString& plus = {}) {
    Entree e;
    e.m["type"] = type;
    e.m["titre"] = titre;
    e.m["detail"] = detail;
    e.m["ecran"] = ecran;
    e.m["cle"] = cle;
    e.cleTitre = normaliser(texteBrut(titre));
    e.cleTout = normaliser(texteBrut(titre + " " + detail + " " + plus));
    index_.push_back(std::move(e));
  };
  // Écrans
  const QList<QPair<QString, QString>> ecrans = {
      {"accueil", "Accueil · le modèle en une minute"},
      {"decouvrir", "Découvrir · écraser une pièce"},
      {"parcours", "Parcours · les dix stations"},
      {"simulateur", "Simulateur · conditions libres, protocole libre"},
      {"interieur", "Intérieur de la pièce · cartes espace-temps et profils"},
      {"donnees", "Données · tous les essais, mesure et prévision"},
      {"constantes", "Constantes et briques · options du modèle, jeux de constantes"},
      {"validation", "Validation · validation croisée, planchers, plages d'épaisseur"},
      {"outils", "Outils avancés · calibration, sensibilité, extrapolation, identifiabilité, bilan d'eau, export"},
      {"suivi", "Suivi du calcul · pas à pas, blocs, chronométrage"},
      {"reglages", "Réglages · thème, taille du texte, mises à jour, à propos"},
  };
  for (const auto& e : ecrans) ajouter("écran", e.second, {}, e.first, e.first);
  // Sections du document (stations et pages transversales)
  for (const QVariant& v : d->sections()) {
    const QVariantMap s = v.toMap();
    QString texte;
    std::function<void(const QVariantList&)> parcourir = [&](const QVariantList& blocs) {
      for (const QVariant& b : blocs) {
        const QVariantMap m = b.toMap();
        texte += " " + m.value("html").toString() + " " + m.value("titre").toString() + " " +
                 m.value("calcule").toString();
        for (const QVariant& l : m.value("lignes").toList()) {
          const QVariantMap x = l.toMap();
          texte += " " + x.value("terme").toString() + " " + x.value("sens").toString();
        }
        parcourir(m.value("blocs").toList());
      }
    };
    parcourir(s.value("blocs").toList());
    const bool station = !s.value("station").isNull();
    ajouter(station ? "station" : "page", s.value("titre").toString(), s.value("question").toString(), "section",
            s.value("id"), texte);
  }
  // Constantes
  for (const QVariant& v : d->constantes()) {
    const QVariantMap c = v.toMap();
    ajouter("constante", c.value("nom").toString(),
            c.value("nomGroupe").toString() + " · " + d->nombre(c.value("valeur").toDouble(), 4) + " " +
                c.value("unite").toString() + " · " + c.value("statut").toString(),
            "constante", c.value("chemin"), c.value("chemin").toString() + " " + c.value("source").toString());
  }
  // Glossaire
  for (const QVariant& v : d->glossaire()) {
    const QVariantMap g = v.toMap();
    ajouter("symbole", g.value("symbole").toString(), g.value("sens").toString(), "glossaire", g.value("symbole"),
            g.value("unite").toString());
  }
  // Sources
  for (const QVariant& v : d->sources()) {
    const QVariantMap s = v.toMap();
    ajouter("source", s.value("objet").toString(), s.value("source").toString(), "sources", s.value("objet"),
            s.value("statut").toString());
  }
  // Essais
  for (const QVariant& v : d->essais()) {
    const QVariantMap e = v.toMap();
    ajouter("essai", e.value("etiquette").toString() + " (" + e.value("code").toString() + ")",
            "phase " + e.value("phase").toString(), "essai", e.value("code"));
  }
}

QVariantList Recherche::chercher(const QString& texte, int max) const {
  const QStringList mots = normaliser(texte).split(QRegularExpression("\\s+"), Qt::SkipEmptyParts);
  QVariantList out;
  if (mots.isEmpty()) return out;
  std::vector<std::pair<int, const Entree*>> res;
  for (const Entree& e : index_) {
    bool tous = true;
    int score = 0;
    for (const QString& m : mots) {
      const int iT = e.cleTitre.indexOf(m);
      if (iT >= 0) {
        score += iT == 0 ? 0 : (e.cleTitre.at(iT - 1).isLetterOrNumber() ? 20 : 5);
        continue;
      }
      if (e.cleTout.indexOf(m) >= 0) {
        score += 50;
        continue;
      }
      tous = false;
      break;
    }
    if (!tous) continue;
    const QString type = e.m.value("type").toString();
    if (type == "station" || type == "écran") score -= 10;
    if (type == "essai") score += 30;
    res.emplace_back(score, &e);
  }
  std::stable_sort(res.begin(), res.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
  for (const auto& r : res) {
    if (out.size() >= max) break;
    out << r.second->m;
  }
  return out;
}
