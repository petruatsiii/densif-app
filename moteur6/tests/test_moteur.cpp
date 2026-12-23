// Tests du moteur sans Python : chargement du contenu, simulation de D8a.2, cohérence physique.
#include <cmath>

#include "densif6/config.hpp"
#include "verif.hpp"

using namespace densif6;

namespace {
const std::string CONTENU = DENSIF6_CONTENU;
}

TEST(moteur, chargement) {
  const Configuration c = charger_configuration(CONTENU + "/config");
  VERIF_EGAL(c.modele_calcul.p.size(), static_cast<size_t>(N_PARAM));
  VERIF(c.constantes.size() > 50);
  const BaseEssais b = charger_essais(CONTENU + "/donnees");
  VERIF(b.essais.size() >= 70);
  const Essai* e = b.trouver("D8a.2");
  VERIF(e != nullptr);
  if (e) {
    VERIF(e->courbe.has_value());
    VERIF(e->mesure.has_value());
    VERIF(e->historique_M.size() >= 2);
  }
}

TEST(moteur, entrees_impossibles_refusees) {
  const Configuration c = charger_configuration(CONTENU + "/config");
  const BaseEssais b = charger_essais(CONTENU + "/donnees");
  auto refuse = [&](double rho0, double M0, double e0) {
    Essai e = *b.trouver("D8a.2");
    e.rho0 = rho0;
    e.M0_pct = M0;
    e.e0_mm = e0;
    try {
      simuler(c.modele_calcul, e);
    } catch (const std::invalid_argument&) {
      return true;
    }
    return false;
  };
  VERIF(refuse(0.0, 12.0, 20.0));
  VERIF(refuse(std::nan(""), 12.0, 20.0));
  VERIF(refuse(1600.0, 12.0, 20.0));
  VERIF(refuse(365.0, -1.0, 20.0));
  VERIF(refuse(365.0, 12.0, 0.0));
  VERIF(!refuse(365.0, 0.0, 20.0));  // bois sec : permis
}

TEST(moteur, simulation_D8a2) {
  const Configuration c = charger_configuration(CONTENU + "/config");
  const BaseEssais b = charger_essais(CONTENU + "/donnees");
  const Essai& e = *b.trouver("D8a.2");
  Simulation s(c.modele_calcul, e);
  s.simuler();
  const Resultat r = s.resultat();
  std::vector<double> eps, sig;
  r.charge(eps, sig);
  VERIF(eps.size() > 100);
  VERIF(eps.back() > 0.4 && eps.back() < 0.7);
  VERIF(sig.back() > 1.0 && sig.back() < 200.0);
  const double ea = r.epaisseur_apres_mm();
  VERIF(ea > 0.4 * e.e0_mm && ea < e.e0_mm);
  // pas à pas = d'un seul coup
  Simulation s2(c.modele_calcul, e);
  while (!s2.fini()) s2.sous_calcul();
  const Resultat r2 = s2.resultat();
  VERIF_EGAL(r2.t.size(), r.t.size());
  VERIF_EGAL(r2.sigma_MPa.back(), r.sigma_MPa.back());
}
