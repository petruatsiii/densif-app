#include "suivi.h"

#include "conversion.h"
#include "donnees.h"
#include "sortie_simu.h"

using namespace densif6;

namespace {
// Grandeurs que chaque bloc reçoit et modifie (noms de SortieSimu::valeurs, ou scalaires préfixés par « : »)
const std::vector<std::vector<const char*>>& grandeursBloc() {
  static const std::vector<std::vector<const char*>> g = {
      {":t", ":dt", ":segment"},                    // pas de temps
      {"M", "Mmoy", "aw", "dM", "retrait", "T"},                       // eau
      {"T"},                                        // chaleur
      {"TgL", "TsL", "TsH", "logTau", "Ew", "sys", "s_c", "logTauFix"},  // propriétés
      {":sigma", ":u", "x", "eps", "h", "rho"},     // mécanique
      {"memoire", "memoire_stockee", "mecanosorption"},  // mémoire
  };
  return g;
}

double scalaire(const Etat& e, const QString& n) {
  if (n == "t") return e.t;
  if (n == "dt") return e.dt;
  if (n == "segment") return e.segment;
  if (n == "sigma") return e.sigma;
  if (n == "u") return e.u;
  return NAN;
}
}  // namespace

Suivi::Suivi(QObject* parent) : QObject(parent) {
  connect(Donnees::instance(), &Donnees::modeleChange, this, &Suivi::reinitialiser);
}

void Suivi::setCode(const QString& c) {
  if (c == code_) return;
  code_ = c;
  emit codeChange();
  reinitialiser();
}

void Suivi::reinitialiser() {
  sim_.reset();
  dernier_ = -1;
  echange_.clear();
  const Essai* e = Donnees::instance()->essai(code_.toStdString());
  if (e) {
    const auto m = Donnees::instance()->modele();
    try {
      sim_ = std::make_unique<Simulation>(*m, *e, protocole_standard(*e, m->projet));
    } catch (const std::exception&) {
      sim_.reset();
    }
  }
  emit change();
}

void Suivi::unBloc() {
  if (!sim_ || sim_->fini()) return;
  const Etat avant = sim_->etat();
  const int b = sim_->sous_calcul();
  const Etat apres = sim_->etat();
  dernier_ = b;
  echange_.clear();
  if (b >= 0 && b < static_cast<int>(grandeursBloc().size())) {
    for (const char* g : grandeursBloc()[static_cast<size_t>(b)]) {
      QString n = QString::fromLatin1(g);
      QVariantMap x;
      if (n.startsWith(':')) {
        n = n.mid(1);
        x["nom"] = n;
        x["scalaire"] = true;
        x["avant"] = nombreOuNul(scalaire(avant, n));
        x["apres"] = nombreOuNul(scalaire(apres, n));
      } else {
        const auto va = SortieSimu::valeurs(avant, n), vb = SortieSimu::valeurs(apres, n);
        if (va.empty() || vb.empty()) continue;
        x["nom"] = n;
        x["scalaire"] = false;
        x["avantFace"] = nombreOuNul(va.front());
        x["apresFace"] = nombreOuNul(vb.front());
        x["avantCoeur"] = nombreOuNul(va[va.size() / 2]);
        x["apresCoeur"] = nombreOuNul(vb[vb.size() / 2]);
        x["profilAvant"] = QVariant::fromValue(versListe(va));
        x["profilApres"] = QVariant::fromValue(versListe(vb));
      }
      for (const auto& gr : SortieSimu::grandeurs())
        if (gr.nom == n) x["titre"] = gr.titre, x["unite"] = gr.unite, x["domaine"] = gr.domaine;
      echange_ << x;
    }
  }
  emit change();
}

void Suivi::unPas() {
  if (!sim_ || sim_->fini()) return;
  do {
    unBloc();
  } while (sim_ && !sim_->fini() && sim_->bloc_suivant() != Simulation::PAS_DE_TEMPS);
}

void Suivi::pas(int n) {
  if (!sim_) return;
  for (int k = 0; k < n && !sim_->fini(); ++k) {
    if (k + 1 < n) {
      // les pas intermédiaires sans détail (plus rapide)
      if (sim_->bloc_suivant() == Simulation::PAS_DE_TEMPS) {
        sim_->pas();
        continue;
      }
    }
    unPas();
  }
  emit change();
}

void Suivi::finSegment() {
  if (!sim_) return;
  const int seg = sim_->etat().segment;
  while (!sim_->fini() && sim_->etat().segment == seg) {
    if (sim_->bloc_suivant() == Simulation::PAS_DE_TEMPS) sim_->pas();
    else sim_->sous_calcul();
  }
  dernier_ = -1;
  echange_.clear();
  emit change();
}

QVariantMap Suivi::etat() const {
  QVariantMap m;
  if (!sim_) return m;
  const Etat e = sim_->etat();
  m["t"] = e.t;
  m["dt"] = e.dt;
  m["sigma"] = e.sigma;
  m["u"] = e.u;
  m["segment"] = e.segment;
  m["nomSegment"] = QString::fromUtf8(nom_segment(e.type_segment));
  m["nPas"] = e.n_pas;
  m["fini"] = e.fini;
  for (const auto& g : SortieSimu::grandeurs()) m[g.nom] = QVariant::fromValue(versListe(SortieSimu::valeurs(e, g.nom)));
  return m;
}

QVariantList Suivi::chronos() const {
  QVariantList l;
  if (!sim_) return l;
  const Chronos& c = sim_->chronos();
  for (int b = 0; b < Simulation::N_BLOCS; ++b) {
    QVariantMap x;
    x["bloc"] = b;
    x["nom"] = QString::fromUtf8(Simulation::nom_bloc(b));
    x["station"] = Simulation::station_du_bloc(b);
    x["secondes"] = c.secondes[static_cast<size_t>(b)];
    l << x;
  }
  return l;
}

QVariantList Suivi::blocs() const {
  QVariantList l;
  for (int b = 0; b < Simulation::N_BLOCS; ++b) {
    QVariantMap x;
    x["bloc"] = b;
    x["nom"] = QString::fromUtf8(Simulation::nom_bloc(b));
    x["station"] = Simulation::station_du_bloc(b);
    l << x;
  }
  return l;
}
