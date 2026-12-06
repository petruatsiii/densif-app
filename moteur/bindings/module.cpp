// Module Python densif_core : seule porte d'entrée de l'interface vers le moteur C++.
// L'interface n'effectue aucun calcul physique : elle appelle ces fonctions.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <stdexcept>
#include <string>

#include "configuration.hpp"
#include "densif/hydrique/sechage.hpp"
#include "densif/materiau/paroi.hpp"
#include "densif/materiau/proprietes_thermiques.hpp"
#include "densif/materiau/solide_cellulaire.hpp"
#include "densif/materiau/tg.hpp"
#include "densif/numerique/tridiagonal.hpp"
#include "densif/thermique/analytique.hpp"
#include "densif/thermique/conduction.hpp"
#include "densif/version.hpp"

namespace py = pybind11;
using Tab = py::array_t<double, py::array::c_style | py::array::forcecast>;
using densif::materiau::Parametres;
namespace mat = densif::materiau;
namespace th = densif::thermique;
namespace hy = densif::hydrique;

namespace {

Tab tridiagonal(Tab a, Tab b, Tab c, Tab d) {
  const auto n = static_cast<std::size_t>(b.size());
  if (static_cast<std::size_t>(a.size()) != n || static_cast<std::size_t>(c.size()) != n ||
      static_cast<std::size_t>(d.size()) != n)
    throw std::invalid_argument("tridiagonal : a, b, c et d doivent avoir la même taille");
  Tab x(static_cast<py::ssize_t>(n));
  std::vector<double> w(n);
  {
    py::gil_scoped_release libre;
    densif::numerique::resoudre_tridiagonal(a.data(), b.data(), c.data(), d.data(), x.mutable_data(), w.data(), n);
  }
  return x;
}

mat::Constituant constituant(const std::string& nom) {
  if (nom == "lignine") return mat::Constituant::lignine;
  if (nom == "hemicelluloses") return mat::Constituant::hemicelluloses;
  throw std::invalid_argument("constituant inconnu : " + nom + " (attendu : lignine, hemicelluloses)");
}

mat::Effondrement mecanisme(const std::string& nom) {
  if (nom == "proportionnel") return mat::Effondrement::proportionnel;
  if (nom == "flambement") return mat::Effondrement::flambement;
  if (nom == "plastique") return mat::Effondrement::plastique;
  if (nom == "minimum") return mat::Effondrement::minimum;
  throw std::invalid_argument("mécanisme d'effondrement inconnu : " + nom);
}

std::vector<double> vers_vecteur(const Tab& t) { return std::vector<double>(t.data(), t.data() + t.size()); }
Tab vers_tableau(const std::vector<double>& v) { return Tab(static_cast<py::ssize_t>(v.size()), v.data()); }

// tau : un nombre (même valeur pour toutes les couches) ou un tableau d'une valeur par couche.
std::vector<double> tau_par_couche(const py::object& tau, std::size_t n) {
  Tab t = Tab::ensure(tau);
  if (!t) throw std::invalid_argument("secher : tau_s doit être un nombre ou un tableau");
  if (t.ndim() == 0 || t.size() == 1) return std::vector<double>(n, *t.data());
  if (static_cast<std::size_t>(t.size()) != n) throw std::invalid_argument("secher : une valeur de tau par couche");
  return vers_vecteur(t);
}

void lier_materiau(py::module_& m) {
  py::class_<Parametres>(m, "Parametres",
                         "Paramètres matériau typés (depuis config['materiau'], config['modele'] et les surcharges "
                         "de calibration). Construire avec parametres(mat, modele, params=None).")
      .def_readonly("Tg_eau_C", &Parametres::Tg_eau_C)
      .def_readonly("rho_paroi", &Parametres::rho_paroi)
      .def_readonly("kappa", &Parametres::kappa)
      .def_readonly("diffusivite_vapeur_m2_s", &Parametres::diffusivite_vapeur_m2_s)
      .def_property_readonly("Es_v_MPa", [](const Parametres& p) { return p.en_place.Es_v_MPa; });
  m.def("parametres", &densif::bindings::parametres_depuis_config, py::arg("mat"), py::arg("modele"),
        py::arg("params") = py::none(), "Paramètres matériau typés (lecture identique à densif5).");

  m.def("kwei", py::vectorize(&mat::kwei), py::arg("w_eau"), py::arg("Tg_sec_C"), py::arg("Tg_eau_C"), py::arg("k"),
        py::arg("q"), "Tg (°C), équation de Kwei.");
  m.def("gordon_taylor", py::vectorize(&mat::gordon_taylor), py::arg("w_eau"), py::arg("Tg_sec_C"),
        py::arg("Tg_eau_C"), py::arg("k"));
  m.def("fraction_eau", py::vectorize(&mat::fraction_eau), py::arg("M_pct"));
  m.def("Tg", py::vectorize([](double M, std::string c, Parametres& p) {
          return mat::Tg(M, constituant(c), p);
        }), py::arg("M_pct"), py::arg("constituant"), py::arg("p"), "Tg (°C) du constituant à l'humidité M (%).");
  m.def("T_reduite", py::vectorize([](double T, double M, std::string c, Parametres& p) {
          return mat::T_reduite(T, M, constituant(c), p);
        }), py::arg("T_C"), py::arg("M_pct"), py::arg("constituant"), py::arg("p"));

  m.def("module_constituant", py::vectorize([](double T, double M, std::string c, Parametres& p) {
          return mat::module_constituant(T, M, constituant(c), p);
        }), py::arg("T_C"), py::arg("M_pct"), py::arg("constituant"), py::arg("p"));
  m.def("halpin_tsai", py::vectorize(&mat::halpin_tsai), py::arg("E_f"), py::arg("E_m"), py::arg("phi"),
        py::arg("xi"));
  m.def("module_paroi_en_place", py::vectorize([](double T, double M, Parametres& p) { return mat::module_paroi_en_place(T, M, p); }), py::arg("T_C"), py::arg("M_pct"),
        py::arg("p"));
  m.def("module_paroi", py::vectorize([](double T, double M, Parametres& p) { return mat::module_paroi(T, M, p); }), py::arg("T_C"), py::arg("M_pct"), py::arg("p"),
        "Es transverse (MPa) selon la loi choisie (modele.json → paroi.loi).");
  m.def("module_paroi_constituants", [](double T, double M, const Parametres& p) {
          const auto d = mat::module_paroi_constituants(T, M, p);
          py::dict r;
          r["Es_MPa"] = d.Es_MPa;
          r["E_matrice_MPa"] = d.E_matrice_MPa;
          r["E_hemicelluloses_MPa"] = d.E_hemicelluloses_MPa;
          r["E_lignine_MPa"] = d.E_lignine_MPa;
          return r;
        }, py::arg("T_C"), py::arg("M_pct"), py::arg("p"));

  m.def("conductivite", py::vectorize([](double r, double M, Parametres& p) { return mat::conductivite(r, M, p); }), py::arg("rho0"), py::arg("M_pct"), py::arg("p"));
  m.def("chaleur_massique", py::vectorize([](double T, double M, Parametres& p) { return mat::chaleur_massique(T, M, p); }), py::arg("T_C"), py::arg("M_pct"), py::arg("p"));
  m.def("diffusivite", py::vectorize([](double r, double M, double T, Parametres& p) { return mat::diffusivite(r, M, T, p); }), py::arg("rho0"), py::arg("M_pct"), py::arg("T_C"),
        py::arg("p"));

  m.def("module_elastique", py::vectorize([](double Es, double rr, Parametres& p) { return mat::module_elastique(Es, rr, p); }), py::arg("Es_MPa"), py::arg("rho_rel"),
        py::arg("p"));
  m.def("contrainte_effondrement",
        py::vectorize([](double Es, double rr, Parametres& p, std::string mec) {
          return mat::contrainte_effondrement(Es, rr, p, mec.empty() ? p.effondrement : mecanisme(mec));
        }), py::arg("Es_MPa"), py::arg("rho_rel"), py::arg("p"), py::arg("mecanisme") = std::string(),
        "σ_c (MPa) ; mécanisme : celui de modele.json si vide.");
}

void lier_thermique(py::module_& m) {
  py::class_<th::ConditionLimite>(m, "ConditionLimite", "Condition aux limites thermique d'une face.")
      .def_static("contact", &th::ConditionLimite::contact, py::arg("T_ext_C"), py::arg("resistance_m2K_W") = 0.0)
      .def_static("convection", &th::ConditionLimite::convection, py::arg("T_ext_C"), py::arg("h_W_m2K"))
      .def_static("adiabatique", &th::ConditionLimite::adiabatique, py::arg("T_ext_C") = 0.0)
      .def_readonly("T_ext_C", &th::ConditionLimite::T_ext_C)
      .def_property_readonly("U_W_m2K", &th::ConditionLimite::U_W_m2K);

  py::class_<th::ProprietesConstantes>(m, "ProprietesConstantes")
      .def(py::init([](double k, double rc) { return th::ProprietesConstantes{k, rc}; }), py::arg("k_W_mK"),
           py::arg("rho_c_J_m3K"));

  auto prop = [](std::vector<double> th::Plaque::*champ) {
    return std::make_pair([champ](const th::Plaque& p) { return vers_tableau(p.*champ); },
                          [champ](th::Plaque& p, Tab v) {
                            if (static_cast<std::size_t>(v.size()) != p.T_C.size() && !p.T_C.empty())
                              throw std::invalid_argument("Plaque : une valeur par couche");
                            p.*champ = vers_vecteur(v);
                          });
  };
  py::class_<th::Plaque> pl(m, "Plaque", "État thermique de la pièce (colonne 1D de couches matérielles).");
  pl.def_static("uniforme", &th::Plaque::uniforme, py::arg("e0_mm"), py::arg("rho0"), py::arg("M_pct"),
                py::arg("T0_C"), py::arg("n"))
      .def_readwrite("rho0", &th::Plaque::rho0)
      .def_property_readonly("epaisseur_mm", &th::Plaque::epaisseur_mm)
      .def_property_readonly("z_mm", [](const th::Plaque& p) { return vers_tableau(p.z_mm()); })
      .def_property_readonly("m0_kg_m2", [](const th::Plaque& p) { return vers_tableau(p.m0_kg_m2()); });
  for (auto [nom, champ] : {std::make_pair("h0_mm", &th::Plaque::h0_mm), std::make_pair("h_mm", &th::Plaque::h_mm),
                            std::make_pair("M", &th::Plaque::M), std::make_pair("T_C", &th::Plaque::T_C)}) {
    auto [get, set] = prop(champ);
    pl.def_property(nom, get, set);
  }
  pl.def("capacite_J_m2K", [](const th::Plaque& p, const Parametres* q, const th::ProprietesConstantes* r) {
         return vers_tableau(th::capacite_J_m2K(p, q, r));
       }, py::arg("p") = nullptr, py::arg("props") = nullptr)
      .def("conductivite_W_mK", [](const th::Plaque& p, const Parametres* q, const th::ProprietesConstantes* r) {
         return vers_tableau(th::conductivite_W_mK(p, q, r));
       }, py::arg("p") = nullptr, py::arg("props") = nullptr)
      .def("energie_J_m2", &th::energie_J_m2, py::arg("p") = nullptr, py::arg("props") = nullptr);

  m.def("comprimer_uniforme", &th::comprimer_uniforme, py::arg("plaque"), py::arg("epaisseur_mm"));
  m.def("pas_implicite", [](th::Plaque& pl, const th::ConditionLimite& b, const th::ConditionLimite& h, double dt,
                            const Parametres* p, const th::ProprietesConstantes* props) {
          if (!p && !props) throw std::invalid_argument("pas_implicite : donner p ou props");
          py::gil_scoped_release libre;
          return th::pas_implicite(pl, b, h, dt, p, props);
        }, py::arg("plaque"), py::arg("bas"), py::arg("haut"), py::arg("dt_s"), py::arg("p") = nullptr,
        py::arg("props") = nullptr, "Avance la plaque de dt ; renvoie les flux entrants (bas, haut) en W/m².");

  m.def("theta", py::vectorize(&th::theta), py::arg("xi"), py::arg("Fo"), py::arg("n_termes") = 60);
  m.def("fourier_compression", py::vectorize(&th::fourier_compression), py::arg("t_s"), py::arg("e0_mm"),
        py::arg("v_mm_min"), py::arg("a_m2_s"), py::arg("eps_max"));
}

void lier_hydrique(py::module_& m) {
  m.def("p_sat_kPa", py::vectorize(&hy::p_sat_kPa), py::arg("T_C"));
  m.def("M_isotherme", py::vectorize(&hy::M_isotherme), py::arg("h"), py::arg("T_C"));
  m.def("M_equilibre_vapeur_atm", py::vectorize(&hy::M_equilibre_vapeur_atm), py::arg("T_C"));
  m.def("temps_echappement_s", &hy::temps_echappement_s, py::arg("W_mm"), py::arg("L_mm"), py::arg("D_v_m2_s"));
  m.def("chaleur_latente_J_kg", py::vectorize(&hy::chaleur_latente_J_kg), py::arg("T_C"));
  m.def("facteur_porosite", py::vectorize(&hy::facteur_porosite), py::arg("eps"), py::arg("eps_D"),
        py::arg("exposant") = 2.0);
  m.def("activite_eau", py::vectorize(&hy::activite_eau), py::arg("M_pct"), py::arg("T_C"),
        py::arg("iterations") = 30);
  m.def("rho_vapeur_sat", py::vectorize(&hy::rho_vapeur_sat), py::arg("T_C"));
  m.def("conductivite_vapeur", py::vectorize(&hy::conductivite_vapeur), py::arg("T_C"), py::arg("M_pct"),
        py::arg("ouvert"), py::arg("D_vt_m2_s"));
  m.def("pression_pores_MPa", py::vectorize(&hy::pression_pores_MPa), py::arg("T_C"), py::arg("M_pct"),
        py::arg("eps"), py::arg("eps_D"), py::arg("biot"));
  m.def("secher", [](th::Plaque& pl, const Parametres& p, double dt, const py::object& tau) {
          const auto t = tau_par_couche(tau, pl.T_C.size());
          py::gil_scoped_release libre;
          return hy::secher(pl, p, dt, t);
        }, py::arg("plaque"), py::arg("p"), py::arg("dt_s"), py::arg("tau_s"),
        "Séchage limité par la chaleur ; modifie plaque.M et plaque.T_C ; renvoie l'eau évaporée (kg/m²).");
}

}  // namespace

PYBIND11_MODULE(densif_core, m) {
  m.doc() = "Moteur C++ du modèle de densification du peuplier";
  m.def("version", &densif::version, "Version du moteur C++");
  m.def("version_modele", &densif::version_modele, "Version du modèle physique reproduit");
  m.def("tridiagonal", &tridiagonal, py::arg("a"), py::arg("b"), py::arg("c"), py::arg("d"),
        "Résout un système tridiagonal (Thomas). a : sous-diagonale (a[0] ignoré), b : diagonale, c : "
        "sur-diagonale (c[-1] ignoré), d : second membre.");
  lier_materiau(m);
  lier_thermique(m);
  lier_hydrique(m);
}
