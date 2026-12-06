// Lecture des dictionnaires de configuration : reproduit les accès de densif5 (configuration.valeur, dict.get,
// surcharges « params » de la calibration). C'est ici, et seulement ici, que les noms des clés JSON apparaissent.
#include "configuration.hpp"

#include <cmath>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>

namespace py = pybind11;

namespace densif::bindings {
namespace {

using materiau::NaN;

// Entrée brute à un chemin pointé ('tg_lignine.k') ; None si absente.
py::object entree(const py::handle& racine, const std::string& cle) {
  py::object obj = py::reinterpret_borrow<py::object>(racine);
  std::stringstream ss(cle);
  std::string morceau;
  while (std::getline(ss, morceau, '.')) {
    if (!py::isinstance<py::dict>(obj)) return py::none();
    py::dict d = obj.cast<py::dict>();
    if (!d.contains(morceau)) return py::none();
    obj = d[morceau.c_str()];
  }
  return obj;
}

bool existe(const py::handle& racine, const std::string& cle) { return !entree(racine, cle).is_none(); }

// configuration.valeur : nombre seul, ou champ 'valeur' d'une entrée documentée. NaN si absent.
double valeur(const py::handle& mat, const std::string& cle, double defaut = NaN) {
  py::object e = entree(mat, cle);
  if (e.is_none()) return defaut;
  if (py::isinstance<py::dict>(e)) {
    py::dict d = e.cast<py::dict>();
    if (!d.contains("valeur")) return defaut;
    return py::float_(d["valeur"]).cast<double>();
  }
  return py::float_(e).cast<double>();
}

// params.get(cle, defaut) (surcharges de calibration).
double surcharge(const py::object& params, const char* cle, double defaut) {
  if (params.is_none()) return defaut;
  py::dict d = params.cast<py::dict>();
  if (!d.contains(cle) || d[cle].is_none()) return defaut;
  return py::float_(d[cle]).cast<double>();
}

std::string texte(const py::handle& racine, const std::string& cle, const std::string& defaut) {
  py::object e = entree(racine, cle);
  return e.is_none() ? defaut : e.cast<std::string>();
}

[[noreturn]] void inconnu(const std::string& quoi, const std::string& v) {
  throw std::invalid_argument(quoi + " inconnu(e) : " + v);
}

}  // namespace

materiau::Parametres parametres_depuis_config(const py::dict& mat, const py::dict& modele, const py::object& params) {
  using namespace materiau;
  Parametres p;
  const char* noms[2] = {"lignine", "hemicelluloses"};
  const char* cles_tg[2] = {"tg_lignine", "tg_hemicelluloses"};

  // tg.py
  p.Tg_eau_C = valeur(mat, "eau.Tg_C");
  for (int i = 0; i < 2; ++i) {
    const std::string c = cles_tg[i];
    p.tg[i] = {valeur(mat, c + ".Tg_sec_C"), valeur(mat, c + ".k"), valeur(mat, c + ".q")};
    const std::string loi = texte(modele, std::string("tg.") + noms[i], "");
    if (loi == "kwei") p.loi_tg[i] = LoiTg::kwei;
    else if (loi == "gordon_taylor_v4") p.loi_tg[i] = LoiTg::gordon_taylor_v4;
    else inconnu("loi de Tg", loi);
    p.partage[i] = valeur(mat, std::string("partage_eau.") + noms[i]);
  }
  const std::string eau = texte(modele, "eau_constituants", "bois");
  if (eau == "bois") p.eau = EauConstituants::bois;
  else if (eau == "partage") p.eau = EauConstituants::partage;
  else inconnu("eau_constituants", eau);
  p.gt_Tg_sec_C = valeur(mat, "tg_gordon_taylor_v4.Tg_sec_C");
  p.gt_k = valeur(mat, "tg_gordon_taylor_v4.k");

  // paroi.py, loi « constituants »
  {
    const double c = valeur(mat, "composition.cellulose"), h = valeur(mat, "composition.hemicelluloses"),
                 l = valeur(mat, "composition.lignine");
    const double s = c + h + l;
    p.f_cellulose = c / s;
    p.f_hemicelluloses = h / s;
    p.f_lignine = l / s;
  }
  p.E_sec_MPa[0] = valeur(mat, "constituants.lignine_E_sec_MPa");
  p.E_caoutchouc_MPa[0] = valeur(mat, "constituants.lignine_E_caoutchouc_MPa");
  p.M_ref_pct[0] = valeur(mat, "constituants.reference_mesures.M_lignine_pct");
  p.E_sec_MPa[1] = valeur(mat, "constituants.hemicelluloses_E_sec_MPa");
  p.E_caoutchouc_MPa[1] = valeur(mat, "constituants.hemicelluloses_E_caoutchouc_MPa");
  p.M_ref_pct[1] = valeur(mat, "constituants.reference_mesures.M_hemicelluloses_pct");
  p.T_ref_C = valeur(mat, "constituants.reference_mesures.T_C");
  p.pente_vitreuse_par_C = valeur(mat, "constituants.pente_vitreuse_par_C");
  p.largeur_transition_C = valeur(mat, "constituants.largeur_transition_C");
  p.E_cellulose_transverse_MPa = valeur(mat, "constituants.cellulose_E_transverse_MPa");
  p.halpin_tsai_xi = valeur(mat, "constituants.halpin_tsai_xi");
  const std::string loi_paroi = texte(modele, "paroi.loi", "constituants");
  if (loi_paroi == "en_place") p.loi_paroi = LoiParoi::en_place;
  else if (loi_paroi == "constituants") p.loi_paroi = LoiParoi::constituants;
  else inconnu("loi de paroi", loi_paroi);
  const std::string matrice = texte(modele, "paroi.matrice", "reuss");
  if (matrice == "reuss") p.matrice = Matrice::reuss;
  else if (matrice == "voigt") p.matrice = Matrice::voigt;
  else inconnu("matrice", matrice);

  // paroi.py, loi « en_place » (module_paroi_en_place et pente_vitreuse_en_place)
  if (existe(mat, "paroi_en_place")) {
    ParoiEnPlace& e = p.en_place;
    const std::string c = "paroi_en_place";
    e.Es_v_MPa = surcharge(params, "Es_v_MPa", valeur(mat, c + ".Es_v_MPa"));
    e.r = surcharge(params, "r", valeur(mat, c + ".r"));
    e.w_C = surcharge(params, "w_C", valeur(mat, c + ".w_C"));
    e.s_calibree = existe(mat, c + ".ramollissement_vitreux_par_C");
    if (e.s_calibree)
      e.s = -surcharge(params, "s_v", valeur(mat, c + ".ramollissement_vitreux_par_C"));
    else
      e.s = valeur(mat, c + ".pente_vitreuse_par_C");
    const std::string trans = texte(mat, c + ".transition", "lignine");
    std::string cle;
    if (trans == "lignine") cle = "tg_lignine";
    else if (trans == "hemicelluloses") cle = "tg_hemicelluloses";
    else inconnu("transition de la paroi en place", trans);
    e.Tg_sec_C = surcharge(params, "Tg_sec_C",
                           existe(mat, c + ".Tg_sec_C") ? valeur(mat, c + ".Tg_sec_C") : valeur(mat, cle + ".Tg_sec_C"));
    e.k = surcharge(params, "k_lig", existe(mat, c + ".k_lignine_en_place") ? valeur(mat, c + ".k_lignine_en_place")
                                                                             : valeur(mat, cle + ".k"));
    e.q = valeur(mat, cle + ".q");
    e.T_star_ref_C = valeur(mat, c + ".T_star_ref_C");
    e.s_r = surcharge(params, "s_r", valeur(mat, c + ".pente_transition_par_C", 0.0));
    e.largeur_transition_C = valeur(mat, c + ".largeur_transition_C", 5.0);
  }

  // proprietes_thermiques.py
  p.cond_A = valeur(mat, "thermique.conductivite_A");
  p.cond_B = valeur(mat, "thermique.conductivite_B");
  p.cond_C = valeur(mat, "thermique.conductivite_C");
  p.c0_a = valeur(mat, "thermique.c0_a");
  p.c0_b = valeur(mat, "thermique.c0_b");
  p.c_eau = valeur(mat, "thermique.c_eau");
  p.Ac_b1 = valeur(mat, "thermique.Ac_b1");
  p.Ac_b2 = valeur(mat, "thermique.Ac_b2");
  p.Ac_b3 = valeur(mat, "thermique.Ac_b3");

  // elastique.py, effondrement.py
  const std::string sc = "solide_cellulaire";
  p.C_module = valeur(mat, sc + ".C_module");
  p.C_flambement = valeur(mat, sc + ".C_flambement");
  p.C_plastique = valeur(mat, sc + ".C_plastique");
  p.deformation_ecoulement_paroi = valeur(mat, sc + ".deformation_ecoulement_paroi");
  p.kappa = surcharge(params, "kappa", valeur(mat, sc + ".kappa"));
  if (existe(mat, sc + ".exposant_densite")) {
    p.exposant_densite = valeur(mat, sc + ".exposant_densite");
    p.exposant_densite_actif = p.exposant_densite != 3.0;
  }
  p.rho_rel_reference = valeur(mat, sc + ".rho_rel_reference");
  const std::string eff = texte(modele, "effondrement", "flambement");
  if (eff == "proportionnel") p.effondrement = Effondrement::proportionnel;
  else if (eff == "flambement") p.effondrement = Effondrement::flambement;
  else if (eff == "plastique") p.effondrement = Effondrement::plastique;
  else if (eff == "minimum") p.effondrement = Effondrement::minimum;
  else inconnu("mécanisme d'effondrement", eff);
  p.rho_paroi = valeur(mat, "rho_paroi");
  p.alpha_densification = valeur(mat, sc + ".alpha_densification");

  // loi_couche.py (etats_couches), couches_serie.py, densification.py
  p.D_densification = valeur(mat, sc + ".D_densification");
  p.dispersion_effondrement = valeur(mat, sc + ".dispersion_effondrement");
  p.exposant_densification = valeur(mat, sc + ".exposant_densification");
  p.dispersion_densite = valeur(mat, sc + ".dispersion_densite", 0.0);
  p.beta_effondrement = valeur(mat, sc + ".effondrement_progressif_beta", 0.0);
  p.eps_t_effondrement = valeur(mat, sc + ".effondrement_progressif_eps", 0.02);
  p.pic_effondrement = valeur(mat, sc + ".pic_effondrement", 0.0);
  p.longueur_bande_mm = valeur(mat, sc + ".longueur_bande_mm", 0.0);
  p.fermeture_lumens = valeur(mat, sc + ".fermeture_lumens", 0.0);
  p.exposant_contact_paroi = valeur(mat, sc + ".exposant_contact_paroi", 1.0);
  p.M_saturation_parois_pct = valeur(mat, sc + ".M_saturation_parois_pct");
  p.chi_D = surcharge(params, "chi_D", valeur(mat, sc + ".ramollissement_densification", 0.0));
  {
    const std::string c = "paroi_en_place";
    p.psi = valeur(mat, c + ".fraction_ramollissement_instantane", 1.0);
    p.psi_r = surcharge(params, "psi_r", valeur(mat, c + ".fraction_transition_instantanee", 1.0));
    const double s_E = surcharge(params, "s_E", valeur(mat, c + ".ramollissement_vitreux_elastique_par_C"));
    const double s_rE = surcharge(params, "s_rE", valeur(mat, c + ".pente_transition_elastique_par_C"));
    p.s_E_present = !std::isnan(s_E);
    p.s_rE_present = !std::isnan(s_rE);
    p.s_E = s_E;
    p.s_rE = s_rE;
    p.module_effondre_elastique = texte(mat, c + ".module_effondre", "elastique") == "elastique";
  }
  const std::string dens = texte(modele, "densification", "gibson_ashby");
  if (dens == "gibson_ashby") p.loi_densification = LoiDensification::gibson_ashby;
  else if (dens == "additive") p.loi_densification = LoiDensification::additive;
  else inconnu("loi de densification", dens);
  {
    py::object g = entree(modele, "gonflement_paroi");  // true, false ou "initiale" (vrai au sens de Python)
    p.gonflement_paroi = !g.is_none() && py::bool_(g).cast<bool>();
  }

  // sechage.py
  p.diffusivite_vapeur_m2_s = valeur(mat, "hydrique.diffusivite_vapeur_m2_s");
  p.diffusivite_vapeur_transverse_m2_s = valeur(mat, "hydrique.diffusivite_vapeur_transverse_m2_s", 0.0);
  p.coefficient_biot = valeur(mat, "hydrique.coefficient_biot", 0.0);
  return p;
}

namespace {
double attribut(const py::object& o, const char* nom, double defaut = NaN) {
  if (!py::hasattr(o, nom)) return defaut;
  py::object v = o.attr(nom);
  return v.is_none() ? defaut : py::float_(v).cast<double>();
}
bool vrai(const py::object& o) { return !o.is_none() && py::bool_(o).cast<bool>(); }
}  // namespace

resolution::ReglagesProtocole reglages_protocole(const py::dict& projet, const py::dict& mat) {
  resolution::ReglagesProtocole r;
  py::object pr = entree(projet, "protocole");
  r.resistance_contact_m2K_W = valeur(pr, "resistance_contact_m2K_W", 0.0);
  if (existe(mat, "contact")) r.resistance_contact_m2K_W = valeur(mat, "contact.resistance_m2K_W");
  py::object h_pose = entree(pr, "h_contact_pose_W_m2K");
  if (vrai(h_pose)) {
    r.contact_pose_convection = true;
    r.h_contact_pose_W_m2K = py::float_(h_pose).cast<double>();
  }
  if (existe(mat, "contact.resistance_pose_m2K_W")) {
    r.contact_pose_resistance = true;
    r.resistance_pose_m2K_W = valeur(mat, "contact.resistance_pose_m2K_W");
  }
  r.h_air_W_m2K = valeur(pr, "h_air_W_m2K", 20.0);
  r.mise_en_place_s = valeur(pr, "mise_en_place_s", 0.0);
  return r;
}

resolution::ConditionsEssai conditions_essai(const py::object& e) {
  resolution::ConditionsEssai c;
  c.T_plateaux_C = attribut(e, "T_plateaux_C");
  c.v_mm_min = attribut(e, "v_mm_min");
  c.t_maintien_min = attribut(e, "t_maintien_min");
  c.e0_mm = attribut(e, "e0_mm");
  const double taux = attribut(e, "taux_compression", 0.0);
  c.taux_compression = taux != 0.0 ? taux : 0.60;   // « or 0.60 » de la référence
  return c;
}

resolution::Piece piece(const py::object& e) {
  resolution::Piece p;
  p.e0_mm = attribut(e, "e0_mm");
  p.rho0 = attribut(e, "rho0");
  p.M0_pct = attribut(e, "M0_pct");
  p.T_initiale_C = attribut(e, "T_initiale_C");
  p.W0_mm = attribut(e, "W0_mm");
  p.L0_mm = attribut(e, "L0_mm");
  p.v_mm_min = attribut(e, "v_mm_min");
  return p;
}

resolution::ConstantesOuverture constantes_ouverture(const py::dict& config) {
  const py::dict mat = config["materiau"].cast<py::dict>(), projet = config["projet"].cast<py::dict>();
  resolution::ConstantesOuverture k;
  const std::string sc = "solide_cellulaire.";
  k.lambda = valeur(mat, sc + "recouvrance_contacts");
  k.phi = valeur(mat, sc + "fraction_recouvrance_instantanee", 0.62);
  k.tau = valeur(mat, sc + "temps_recouvrance_differee_s", 6.9);
  k.beta = valeur(mat, sc + "exposant_recouvrance_differee", 0.72);
  k.p = valeur(mat, sc + "exposant_forme_remontee", 1.4);
  k.q = valeur(mat, sc + "exposant_recouvrance_differee_r", 1.0);
  k.contact_log = valeur(mat, sc + "recouvrance_instantanee_loi_contact", 1.0);
  k.forme_humidite = texte(mat, sc + "recouvrance_humidite.forme", "aucune");
  k.M_c_pct = valeur(mat, sc + "recouvrance_humidite.M_c_pct", 0.0);
  k.M_ref_pct = valeur(mat, sc + "recouvrance_humidite.M_ref_pct", 10.0);
  if (k.forme_humidite != "aucune" && k.forme_humidite != "M" && k.forme_humidite != "M_plus_Mc")
    inconnu("forme de la recouvrance pondérée par l'humidité", k.forme_humidite);
  const std::string pr = "protocole.";
  k.F_suivi_N = valeur(projet, pr + "force_suivi_N", 200.0);
  k.t_suivi_s = valeur(projet, pr + "duree_suivi_s", 60.0);
  k.t_sortie_s = valeur(projet, pr + "delai_mesure_epaisseur_s", 10.0);
  k.maintien_minimal_s = valeur(projet, pr + "maintien_minimal_s", 1.0);
  k.T_ambiante_C = valeur(projet, pr + "T_ambiante_C", 20.0);
  k.h_air_ambiant_W_m2K = valeur(projet, pr + "h_air_ambiant_W_m2K", 10.0);
  return k;
}

resolution::OptionsIntegrateur options_integrateur(const py::dict& config, const py::object& params,
                                                   const std::string& mode, const py::object& n, const py::object& dt,
                                                   const py::object& essai) {
  const py::dict projet = config["projet"].cast<py::dict>(), mat = config["materiau"].cast<py::dict>(),
                 modele = config["modele"].cast<py::dict>();
  resolution::OptionsIntegrateur o;
  o.n_couches = vrai(n) ? n.cast<std::size_t>() : static_cast<std::size_t>(valeur(projet, "numerique.n_couches"));
  o.dt_s = vrai(dt) ? dt.cast<double>() : valeur(projet, "numerique.dt_s");
  o.dt_maintien_max_s = valeur(projet, "numerique.dt_maintien_max_s", 2.0);
  const double k = valeur(projet, "machine.raideur_kN_mm", 0.0);
  o.k_N_mm = (k != 0.0 && !std::isnan(k)) ? k * 1000.0 : 0.0;
  if (mode != "couches" && mode != "moyenne") inconnu("mode", mode);
  o.mode_moyenne = mode == "moyenne";
  o.sechage = texte(modele, "hydrique", "constante") == "sechage_surface";
  o.visqueux = texte(modele, "viscosite", "aucune") == "eyring_log";
  o.deux_branches = vrai(entree(modele, "contacts_elastiques"));
  {
    py::object g = entree(modele, "gonflement_paroi");
    o.gonflement_initial = py::isinstance<py::str>(g) && g.cast<std::string>() == "initiale";
  }
  if (vrai(entree(modele, "profil_humidite_initial")) && valeur(mat, "hydrique.diffusion_transverse_m2_s", 0.0) > 0 &&
      py::hasattr(essai, "historique_M") && vrai(essai.attr("historique_M")))
    throw std::invalid_argument("profil d'humidité initial (E7, modele.profil_humidite_initial) : pas encore porté en C++");
  if (o.visqueux) {
    o.C_visc = surcharge(params, "C_visc", valeur(mat, "viscosite.C"));
    o.biot = valeur(mat, "hydrique.coefficient_biot", 0.0);
    o.mecanosorption = valeur(mat, "viscosite.mecanosorption", 0.0);
    o.E_ms_vitreux = texte(mat, "viscosite.mecanosorption_module", "couche") == "vitreux";
    o.retrait_par_pct = valeur(mat, "hydrique.retrait_par_pct", 0.0);
    o.temps_fixation_s = surcharge(params, "tau_f", valeur(mat, "solide_cellulaire.temps_fixation_s", 0.0));
  }
  o.expansion_laterale = valeur(mat, "solide_cellulaire.expansion_laterale", 0.0);
  return o;
}

InfoParametre info_parametre(const py::dict& mat, const std::string& nom) {
  // courbes.CHEMINS (densif5/calibration/courbes.py)
  static const std::map<std::string, std::string> chemins = {
      {"Es_v_MPa", "paroi_en_place.Es_v_MPa"}, {"kappa", "solide_cellulaire.kappa"},
      {"delta", "solide_cellulaire.dispersion_effondrement"}, {"alpha", "solide_cellulaire.alpha_densification"},
      {"r", "paroi_en_place.r"}, {"w_C", "paroi_en_place.w_C"}, {"Tg_sec_C", "paroi_en_place.Tg_sec_C"},
      {"dispersion", "solide_cellulaire.dispersion_densite"}, {"D_v", "hydrique.diffusivite_vapeur_m2_s"},
      {"m", "solide_cellulaire.exposant_densification"}, {"C_visc", "viscosite.C"},
      {"s_r", "paroi_en_place.pente_transition_par_C"}, {"k_lig", "paroi_en_place.k_lignine_en_place"},
      {"D_vt", "hydrique.diffusivite_vapeur_transverse_m2_s"}, {"n_rho", "solide_cellulaire.exposant_densite"},
      {"beta", "solide_cellulaire.effondrement_progressif_beta"}, {"eps_t", "solide_cellulaire.effondrement_progressif_eps"},
      {"R_c", "contact.resistance_m2K_W"}, {"R_pose", "contact.resistance_pose_m2K_W"},
      {"D_dens", "solide_cellulaire.D_densification"}, {"l_bande", "solide_cellulaire.longueur_bande_mm"},
      {"chi", "solide_cellulaire.exposant_contact_paroi"}, {"pic", "solide_cellulaire.pic_effondrement"},
      {"biot", "hydrique.coefficient_biot"}, {"nu_A", "solide_cellulaire.expansion_laterale"},
      {"s_v", "paroi_en_place.ramollissement_vitreux_par_C"}, {"psi", "paroi_en_place.fraction_ramollissement_instantane"},
      {"theta_cl", "solide_cellulaire.fermeture_lumens"}, {"tau_f", "solide_cellulaire.temps_fixation_s"},
      {"mu_ms", "viscosite.mecanosorption"}, {"beta_sh", "hydrique.retrait_par_pct"},
      {"psi_r", "paroi_en_place.fraction_transition_instantanee"}, {"D_hum", "hydrique.diffusion_transverse_m2_s"},
      {"chi_D", "solide_cellulaire.ramollissement_densification"},
      {"s_E", "paroi_en_place.ramollissement_vitreux_elastique_par_C"},
      {"s_rE", "paroi_en_place.pente_transition_elastique_par_C"}};
  const auto it = chemins.find(nom);
  if (it == chemins.end()) inconnu("paramètre de calibration", nom);
  InfoParametre r;
  py::object e = entree(mat, it->second);
  if (e.is_none()) return r;
  r.present = true;
  r.valeur = valeur(mat, it->second);
  if (py::isinstance<py::dict>(e)) {
    py::dict d = e.cast<py::dict>();
    if (d.contains("plage_litterature") && !d["plage_litterature"].is_none()) {
      py::sequence pl = d["plage_litterature"].cast<py::sequence>();
      r.bas = py::float_(pl[0]).cast<double>();
      r.haut = py::float_(pl[1]).cast<double>();
      r.plage = true;
    }
    r.fige = (d.contains("etiquette") && py::str(d["etiquette"]).cast<std::string>() == "MES") ||
             (d.contains("fige") && py::bool_(d["fige"]).cast<bool>());
  }
  return r;
}

}  // namespace densif::bindings
