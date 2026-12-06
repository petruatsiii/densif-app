// Lecture des dictionnaires de configuration : reproduit les accès de densif5 (configuration.valeur, dict.get,
// surcharges « params » de la calibration). C'est ici, et seulement ici, que les noms des clés JSON apparaissent.
#include "configuration.hpp"

#include <cmath>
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
    py::object g = entree(modele, "gonflement_paroi");
    p.gonflement_paroi = !g.is_none() && g.cast<bool>();
  }

  // sechage.py
  p.diffusivite_vapeur_m2_s = valeur(mat, "hydrique.diffusivite_vapeur_m2_s");
  p.diffusivite_vapeur_transverse_m2_s = valeur(mat, "hydrique.diffusivite_vapeur_transverse_m2_s", 0.0);
  p.coefficient_biot = valeur(mat, "hydrique.coefficient_biot", 0.0);
  return p;
}

}  // namespace densif::bindings
