#include "densif6/ablation.hpp"

#include <stdexcept>

namespace densif6 {

std::vector<Brique> briques_depuis(const Json& liste) {
  std::vector<Brique> L;
  for (const Json& j : liste.elements()) {
    Brique b;
    b.cle = j.texte_ou("cle", "");
    b.nom = j.texte_ou("nom", "");
    b.remplacement = j.texte_ou("remplacement", "");
    b.station = static_cast<int>(j.nombre_ou("station", 0));
    const Json& r = j["reglages"];
    if (r["valeurs"].est_objet())
      for (const auto& kv : r["valeurs"].membres()) b.valeurs[kv.first] = kv.second.nombre();
    if (r["facteurs"].est_objet())
      for (const auto& kv : r["facteurs"].membres()) b.facteurs[kv.first] = kv.second.nombre();
    if (r["modele"].est_objet())
      for (const auto& kv : r["modele"].membres()) {
        if (kv.first == "effondrement") b.options["effondrement_cellules_ouvertes"] = kv.second.texte() == "mousse" ? 1.0 : 0.0;
        else b.options[kv.first] = kv.second.booleen() ? 1.0 : 0.0;
      }
    if (r["protocole"].est_objet()) b.mise_en_place_s = r["protocole"].nombre_ou("mise_en_place_s", -1.0);
    L.push_back(b);
  }
  return L;
}

Modele sans_brique(const Modele& m, const Brique& b, int n_couches) {
  std::map<std::string, double> v = b.valeurs;
  for (const auto& kv : b.facteurs) v[kv.first] = kv.second * valeur(m.materiau, kv.first);
  Modele s = m.avec(v);
  for (const auto& kv : b.options) s.options.drapeaux[kv.first] = kv.second;
  if (b.mise_en_place_s >= 0) s.projet.mise_en_place_s = b.mise_en_place_s;
  if (n_couches > 0) s.projet.n_couches = n_couches;
  s.preparer();
  return s;
}

std::vector<LigneAblation> ablation(const Modele& m, const std::vector<const Essai*>& essais,
                                    const std::vector<Brique>& briques, int n_couches, const Avancement& av,
                                    const std::atomic<bool>* annuler) {
  std::vector<Brique> B(1);
  B[0].cle = "reference";
  B[0].nom = "modèle complet";
  B.insert(B.end(), briques.begin(), briques.end());
  const int n = static_cast<int>(essais.size()), total = n * static_cast<int>(B.size());
  std::vector<LigneAblation> R;
  for (size_t k = 0; k < B.size(); ++k) {
    LigneAblation l;
    l.cle = B[k].cle;
    const int deja = static_cast<int>(k) * n;
    const Avancement suite = [&](int f, int, const std::string&) {
      if (av) av(deja + f, total, B[k].nom);
    };
    try {
      const std::vector<LigneEvaluation> L = evaluer(sans_brique(m, B[k], n_couches), essais, P_TOUT, false, suite, annuler);
      l.synthese = synthese(L);
      for (const auto& o : L)
        for (size_t i = 1; i < o.sigma.size(); ++i)
          if (o.sigma[i] - o.sigma[i - 1] < -0.2 * o.sigma[i - 1]) {
            l.instables.push_back(o.code);
            break;
          }
    } catch (const std::exception& ex) {  // une variante incalculable est signalée, sans arrêter les autres
      if (annuler && *annuler) throw;
      l.erreur = ex.what();
    }
    R.push_back(l);
  }
  return R;
}

}  // namespace densif6
