#include "densif6/config.hpp"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <stdexcept>

namespace densif6 {

namespace {
std::string joindre(const std::string& d, const std::string& f) {
  if (d.empty()) return f;
  const char c = d.back();
  return (c == '/' || c == '\\') ? d + f : d + "/" + f;
}

void parcourir(const Json& o, const std::string& prefixe, std::vector<InfoConstante>& out) {
  for (const auto& kv : o.membres()) {
    if (!kv.first.empty() && kv.first[0] == '_') continue;
    const Json& v = kv.second;
    if (!v.est_objet()) continue;
    if (v.contient("valeur")) {
      InfoConstante c;
      c.chemin = prefixe + kv.first;
      c.valeur = v["valeur"].nombre();
      c.unite = v.texte_ou("unite", "");
      c.etiquette = v.texte_ou("etiquette", "");
      c.source = v.texte_ou("source", "");
      c.raison = v.texte_ou("raison", "");
      c.remarque = v.texte_ou("remarque", "");
      c.inactive = v["inactive"].est_texte() ? v["inactive"].texte() : (v.booleen_ou("inactive", false) ? "option désactivée" : "");
      c.fige = v.booleen_ou("fige", false) || c.etiquette == "MES";
      const Json& pl = v["plage"];
      if (pl.est_tableau() && pl.taille() == 2) {
        c.a_plage = true;
        c.plage_min = pl[0].nombre();
        c.plage_max = pl[1].nombre();
      }
      c.brut = v;
      out.push_back(std::move(c));
    } else {
      parcourir(v, prefixe + kv.first + ".", out);
    }
  }
}
}  // namespace

std::vector<InfoConstante> constantes_depuis(const Json& materiau) {
  std::vector<InfoConstante> out;
  parcourir(materiau, "", out);
  return out;
}

Projet projet_depuis(const Json& j) {
  Projet p;
  const Json& pr = j["protocole"];
  p.mise_en_place_s = pr["mise_en_place_s"].nombre();
  p.maintien_minimal_s = pr.nombre_ou("maintien_minimal_s", 1.0);
  p.vitesse_ouverture_mm_min = pr.nombre_ou("vitesse_ouverture_mm_min", 20.0);
  p.force_suivi_N = pr.nombre_ou("force_suivi_N", 200.0);
  p.duree_suivi_s = pr.nombre_ou("duree_suivi_s", 60.0);
  p.delai_pied_a_coulisse_s = pr.nombre_ou("delai_pied_a_coulisse_s", 10.0);
  p.h_air_W_m2K = pr["h_air_W_m2K"].nombre();
  p.T_ambiante_C = pr.nombre_ou("T_ambiante_C", 20.0);
  p.h_air_ambiant_W_m2K = pr.nombre_ou("h_air_ambiant_W_m2K", 10.0);
  const Json& ma = j["machine"];
  p.raideur_kN_mm = ma["raideur_kN_mm"].nul() ? 0.0 : ma["raideur_kN_mm"].nombre();
  const Json& nu = j["numerique"];
  p.n_couches = static_cast<int>(nu["n_couches"].nombre());
  p.increment_charge = nu.nombre_ou("increment_charge", 0.002);
  p.dt_maintien_max_s = nu["dt_maintien_max_s"].nombre();
  p.dt_ouverture_s = nu.nombre_ou("dt_ouverture_s", 0.1);
  p.dt_pose_s = nu.nombre_ou("dt_pose_s", 0.5);
  p.maillage = nu.texte_ou("maillage", "tchebychev");
  const Json& ca = j["calibration"];
  if (ca.est_objet()) {
    p.cal_vitesse_mm_min = ca.nombre_ou("vitesse_mm_min", 20.0);
    if (ca["eps"].est_tableau()) {
      p.cal_eps_lo = ca["eps"][0].nombre();
      p.cal_eps_hi = ca["eps"][1].nombre();
    }
    p.cal_n_points_courbe = static_cast<int>(ca.nombre_ou("n_points_courbe", 28));
    p.cal_t_max_maintien_s = ca.nombre_ou("t_max_maintien_s", 600.0);
    const Json& ech = ca["echelles"];
    if (ech.est_objet()) {
      p.cal_echelle_charge = ech.nombre_ou("charge", p.cal_echelle_charge);
      p.cal_echelle_maintien = ech.nombre_ou("maintien", p.cal_echelle_maintien);
      p.cal_echelle_ouverture = ech.nombre_ou("ouverture", p.cal_echelle_ouverture);
    }
    p.cal_tours = static_cast<int>(ca.nombre_ou("tours", 2));
    for (const auto& et : ca["etapes"].elements()) {
      Projet::Etape e;
      e.nom = et.texte_ou("nom", "");
      for (const auto& q : et["parametres"].elements()) e.parametres.push_back(q.texte());
      p.cal_etapes.push_back(e);
    }
  }
  const Json& in = j["indicateurs"];
  if (in.est_objet()) {
    p.ind_fenetre_module_eps = in.nombre_ou("fenetre_module_eps", 0.01);
    p.ind_eps_max_module = in.nombre_ou("eps_max_module", 0.08);
    if (in["plateau_eps"].est_tableau()) {
      p.ind_plateau_lo = in["plateau_eps"][0].nombre();
      p.ind_plateau_hi = in["plateau_eps"][1].nombre();
    }
  }
  p.demi_largeur_epaisseur_mm = j["intervalles"].nombre_ou("epaisseur_demi_largeur_mm", 0.25);
  return p;
}

Modele modele_depuis(const Json& projet, const Json& materiau, const Json& modele) {
  Modele m;
  m.projet = projet_depuis(projet);
  for (const auto& c : constantes_depuis(materiau)) {
    m.materiau[c.chemin] = c.valeur;
    if (c.a_plage) m.plages[c.chemin] = {c.plage_min, c.plage_max};
    m.figees[c.chemin] = c.fige;
  }
  for (const auto& kv : modele.membres()) {
    if (!kv.first.empty() && kv.first[0] == '_') continue;
    if (kv.second.type() == Json::BOOLEEN || kv.second.est_nombre()) m.options.drapeaux[kv.first] = kv.second.nombre();
    else if (kv.first == "densification" && kv.second.est_texte()) m.options.densification = kv.second.texte();
    else if (kv.first == "effondrement" && kv.second.est_texte()) {
      m.options.effondrement = kv.second.texte();
      m.options.drapeaux["effondrement_cellules_ouvertes"] = m.options.effondrement == "mousse" ? 1.0 : 0.0;
    }
  }
  m.preparer();
  return m;
}

Configuration charger_configuration(const std::string& dossier) {
  Configuration c;
  c.projet = Json::lire_fichier(joindre(dossier, "projet.json"));
  c.materiau = Json::lire_fichier(joindre(dossier, "materiau_v6.json"));
  c.modele = Json::lire_fichier(joindre(dossier, "modele.json"));
  c.constantes = constantes_depuis(c.materiau);
  c.modele_calcul = modele_depuis(c.projet, c.materiau, c.modele);
  return c;
}

const Essai* BaseEssais::trouver(const std::string& code) const {
  for (const auto& e : essais)
    if (e.code == code) return &e;
  return nullptr;
}

namespace {
std::vector<double> tranche(const Json& ref, const std::vector<double>& c) {
  if (!ref.est_tableau() || ref.taille() != 2 || c.empty()) return {};
  const size_t o = static_cast<size_t>(ref[0].nombre()), n = static_cast<size_t>(ref[1].nombre());
  if (o + n > c.size()) throw std::runtime_error("courbes.bin trop court");
  return std::vector<double>(c.begin() + static_cast<long>(o), c.begin() + static_cast<long>(o + n));
}
std::optional<double> opt(const Json& j) {
  if (j.est_nombre()) return j.nombre();
  return std::nullopt;
}
std::string texte(const Json& j) { return j.est_texte() ? j.texte() : (j.est_nombre() ? texte_nombre(j.nombre()) : ""); }
}  // namespace

Essai essai_depuis(const Json& j, const std::vector<double>& c) {
  Essai e;
  e.code = texte(j["code"]);
  e.echantillon = texte(j["echantillon"]);
  e.phase = texte(j["phase"]);
  e.replicat = opt(j["replicat"]);
  e.H = texte(j["H"]);
  e.T_niv = texte(j["T_niv"]);
  e.v_niv = texte(j["v_niv"]);
  e.t_niv = texte(j["t_niv"]);
  e.T_plateaux_C = j["T_plateaux_C"].nombre();
  e.T_initiale_C = j["T_initiale_C"].nombre();
  e.v_mm_min = j["v_mm_min"].nombre();
  e.t_maintien_min = j["t_maintien_min"].nombre();
  e.e0_mm = j["e0_mm"].nombre();
  e.L0_mm = j["L0_mm"].nombre();
  e.W0_mm = j["W0_mm"].nombre();
  e.m_avant_g = opt(j["m_avant_g"]);
  e.m0_g = opt(j["m0_g"]);
  e.M0_pct = opt(j["M0_pct"]);
  e.rho0 = opt(j["rho0"]);
  e.T_excel_C = opt(j["T_excel_C"]);
  e.M0_source = texte(j["M0_source"]);
  e.M0_incertitude_pct = opt(j["M0_incertitude_pct"]);
  e.F_max_excel_kN = opt(j["F_max_excel_kN"]);
  e.e_apres_mm = opt(j["e_apres_mm"]);
  e.W_apres_mm = opt(j["W_apres_mm"]);
  e.L_apres_mm = opt(j["L_apres_mm"]);
  e.m_apres_g = opt(j["m_apres_g"]);
  e.taux_compression = opt(j["taux_compression"]);
  e.m0_etuve = j.booleen_ou("m0_etuve", false);
  e.utilisable = j.booleen_ou("utilisable", false);
  for (const auto& x : j["exclu"].elements()) e.exclu.push_back(texte(x));
  for (const auto& x : j["notes"].elements()) e.notes.push_back(texte(x));
  for (const auto& h : j["historique_M"].elements()) e.historique_M.emplace_back(h[0].texte(), h[1].nombre());
  e.etiquette = texte(j["etiquette"]);
  e.etiquette_courte = texte(j["etiquette_courte"]);
  const Json& cj = j["courbe"];
  if (cj.est_objet()) {
    Courbe k;
    k.fichier = texte(cj["fichier"]);
    k.t = tranche(cj["t"], c);
    k.d = tranche(cj["d"], c);
    k.F = tranche(cj["F"], c);
    k.d_bois = tranche(cj["d_bois"], c);
    k.i_fin_charge = static_cast<int>(cj.nombre_ou("i_fin_charge", 0));
    k.i_ouverture = static_cast<int>(cj.nombre_ou("i_ouverture", 0));
    k.i_suivi = static_cast<int>(cj.nombre_ou("i_suivi", 0));
    k.suivi_valide = cj.booleen_ou("suivi_valide", false);
    e.courbe = std::move(k);
  }
  const Json& mj = j["mesure"];
  if (mj.est_objet()) {
    Mesure m;
    m.charge_eps = tranche(mj["charge_eps"], c);
    m.charge_sigma = tranche(mj["charge_sigma"], c);
    m.a_maintien = mj.booleen_ou("a_maintien", false);
    m.maintien_t = tranche(mj["maintien_t"], c);
    m.maintien_r = tranche(mj["maintien_r"], c);
    const Json& oj = mj["ouverture"];
    if (oj.est_objet()) {
      MesureOuverture o;
      o.instantane_mm = oj.nombre_ou("instantane_mm", std::nan(""));
      o.differe_mm = oj.nombre_ou("differe_mm", std::nan(""));
      o.t = tranche(oj["t"], c);
      o.delta = tranche(oj["delta"], c);
      o.rem_d = tranche(oj["rem_d"], c);
      o.rem_F = tranche(oj["rem_F"], c);
      m.ouverture = std::move(o);
    }
    e.mesure = std::move(m);
  }
  return e;
}

std::vector<Segment> segments_depuis(const Json& j) {
  std::vector<Segment> out;
  for (const auto& s : j.elements()) {
    Segment g;
    const std::string t = s.texte_ou("type", "");
    if (t == "pose") g.type = POSE;
    else if (t == "charge") g.type = CHARGE;
    else if (t == "maintien") g.type = MAINTIEN;
    else if (t == "remontee" || t == "remontée") g.type = REMONTEE;
    else if (t == "force") g.type = FORCE;
    else if (t == "sortie") g.type = SORTIE;
    else throw std::runtime_error("type de segment inconnu : " + t);
    g.duree_s = s.nombre_ou("duree_s", 0.0);
    g.taux = s.nombre_ou("taux", 0.0);
    g.vitesse_mm_min = s.nombre_ou("vitesse_mm_min", 0.0);
    g.force_N = s.nombre_ou("force_N", 0.0);
    out.push_back(g);
  }
  return out;
}

Json segments_vers_json(const std::vector<Segment>& segs) {
  Json a = Json::tableau();
  for (const auto& g : segs) {
    Json o = Json::objet();
    switch (g.type) {
      case POSE: o.mettre("type", "pose"); o.mettre("duree_s", g.duree_s); break;
      case CHARGE: o.mettre("type", "charge"); o.mettre("taux", g.taux); o.mettre("vitesse_mm_min", g.vitesse_mm_min); break;
      case MAINTIEN: o.mettre("type", "maintien"); o.mettre("duree_s", g.duree_s); break;
      case REMONTEE: o.mettre("type", "remontee"); o.mettre("vitesse_mm_min", g.vitesse_mm_min); o.mettre("force_N", g.force_N); break;
      case FORCE: o.mettre("type", "force"); o.mettre("force_N", g.force_N); o.mettre("duree_s", g.duree_s); break;
      case SORTIE: o.mettre("type", "sortie"); o.mettre("duree_s", g.duree_s); break;
      default: break;
    }
    a.ajouter(std::move(o));
  }
  return a;
}

BaseEssais charger_essais(const std::string& dossier) {
  BaseEssais b;
  const Json j = Json::lire_fichier(joindre(dossier, "essais.json"));
  b.version_reference = j.texte_ou("version_reference", "");
  std::vector<double> c;
  {
    std::ifstream f(joindre(dossier, "courbes.bin"), std::ios::binary);
    if (!f) throw std::runtime_error("courbes.bin introuvable dans " + dossier);
    f.seekg(0, std::ios::end);
    const auto n = static_cast<size_t>(f.tellg());
    f.seekg(0);
    std::vector<unsigned char> octets(n);
    f.read(reinterpret_cast<char*>(octets.data()), static_cast<std::streamsize>(n));
    c.resize(n / 8);
    for (size_t k = 0; k < c.size(); ++k) {
      uint64_t u = 0;
      for (int q = 7; q >= 0; --q) u = (u << 8) | octets[k * 8 + q];  // petit-boutiste
      std::memcpy(&c[k], &u, 8);
    }
  }
  for (const auto& ej : j["essais"].elements()) b.essais.push_back(essai_depuis(ej, c));
  return b;
}

}  // namespace densif6
