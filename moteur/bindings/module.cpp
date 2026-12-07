// Module Python densif_core : seule porte d'entrée de l'interface vers le moteur C++.
// L'interface n'effectue aucun calcul physique : elle appelle ces fonctions.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <algorithm>
#include <stdexcept>
#include <string>
#include <thread>

#include "configuration.hpp"
#include "densif/calibration/residus.hpp"
#include "densif/hydrique/sechage.hpp"
#include "densif/materiau/paroi.hpp"
#include "densif/mecanique/couches_serie.hpp"
#include "densif/mecanique/etats_couches.hpp"
#include "densif/mecanique/viscosite.hpp"
#include "densif/materiau/proprietes_thermiques.hpp"
#include "densif/materiau/solide_cellulaire.hpp"
#include "densif/materiau/tg.hpp"
#include "densif/numerique/tridiagonal.hpp"
#include "densif/resolution/cycles.hpp"
#include "densif/resolution/integrateur.hpp"
#include "densif/resolution/protocole.hpp"
#include "densif/thermique/analytique.hpp"
#include "densif/thermique/conduction.hpp"
#include "densif/version.hpp"

namespace py = pybind11;
using Tab = py::array_t<double, py::array::c_style | py::array::forcecast>;
using densif::materiau::Parametres;
namespace mat = densif::materiau;
namespace th = densif::thermique;
namespace hy = densif::hydrique;
namespace me = densif::mecanique;
namespace re = densif::resolution;
namespace bi = densif::bindings;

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

// Transition vitreuse de la paroi (Kwei, loi de la paroi en place ; lignine sinon) : densif5/materiau/paroi.py
double Tg_paroi(double M, const Parametres& p) {
  return p.loi_paroi == densif::materiau::LoiParoi::en_place
             ? mat::kwei(mat::fraction_eau(M), p.en_place.Tg_sec_C, p.Tg_eau_C, p.en_place.k, p.en_place.q)
             : mat::Tg(M, densif::materiau::Constituant::lignine, p);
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
  m.def("Tg_paroi", py::vectorize([](double M, Parametres& p) { return Tg_paroi(M, p); }), py::arg("M_pct"), py::arg("p"),
        "Tg (°C) de la paroi : Kwei de la lignine en place (paroi_en_place) si la loi de paroi est « en_place », "
        "sinon Tg de la lignine (comme Simulation.etat()).");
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

// Nombre ou tableau → vecteur (un nombre donne un vecteur de taille 1, diffusé par le moteur).
std::vector<double> vecteur(const py::object& o) {
  if (o.is_none()) return {};
  Tab t = Tab::ensure(o);
  if (!t) throw std::invalid_argument("nombre ou tableau attendu");
  return vers_vecteur(t);
}
py::object tableau_ou_none(const std::vector<double>& v) {
  return v.empty() ? py::object(py::none()) : py::object(vers_tableau(v));
}
double raideur(const py::object& k) { return k.is_none() ? 0.0 : k.cast<double>(); }

void lier_mecanique(py::module_& m) {
  using me::EtatsCouches;
  py::class_<EtatsCouches> ec(m, "EtatsCouches", "État mécanique de toutes les couches (couches_serie.EtatsCouches).");
  ec.def(py::init<>());
  for (auto [nom, champ] :
       {std::make_pair("E", &EtatsCouches::E), std::make_pair("sc", &EtatsCouches::sc),
        std::make_pair("eD", &EtatsCouches::eD), std::make_pair("b_dens", &EtatsCouches::b_dens),
        std::make_pair("ep_voisin", &EtatsCouches::ep_voisin), std::make_pair("p_pores", &EtatsCouches::p_pores),
        std::make_pair("p_pores_prec", &EtatsCouches::p_pores_prec), std::make_pair("d_ms", &EtatsCouches::d_ms),
        std::make_pair("d_libre", &EtatsCouches::d_libre), std::make_pair("E_r", &EtatsCouches::E_r)}) {
    ec.def_property(
        nom, [champ](const EtatsCouches& e) { return tableau_ou_none(e.*champ); },
        [champ](EtatsCouches& e, const py::object& v) { e.*champ = vecteur(v); });
  }
  ec.def_readwrite("m", &EtatsCouches::m)
      .def_readwrite("D", &EtatsCouches::D)
      .def_readwrite("delta", &EtatsCouches::delta)
      .def_readwrite("rho_rel", &EtatsCouches::rho_rel)
      .def_readwrite("alpha", &EtatsCouches::alpha)
      .def_readwrite("dispersion", &EtatsCouches::dispersion)
      .def_readwrite("beta", &EtatsCouches::beta)
      .def_readwrite("eps_t", &EtatsCouches::eps_t)
      .def_readwrite("pic", &EtatsCouches::pic)
      .def_readwrite("l_bande_mm", &EtatsCouches::l_bande_mm)
      .def_readwrite("fermeture_lumens", &EtatsCouches::fermeture_lumens)
      .def_property(
          "loi",
          [](const EtatsCouches& e) {
            return std::string(e.loi == me::LoiDensification::additive ? "additive" : "gibson_ashby");
          },
          [](EtatsCouches& e, const std::string& v) {
            if (v == "additive") e.loi = me::LoiDensification::additive;
            else if (v == "gibson_ashby") e.loi = me::LoiDensification::gibson_ashby;
            else throw std::invalid_argument("loi de densification inconnue : " + v);
          });

  m.def("etats_couches", [](const py::object& T, const py::object& M, double rho_rel, const Parametres& p,
                            const py::object& h, const py::object& Mg) {
          return me::etats_couches(vecteur(T), vecteur(M), rho_rel, p, vecteur(h), vecteur(Mg));
        }, py::arg("T_C"), py::arg("M_pct"), py::arg("rho_rel"), py::arg("p"), py::arg("h_mm") = py::none(),
        py::arg("M_gonflement") = py::none(), "État mécanique des couches (loi_couche.etats_couches).");
  m.def("moyenne_non_locale", [](const py::object& x, const py::object& h, double l) {
          return vers_tableau(me::moyenne_non_locale(vecteur(x), vecteur(h), l));
        }, py::arg("x"), py::arg("h_mm"), py::arg("l_mm"));
  m.def("eps_D", py::vectorize([](double r, Parametres& p) { return me::eps_D(r, p); }), py::arg("rho_rel"), py::arg("p"));
  m.def("eps_1", py::vectorize([](double r, Parametres& p) { return me::eps_1(r, p); }), py::arg("rho_rel"), py::arg("p"));
  m.def("facteur_densification",
        py::vectorize([](double e, double r, Parametres& p) { return me::facteur_densification(e, r, p); }),
        py::arg("eps"), py::arg("rho_rel"), py::arg("p"));
  m.def("deformations", [](double s, const EtatsCouches& et) { return vers_tableau(me::deformations(s, et)); },
        py::arg("sigma"), py::arg("et"));
  m.def("contrainte_pour_course", [](double u, const py::object& h0, const EtatsCouches& et, double A,
                                     const py::object& k, double s_max) {
          auto r = me::contrainte_pour_course(u, vecteur(h0), et, A, raideur(k), s_max);
          return py::make_tuple(r.first, vers_tableau(r.second));
        }, py::arg("u_mm"), py::arg("h0_mm"), py::arg("et"), py::arg("aire_mm2"), py::arg("k_N_mm") = py::none(),
        py::arg("s_max") = 1e3);

  auto paire = [](const me::ValeurPente& v) { return py::make_tuple(vers_tableau(v.v), vers_tableau(v.dv)); };
  m.def("squelette", [paire](const py::object& p, const EtatsCouches& et) { return paire(me::squelette(vecteur(p), et)); },
        py::arg("p"), py::arg("et"));
  m.def("reperes_squelette", [](const EtatsCouches& et) {
          const auto r = me::reperes_squelette(et);
          py::dict d;
          d["ey"] = vers_tableau(r.ey);
          d["e1"] = vers_tableau(r.e1);
          d["eD"] = vers_tableau(r.eD);
          return d;
        }, py::arg("et"), "Repères du squelette par couche : ey (fin élastique), e1 (début de densification), eD.");
  m.def("limite", [paire](const py::object& p, const EtatsCouches& et) { return paire(me::limite(vecteur(p), et)); },
        py::arg("ep"), py::arg("et"));
  m.def("seuil_parois", [paire](const py::object& p, const EtatsCouches& et) {
          return paire(me::seuil_parois(vecteur(p), et));
        }, py::arg("ep"), py::arg("et"));
  m.def("module_decharge", [](const py::object& p, const EtatsCouches& et) {
          return vers_tableau(me::module_decharge(vecteur(p), et));
        }, py::arg("p"), py::arg("et"));
  m.def("contact", [paire](const py::object& e, const EtatsCouches& et, const py::object& s_fix) {
          return paire(me::contact(vecteur(e), et, vecteur(s_fix)));
        }, py::arg("eps"), py::arg("et"), py::arg("s_fix") = 0.0);
  m.def("fixation", [](const py::object& e, const py::object& s_fix, const EtatsCouches& et, double dt, double tau) {
          return vers_tableau(me::fixation(vecteur(e), vecteur(s_fix), et, dt, tau));
        }, py::arg("eps"), py::arg("s_fix"), py::arg("et"), py::arg("dt_s"), py::arg("tau_s"));
  m.def("pas_viscosite", [](double u, const py::object& h0, const py::object& eps_prec, const py::object& ep_prec,
                            double s_prec, EtatsCouches& et, double A, const py::object& k, double dt, double C,
                            const py::object& q0, double eps_ref, int it_max, double tol) {
          auto r = me::pas(u, vecteur(h0), vecteur(eps_prec), vecteur(ep_prec), s_prec, et, A, raideur(k), dt, C,
                           vecteur(q0), eps_ref, it_max, tol);
          return py::make_tuple(r.sigma, vers_tableau(r.ep), vers_tableau(r.eps), vers_tableau(r.q));
        }, py::arg("u_mm"), py::arg("h0_mm"), py::arg("eps_prec"), py::arg("ep_prec"), py::arg("s_prec"), py::arg("et"),
        py::arg("aire_mm2"), py::arg("k_N_mm"), py::arg("dt_s"), py::arg("C"), py::arg("q0") = py::none(),
        py::arg("eps_ref") = me::EPS_REF_PAR_S, py::arg("it_max") = 60, py::arg("tol") = 1e-10,
        "Un pas implicite, une branche (viscosite.pas) : (σ, ε_p, ε, q).");
  m.def("pas_deux_branches", [](double u, const py::object& h0, const py::object& eps_prec, const py::object& ep_prec,
                                const py::object& sw_prec, const EtatsCouches& et, double A, const py::object& k,
                                double dt, double C, const py::object& q0, double eps_ref, int it_max, double tol,
                                const py::object& s_fix) {
          auto r = me::pas_deux_branches(u, vecteur(h0), vecteur(eps_prec), vecteur(ep_prec), vecteur(sw_prec), et, A,
                                         raideur(k), dt, C, vecteur(q0), eps_ref, it_max, tol, vecteur(s_fix));
          return py::make_tuple(r.sigma, vers_tableau(r.ep), vers_tableau(r.eps), vers_tableau(r.q),
                                vers_tableau(r.sw));
        }, py::arg("u_mm"), py::arg("h0_mm"), py::arg("eps_prec"), py::arg("ep_prec"), py::arg("sw_prec"),
        py::arg("et"), py::arg("aire_mm2"), py::arg("k_N_mm"), py::arg("dt_s"), py::arg("C"),
        py::arg("q0") = py::none(), py::arg("eps_ref") = me::EPS_REF_PAR_S, py::arg("it_max") = 60,
        py::arg("tol") = 1e-10, py::arg("s_fix") = 0.0, "Un pas implicite, deux branches : (σ, ε_p, ε, q, σ_w).");
  m.def("pas_force_deux", [](double sig, const py::object& eps_prec, const py::object& ep_prec,
                             const py::object& sw_prec, const py::object& s_fix, const EtatsCouches& et, double dt,
                             double C, double eps_ref, int it) {
          auto r = me::pas_force_deux(sig, vecteur(eps_prec), vecteur(ep_prec), vecteur(sw_prec), vecteur(s_fix), et,
                                      dt, C, eps_ref, it);
          return py::make_tuple(vers_tableau(r.ep), vers_tableau(r.eps), vers_tableau(r.sw));
        }, py::arg("sig"), py::arg("eps_prec"), py::arg("ep_prec"), py::arg("sw_prec"), py::arg("s_fix"),
        py::arg("et"), py::arg("dt_s"), py::arg("C"), py::arg("eps_ref") = me::EPS_REF_PAR_S, py::arg("it") = 60,
        "Un pas à contrainte imposée, deux branches : (ε_p, ε, σ_w).");
}

py::array_t<double> matrice(const std::vector<std::vector<double>>& lignes, std::size_t n) {
  py::array_t<double> a({static_cast<py::ssize_t>(lignes.size()), static_cast<py::ssize_t>(n)});
  auto r = a.mutable_unchecked<2>();
  for (std::size_t i = 0; i < lignes.size(); ++i)
    for (std::size_t j = 0; j < n; ++j) r(i, j) = lignes[i][j];
  return a;
}

py::dict chronos_dict(const re::Chronos& c) {
  py::dict d;
  d["modules_s"] = c.secondes[re::Chronos::modules];
  d["mecanique_s"] = c.secondes[re::Chronos::mecanique];
  d["thermique_s"] = c.secondes[re::Chronos::thermique];
  d["sechage_s"] = c.secondes[re::Chronos::sechage];
  d["pas"] = c.pas;
  d["iterations_newton"] = c.iterations_newton;
  return d;
}

py::dict resultat_dict(const re::Simulation& s, double e0_mm) {
  const re::Resultat& r = s.resultat();
  const std::size_t n = s.plaque().T_C.size();
  py::dict d;
  d["t_s"] = vers_tableau(r.t_s);
  d["course_mm"] = vers_tableau(r.course_mm);
  d["course_bois_mm"] = vers_tableau(r.course_bois_mm);
  d["sigma_MPa"] = vers_tableau(r.sigma_MPa);
  d["eps_couches"] = matrice(r.eps_couches, n);
  d["T_couches"] = matrice(r.T_couches, n);
  d["M_couches"] = matrice(r.M_couches, n);
  d["z0_mm"] = vers_tableau(s.z0_mm());
  d["e0_mm"] = e0_mm;
  d["t_maintien_s"] = r.t_maintien_s.empty() ? py::object(py::none()) : py::object(vers_tableau(r.t_maintien_s));
  d["sigma_maintien_MPa"] =
      r.sigma_maintien_MPa.empty() ? py::object(py::none()) : py::object(vers_tableau(r.sigma_maintien_MPa));
  py::dict fin;
  fin["T_C"] = vers_tableau(s.plaque().T_C);
  fin["M"] = vers_tableau(s.plaque().M);
  fin["eps"] = vers_tableau(s.eps());
  fin["eps_p"] = vers_tableau(s.eps_p());
  fin["sigma_MPa"] = s.sigma();
  fin["h0_mm"] = vers_tableau(s.plaque().h0_mm);
  d["etat_fin"] = fin;
  d["chronos"] = chronos_dict(s.chronos());
  if (s.a_ouverture_couches()) {
    const re::OuvertureCouches& o = s.ouverture_couches();
    py::dict ov;
    ov["recouvrance_couches_mm"] = vers_tableau(o.recouvrance_couches_mm);
    ov["recouvrance_instantanee_couches_mm"] = vers_tableau(o.recouvrance_instantanee_couches_mm);
    ov["eps_couches_apres"] = vers_tableau(o.eps_couches_apres);
    ov["h_couches_apres_mm"] = vers_tableau(o.h_couches_apres_mm);
    ov["rho_couches_apres_kg_m3"] = vers_tableau(o.rho_couches_apres_kg_m3);
    ov["epaisseur_apres_mm"] = o.epaisseur_apres_mm;
    ov["M_couches_ouverture"] = vers_tableau(o.M_couches_ouverture);
    ov["eps_couches_ouverture"] = vers_tableau(o.eps_couches_ouverture);
    d["ouverture"] = ov;
  } else if (s.a_ouverture_deux()) {
    const re::OuvertureDeux& o = s.ouverture_deux();
    py::dict ov;
    ov["course_bois_mm"] = vers_tableau(o.course_bois_mm);
    ov["force_N"] = vers_tableau(o.force_N);
    ov["t_suivi_s"] = vers_tableau(o.t_suivi_s);
    ov["epaisseur_suivi_mm"] = vers_tableau(o.epaisseur_suivi_mm);
    ov["epaisseur_finale_mm"] = o.epaisseur_finale_mm;
    ov["eps_p_final"] = vers_tableau(o.eps_p_final);
    d["ouverture"] = ov;
  } else {
    d["ouverture"] = py::none();
  }
  return d;
}

re::EtatOuverture etat_depuis_dict(const py::dict& d) {
  re::EtatOuverture e;
  e.u_bois_mm = d["u_bois_mm"].cast<double>();
  e.r_ouv = d["r_ouv"].cast<double>();
  e.sigma_ouv_MPa = d["sigma_ouv_MPa"].cast<double>();
  e.sigma_max_MPa = d["sigma_max_MPa"].cast<double>();
  if (d.contains("h0_mm") && !d["h0_mm"].is_none()) {
    e.h0_mm = vecteur(d["h0_mm"]);
    e.eps_couches = vecteur(d["eps_couches"]);
    e.M_couches = vecteur(d["M_couches"]);
    if (d.contains("T_couches") && !d["T_couches"].is_none()) e.T_couches = vecteur(d["T_couches"]);
  }
  return e;
}

struct SimulationPy {
  re::Simulation sim;
  double e0_mm;
};

SimulationPy construire(const py::object& essai, const py::dict& config, const py::object& params,
                        const std::string& mode, const py::object& n, const py::object& dt, bool avec_maintien,
                        double t_maintien_min = -1.0) {
  const py::dict mat = config["materiau"].cast<py::dict>(), mod = config["modele"].cast<py::dict>(),
                 projet = config["projet"].cast<py::dict>();
  const Parametres p = bi::parametres_depuis_config(mat, mod, params);
  const auto o = bi::options_integrateur(config, params, mode, n, dt, essai);
  re::ConditionsEssai ce = bi::conditions_essai(essai);
  if (t_maintien_min >= 0) ce.t_maintien_min = t_maintien_min;
  auto ph = re::phases(ce, bi::reglages_protocole(projet, mat), avec_maintien);
  const re::Piece pc = bi::piece(essai);
  return SimulationPy{re::Simulation(pc, std::move(ph), p, o), pc.e0_mm};
}

// lire_segments (cycles.py) : liste de dictionnaires → segments typés, mêmes messages d'erreur.
std::vector<re::Segment> lire_segments(const py::list& segments) {
  std::vector<re::Segment> out;
  int i = 0;
  for (const auto& h : segments) {
    ++i;
    const py::dict s = py::reinterpret_borrow<py::dict>(h);
    const std::string t = s.contains("type") ? py::str(s["type"]).cast<std::string>() : std::string("None");
    const std::string seg = "segment " + std::to_string(i);
    auto nombre = [&](const char* cle) { return py::float_(s[cle]).cast<double>(); };
    re::Segment g;
    if (t == "charge") {
      if (!s.contains("taux")) throw std::invalid_argument(seg + " (charge) : donner « taux » (course visée / e0)");
      g.type = re::Segment::Type::charge;
      g.taux = nombre("taux");
      if (s.contains("vitesse_mm_min")) g.vitesse_mm_min = nombre("vitesse_mm_min");
    } else if (t == "maintien" || t == "maintien_force") {
      if (!s.contains("duree_s")) throw std::invalid_argument(seg + " (" + t + ") : donner « duree_s »");
      g.type = t == "maintien" ? re::Segment::Type::maintien : re::Segment::Type::maintien_force;
      g.duree_s = nombre("duree_s");
    } else if (t == "decharge") {
      if (!s.contains("force_N")) throw std::invalid_argument(seg + " (decharge) : donner « force_N »");
      g.type = re::Segment::Type::decharge;
      g.force_N = nombre("force_N");
    } else if (t == "sortie") {
      g.type = re::Segment::Type::sortie;
      if (s.contains("delai_s")) g.delai_s = nombre("delai_s");
    } else {
      throw std::invalid_argument(seg + " : type « " + t +
                                  " » inconnu (charge, maintien, decharge, maintien_force, sortie)");
    }
    out.push_back(g);
  }
  re::verifier_segments(out);
  return out;
}

py::dict cycles_dict(const re::ResultatCycles& r) {
  py::dict d;
  d["t_s"] = vers_tableau(r.t_s);
  d["course_mm"] = vers_tableau(r.course_mm);
  d["ecrasement_mm"] = vers_tableau(r.ecrasement_mm);
  d["sigma_MPa"] = vers_tableau(r.sigma_MPa);
  d["segment"] = py::array_t<int>(static_cast<py::ssize_t>(r.segment.size()), r.segment.data());
  py::list fins;
  for (const auto& f : r.fin_segments) {
    py::dict x;
    x["segment"] = f.segment;
    x["t_s"] = f.t_s;
    x["T_C"] = vers_tableau(f.T_C);
    x["M"] = vers_tableau(f.M);
    x["eps"] = vers_tableau(f.eps);
    x["h_mm"] = vers_tableau(f.h_mm);
    x["rho_kg_m3"] = vers_tableau(f.rho_kg_m3);
    fins.append(x);
  }
  d["fin_segments"] = fins;
  d["epaisseur_finale_mm"] = r.a_epaisseur_finale ? py::object(py::float_(r.epaisseur_finale_mm)) : py::object(py::none());
  d["e0_mm"] = r.e0_mm;
  d["z0_mm"] = vers_tableau(r.z0_mm);
  return d;
}

void lier_resolution(py::module_& m) {
  m.def("simuler_cycles", [](const py::object& essai, const py::dict& config, const py::list& segments,
                             const py::object& dt, const py::object& n) {
          const py::dict mat = config["materiau"].cast<py::dict>(), mod = config["modele"].cast<py::dict>(),
                         projet = config["projet"].cast<py::dict>();
          const Parametres p = bi::parametres_depuis_config(mat, mod, py::none());
          const auto o = bi::options_integrateur(config, py::none(), "couches", n, dt, essai);
          if (!o.visqueux || o.deux_branches)
            throw std::invalid_argument("protocoles libres : modèle visqueux d'Eyring (défaut) requis");
          if (o.biot > 0 || o.retrait_par_pct > 0)
            throw std::invalid_argument(
                "protocoles libres : options surpression de vapeur / retrait hydrique non prises en charge");
          const auto seg = lire_segments(segments);
          const auto ph = re::phases(bi::conditions_essai(essai), bi::reglages_protocole(projet, mat), false);
          re::Phase mp;
          if (ph.front().nom == "mise_en_place") mp = ph.front();
          const auto contact = std::find_if(ph.begin(), ph.end(), [](const re::Phase& f) { return f.nom == "charge"; })->bas;
          const auto k = bi::constantes_ouverture(config);
          const re::Piece pc = bi::piece(essai);
          re::ResultatCycles r;
          {
            py::gil_scoped_release libre;
            r = re::simuler_cycles(pc, mp, contact, seg, p, o, k);
          }
          return cycles_dict(r);
        }, py::arg("essai"), py::arg("config"), py::arg("segments"), py::arg("dt") = py::none(),
        py::arg("n") = py::none(),
        "Protocole libre (cycles.simuler) : segments charge, maintien, decharge, maintien_force, sortie.");
  m.def("protocole_standard", [](const py::object& essai, double maintien_minimal_s) {
          const auto c = bi::conditions_essai(essai);
          py::list l;
          l.append(py::dict(py::arg("type") = "charge", py::arg("taux") = c.taux_compression,
                            py::arg("vitesse_mm_min") = c.v_mm_min));
          const double duree = std::max(60.0 * c.t_maintien_min, maintien_minimal_s);
          if (duree > 0) l.append(py::dict(py::arg("type") = "maintien", py::arg("duree_s") = duree));
          l.append(py::dict(py::arg("type") = "decharge", py::arg("force_N") = 200.0));
          l.append(py::dict(py::arg("type") = "maintien_force", py::arg("duree_s") = 60.0));
          l.append(py::dict(py::arg("type") = "sortie", py::arg("delai_s") = 10.0));
          return l;
        }, py::arg("essai"), py::arg("maintien_minimal_s") = 1.0,
        "Le protocole des essais (cycles.protocole_standard).");

  m.def("phases", [](const py::object& essai, const py::dict& projet, const py::dict& mat, bool avec_maintien) {
          py::list l;
          for (const auto& f : re::phases(bi::conditions_essai(essai), bi::reglages_protocole(projet, mat), avec_maintien)) {
            py::dict d;
            d["nom"] = f.nom;
            d["t_debut_s"] = f.t_debut_s;
            d["duree_s"] = f.duree_s;
            d["bas"] = f.bas;
            d["haut"] = f.haut;
            d["course_debut_mm"] = f.course_debut_mm;
            d["course_fin_mm"] = f.course_fin_mm;
            l.append(d);
          }
          return l;
        }, py::arg("essai"), py::arg("projet"), py::arg("mat"), py::arg("avec_maintien") = true,
        "Phases d'un essai (protocole.phases) : liste de dictionnaires.");

  py::class_<SimulationPy>(m, "Simulation",
                           "Simulation reprenable d'une pièce (integrateur.simuler_charge) : pas(), simuler(), etat(), "
                           "chronos(), resultat().")
      .def(py::init([](const py::object& e, const py::dict& c, const py::object& p, const std::string& mode,
                       const py::object& n, const py::object& dt, bool am) {
             return construire(e, c, p, mode, n, dt, am);
           }), py::arg("essai"), py::arg("config"), py::arg("params") = py::none(),
           py::arg("mode") = "couches", py::arg("n") = py::none(), py::arg("dt") = py::none(),
           py::arg("avec_maintien") = false)
      .def("pas", [](SimulationPy& s) { py::gil_scoped_release libre; s.sim.pas(); },
           "Avance d'un pas de temps (termine le pas commencé par sous_calcul).")
      .def("sous_calcul", [](SimulationPy& s) { py::gil_scoped_release libre; return s.sim.sous_calcul(); },
           "Calcule un seul bloc du pas en cours (modules, mecanique, thermique, sechage) et renvoie son nom "
           "(\"\" si terminé). Une suite de sous_calcul() donne exactement le même résultat que pas().")
      .def_property_readonly("prochain_bloc", [](const SimulationPy& s) { return s.sim.prochain_bloc(); })
      .def_property_readonly("pas_en_cours", [](const SimulationPy& s) { return s.sim.pas_en_cours(); })
      .def("simuler", [](SimulationPy& s) { py::gil_scoped_release libre; s.sim.simuler(); }, "Va jusqu'à la fin.")
      .def_property_readonly("termine", [](const SimulationPy& s) { return s.sim.termine(); })
      .def_property_readonly("t_s", [](const SimulationPy& s) { return s.sim.t(); })
      .def_property_readonly("phase", [](const SimulationPy& s) { return s.sim.phase(); })
      .def("chronos", [](const SimulationPy& s) { return chronos_dict(s.sim.chronos()); })
      .def("etat", [](const SimulationPy& s) {
        py::dict d;
        d["t_s"] = s.sim.t();
        d["phase"] = s.sim.phase();
        d["T_C"] = vers_tableau(s.sim.plaque().T_C);
        d["M"] = vers_tableau(s.sim.plaque().M);
        d["h_mm"] = vers_tableau(s.sim.plaque().h_mm);
        d["eps"] = vers_tableau(s.sim.eps());
        d["eps_p"] = vers_tableau(s.sim.eps_p());
        d["sigma_MPa"] = s.sim.sigma();
        d["dt_s"] = s.sim.dt_pas();
        d["pas_en_cours"] = s.sim.pas_en_cours();
        d["prochain_bloc"] = s.sim.prochain_bloc();
        // Transition vitreuse de la paroi (Kwei, loi de la paroi en place ; lignine sinon) : T − Tg par couche
        const Parametres& p = s.sim.parametres();
        const auto& M = s.sim.plaque().M;
        std::vector<double> tg(M.size());
        for (std::size_t i = 0; i < M.size(); ++i) tg[i] = Tg_paroi(M[i], p);
        d["Tg_C"] = vers_tableau(tg);
        const auto& et = s.sim.etats();  // dernier bloc « modules » (None avant le premier)
        d["E_MPa"] = tableau_ou_none(et.E);
        d["E_r_MPa"] = tableau_ou_none(et.E_r);
        d["sc_MPa"] = tableau_ou_none(et.sc);
        d["pores_ouverts"] = vers_tableau(s.sim.pores_ouverts());
        d["eD"] = tableau_ou_none(et.eD);
        return d;
      }, "Copie de l'état de toutes les couches : T, M, Tg, épaisseurs, déformations totale et visqueuse, "
         "modules (E, E_r), contraintes d'effondrement sc et déformations de densification eD du dernier bloc modules, "
         "fraction de porosité ouverte par couche (pores_ouverts, comme le bloc séchage).")
      .def("resultat", [](const SimulationPy& s) { return resultat_dict(s.sim, s.e0_mm); })
      .def("ouvrir", [](SimulationPy& s, const py::dict& config) {
        const auto k = bi::constantes_ouverture(config);
        py::gil_scoped_release libre;
        s.sim.ouvrir(k);
      }, py::arg("config"), "Ouverture après la charge et le maintien (voir simuler_charge, avec_ouverture).");

  m.def("etat_ouverture", [](const py::object& essai, const py::dict& config, const py::object& params) {
          const auto k = bi::constantes_ouverture(config);
          const double t_m = std::max(py::float_(essai.attr("t_maintien_min")).cast<double>(), k.maintien_minimal_s / 60.0);
          SimulationPy s = construire(essai, config, params, "couches", py::none(), py::none(), true, t_m);
          {
            py::gil_scoped_release libre;
            s.sim.simuler();
          }
          const re::Resultat& r = s.sim.resultat();
          const double s_max = r.sigma_MPa.back();
          const double s_ouv = r.sigma_maintien_MPa.empty() ? s_max : r.sigma_maintien_MPa.back();
          const auto& h0 = s.sim.plaque().h0_mm;
          const auto& eps = s.sim.eps();
          std::vector<double> he(h0.size());
          double u = 0.0;
          for (std::size_t i = 0; i < h0.size(); ++i) {
            he[i] = h0[i] * eps[i];
            u += h0[i] * eps[i];
          }
          py::dict d;
          d["u_bois_mm"] = u;
          d["r_ouv"] = s_ouv / std::max(s_max, 1e-9);
          d["sigma_ouv_MPa"] = s_ouv;
          d["sigma_max_MPa"] = s_max;
          d["h0_eps_mm"] = vers_tableau(he);
          d["M_couches"] = vers_tableau(s.sim.plaque().M);
          d["T_couches"] = vers_tableau(s.sim.plaque().T_C);
          d["h0_mm"] = vers_tableau(h0);
          d["eps_couches"] = vers_tableau(eps);
          return d;
        }, py::arg("essai"), py::arg("config"), py::arg("params") = py::none(),
        "État à l'ouverture (calibration/ouverture.etat_ouverture_complet) : maintien d'au moins maintien_minimal_s.");
  m.def("ouverture_complete", [](const py::object& essai, const py::dict& etat, const py::dict& config,
                                 const py::object& lam) {
          const auto k = bi::constantes_ouverture(config);
          const re::Piece pc = bi::piece(essai);
          const auto c = re::ouverture_complete(pc.e0_mm, pc.aire0_mm2(), etat_depuis_dict(etat), k,
                                                lam.is_none() ? k.lambda : lam.cast<double>());
          py::dict d;
          d["remontee_delta_mm"] = vers_tableau(c.remontee_delta_mm);
          d["remontee_F_N"] = vers_tableau(c.remontee_F_N);
          d["suivi_t_s"] = vers_tableau(c.suivi_t_s);
          d["suivi_delta_mm"] = vers_tableau(c.suivi_delta_mm);
          d["R_mm"] = c.R_mm;
          d["instantane_mm"] = c.instantane_mm;
          d["differe_suivi_mm"] = c.differe_suivi_mm;
          d["epaisseur_fin_suivi_mm"] = c.epaisseur_fin_suivi_mm;
          d["epaisseur_apres_mm"] = c.epaisseur_apres_mm;
          return d;
        }, py::arg("essai"), py::arg("etat"), py::arg("config"), py::arg("lam") = py::none(),
        "Courbes d'ouverture prévues (calibration/ouverture.ouverture_complete) ; lam : λ de la configuration si None.");

  m.def("simuler_charge", [](const py::object& essai, const py::dict& config, const py::object& params,
                             const std::string& mode, const py::object& n, const py::object& dt, bool avec_maintien,
                             bool avec_ouverture) {
          SimulationPy s = construire(essai, config, params, mode, n, dt, avec_maintien);
          const auto k = bi::constantes_ouverture(config);
          {
            py::gil_scoped_release libre;
            s.sim.simuler();
            if (avec_ouverture) s.sim.ouvrir(k);
          }
          return resultat_dict(s.sim, s.e0_mm);
        }, py::arg("essai"), py::arg("config"), py::arg("params") = py::none(), py::arg("mode") = "couches",
        py::arg("n") = py::none(), py::arg("dt") = py::none(), py::arg("avec_maintien") = false,
        py::arg("avec_ouverture") = false,
        "Charge, maintien et ouverture d'une pièce, comme integrateur.simuler_charge : dictionnaire.");
}

namespace ca = densif::calibration;

re::ConstantesOuverture constantes_modifiees(const py::dict& config, const py::object& c) {
  re::ConstantesOuverture k = bi::constantes_ouverture(config);
  if (c.is_none()) return k;
  const py::dict d = c.cast<py::dict>();
  auto lire = [&](const char* nom, double& v) { if (d.contains(nom)) v = d[nom].cast<double>(); };
  lire("phi", k.phi); lire("tau", k.tau); lire("beta", k.beta); lire("p", k.p); lire("q", k.q);
  lire("contact_log", k.contact_log); lire("M_c_pct", k.M_c_pct); lire("lambda", k.lambda);
  return k;
}

py::dict etat_vers_dict(const re::EtatOuverture& e) {
  py::dict d;
  d["u_bois_mm"] = e.u_bois_mm;
  d["r_ouv"] = e.r_ouv;
  d["sigma_ouv_MPa"] = e.sigma_ouv_MPa;
  d["sigma_max_MPa"] = e.sigma_max_MPa;
  std::vector<double> he(e.h0_mm.size());
  for (std::size_t i = 0; i < he.size(); ++i) he[i] = e.h0_mm[i] * e.eps_couches[i];
  d["h0_eps_mm"] = vers_tableau(he);
  d["M_couches"] = vers_tableau(e.M_couches);
  d["T_couches"] = vers_tableau(e.T_couches);
  d["h0_mm"] = vers_tableau(e.h0_mm);
  d["eps_couches"] = vers_tableau(e.eps_couches);
  return d;
}

struct CalibrationPy {
  ca::Modele modele;
  std::vector<ca::DonneesPiece> pieces;
  py::dict materiau;
  std::vector<std::string> noms_defaut;
};

int fils(int n) {
  if (n > 0) return n;
  const unsigned h = std::thread::hardware_concurrency();
  return h ? static_cast<int>(h) : 1;
}

void lier_calibration(py::module_& m) {
  py::class_<CalibrationPy>(m, "Calibration",
                            "Résidus de la calibration sur les courbes (courbes.ecarts_piece), pièces en parallèle. "
                            "pieces : liste de dictionnaires {essai, u, eps_mes, sig_mes, maintien, grille_maintien, "
                            "r_mes} préparés en Python (mesures).")
      .def(py::init([](const py::dict& config, const py::list& pieces) {
             CalibrationPy c;
             const py::dict mat = config["materiau"].cast<py::dict>(), mod = config["modele"].cast<py::dict>(),
                            projet = config["projet"].cast<py::dict>();
             if (pieces.empty()) throw std::invalid_argument("Calibration : aucune pièce");
             const py::object e0 = pieces[0].cast<py::dict>()["essai"];
             c.modele.p = bi::parametres_depuis_config(mat, mod, py::none());
             c.modele.o = bi::options_integrateur(config, py::none(), "couches", py::none(), py::none(), e0);
             c.modele.reglages = bi::reglages_protocole(projet, mat);
             const py::dict cc = projet["calibration_courbes"].cast<py::dict>();
             c.modele.poids_maintiens = cc.contains("poids_maintiens") ? cc["poids_maintiens"].cast<double>() : 0.0;
             c.materiau = mat;
             if (cc.contains("parametres"))
               for (const auto& k : cc["parametres"].cast<py::list>()) c.noms_defaut.push_back(k.cast<std::string>());
             bool a_preparer = false;
             for (const auto& h : pieces) {
               const py::dict d = py::reinterpret_borrow<py::dict>(h);
               ca::DonneesPiece p;
               p.piece = bi::piece(d["essai"]);
               p.conditions = bi::conditions_essai(d["essai"]);
               if (d.contains("u") && !d["u"].is_none()) p.u_mm = vecteur(d["u"]);
               else a_preparer = true;
               p.eps_mes = vecteur(d["eps_mes"]);
               p.sig_mes = vecteur(d["sig_mes"]);
               p.maintien = d.contains("maintien") && d["maintien"].cast<bool>();
               if (d.contains("grille_maintien") && !d["grille_maintien"].is_none()) {
                 p.grille_maintien_s = vecteur(d["grille_maintien"]);
                 p.r_mes = vecteur(d["r_mes"]);
               }
               c.pieces.push_back(std::move(p));
             }
             if (a_preparer) {  // courbes.preparer : instants retenus d'après la simulation du modèle de base
               const py::sequence e = cc["eps"].cast<py::sequence>();
               const double lo = py::float_(e[0]).cast<double>(), hi = py::float_(e[1]).cast<double>();
               py::gil_scoped_release libre;
               for (auto& p : c.pieces)
                 if (p.u_mm.empty()) {
                   std::vector<ca::DonneesPiece> une{p};
                   ca::preparer(une, c.modele, lo, hi, 28, 1);
                   p.u_mm = une[0].u_mm;
                 }
             }
             return c;
           }),
           py::arg("config"), py::arg("pieces"))
      .def_property_readonly("n_pieces", [](const CalibrationPy& c) { return c.pieces.size(); })
      .def("residus", [](const CalibrationPy& c, const std::vector<std::string>& noms, const py::object& x, int n) {
             const auto xv = vecteur(x);
             std::vector<double> r;
             {
               py::gil_scoped_release libre;
               r = ca::residus(c.pieces, c.modele, noms, xv, fils(n));
             }
             return vers_tableau(r);
           }, py::arg("noms"), py::arg("x"), py::arg("n_fils") = 0,
           "Résidus de toutes les pièces, x = ln(valeurs) ; n_fils = 0 : tous les cœurs, 1 : en série.")
      .def("ecarts_piece", [](const CalibrationPy& c, std::size_t i, const py::dict& params) {
             if (i >= c.pieces.size()) throw py::index_error("pièce hors liste");
             ca::Modele md = c.modele;
             for (const auto& kv : params) ca::appliquer(md, kv.first.cast<std::string>(), kv.second.cast<double>());
             std::vector<double> r;
             {
               py::gil_scoped_release libre;
               r = ca::ecarts_piece(c.pieces[i], md);
             }
             return vers_tableau(r);
           }, py::arg("i"), py::arg("params"), "Écarts d'une pièce avec des paramètres (valeurs, pas logarithmes).")
      .def("evaluer", [](const CalibrationPy& c, const py::dict& params, const py::object& eps, int n) {
             ca::Modele md = c.modele;
             for (const auto& kv : params) ca::appliquer(md, kv.first.cast<std::string>(), kv.second.cast<double>());
             const py::sequence e = eps.cast<py::sequence>();
             const double lo = py::float_(e[0]).cast<double>(), hi = py::float_(e[1]).cast<double>();
             std::vector<ca::EvaluationPiece> ev;
             {
               py::gil_scoped_release libre;  // plus aucun objet Python après ce point
               ev = ca::evaluer(c.pieces, md, lo, hi, fils(n));
             }
             py::list l;
             for (const auto& x : ev) {
               py::dict d;
               d["rms_log"] = x.rms_log;
               d["biais_log"] = x.biais_log;
               d["grille_eps"] = vers_tableau(x.grille_eps);
               d["ecarts"] = vers_tableau(x.ecarts);
               d["eps_bois"] = vers_tableau(x.eps_bois);
               d["sigma_MPa"] = vers_tableau(x.sigma_MPa);
               l.append(d);
             }
             return l;
           }, py::arg("params"), py::arg("eps"), py::arg("n_fils") = 0,
           "courbes.evaluer : validation (calcul couplé complet) de chaque pièce avec ces paramètres ; eps = "
           "projet.calibration_courbes.eps.")
      .def("relaxations", [](const CalibrationPy& c, const py::dict& params, int n) {
             ca::Modele md = c.modele;
             for (const auto& kv : params) ca::appliquer(md, kv.first.cast<std::string>(), kv.second.cast<double>());
             std::vector<std::vector<double>> r;
             {
               py::gil_scoped_release libre;
               r = ca::relaxations(c.pieces, md, fils(n));
             }
             py::list l;
             for (const auto& v : r) l.append(v.empty() ? py::object(py::none()) : py::object(vers_tableau(v)));
             return l;
           }, py::arg("params"), py::arg("n_fils") = 0,
           "Relaxation prévue σ(t)/σ(fin de charge) sur la grille de maintien de chaque pièce (None sans grille).")
      .def("etats_ouverture", [](const CalibrationPy& c, const py::dict& params, const py::dict& config,
                                 const py::object& constantes, int n) {
             ca::Modele md = c.modele;
             for (const auto& kv : params) ca::appliquer(md, kv.first.cast<std::string>(), kv.second.cast<double>());
             const auto k = constantes_modifiees(config, constantes);
             std::vector<re::EtatOuverture> et;
             {
               py::gil_scoped_release libre;
               et = ca::etats_ouverture(c.pieces, md, k, fils(n));
             }
             py::list l;
             for (const auto& e : et) l.append(etat_vers_dict(e));
             return l;
           }, py::arg("params"), py::arg("config"), py::arg("constantes") = py::none(), py::arg("n_fils") = 0,
           "ouverture.etat_ouverture_complet de chaque pièce (en parallèle).")
      .def("calibrer_ouverture", [](const CalibrationPy& c, const py::dict& params, const py::dict& config,
                                    const py::object& e_apres, const py::object& constantes, int n) {
             ca::Modele md = c.modele;
             for (const auto& kv : params) ca::appliquer(md, kv.first.cast<std::string>(), kv.second.cast<double>());
             const auto k = constantes_modifiees(config, constantes);
             std::vector<double> ea;
             for (const auto& v : e_apres.cast<py::list>()) ea.push_back(v.is_none() ? std::nan("") : v.cast<double>());
             if (ea.size() != c.pieces.size()) throw std::invalid_argument("calibrer_ouverture : une épaisseur par pièce");
             ca::ResultatLambda r;
             {
               py::gil_scoped_release libre;
               const auto et = ca::etats_ouverture(c.pieces, md, k, fils(n));
               r = ca::calibrer_lambda(c.pieces, et, ea, k);
             }
             py::dict d;
             d["lambda"] = r.lambda;
             d["M_c_pct"] = r.M_c_pct;
             d["n_pieces"] = r.n_pieces;
             return d;
           }, py::arg("params"), py::arg("config"), py::arg("e_apres_mm"), py::arg("constantes") = py::none(),
           py::arg("n_fils") = 0,
           "ouverture.calibrer : λ (et M_c si forme M_plus_Mc) ; e_apres_mm : une valeur par pièce (None : sans mesure). "
           "constantes : {phi, tau, beta, p, q, contact_log, M_c_pct} remplaçant celles de la configuration.")
      .def("u", [](const CalibrationPy& c, std::size_t i) { return vers_tableau(c.pieces.at(i).u_mm); }, py::arg("i"),
           "Courses de traverse retenues pour la pièce i (courbes.preparer).")
      .def("calibrer", [](const CalibrationPy& c, const py::object& noms_o, const py::object& journal, int n,
                          const py::object& max_eval, const py::object& x0_o) {
             std::vector<std::string> noms = noms_o.is_none() ? c.noms_defaut : noms_o.cast<std::vector<std::string>>();
             std::vector<std::string> figes, retenus;
             std::vector<double> x0, lo, hi;
             for (const auto& k : noms) {
               const auto inf = bi::info_parametre(c.materiau, k);
               if (!inf.present) throw std::invalid_argument("paramètre absent de materiau_peuplier.json : " + k);
               if (inf.fige) { figes.push_back(k); continue; }
               if (!inf.plage) throw std::invalid_argument("paramètre sans plage_litterature : " + k);
               retenus.push_back(k);
               x0.push_back(std::log(inf.valeur));
               lo.push_back(std::log(inf.bas));
               hi.push_back(std::log(inf.haut));
             }
             if (!x0_o.is_none()) {
               const py::dict d = x0_o.cast<py::dict>();
               for (std::size_t j = 0; j < retenus.size(); ++j)
                 if (d.contains(retenus[j])) x0[j] = std::log(d[retenus[j].c_str()].cast<double>());
             }
             std::function<void(int, double)> av;
             const std::size_t m_res = [&] { std::size_t t = 0; for (const auto& p : c.pieces) t += p.u_mm.size() + (p.maintien ? p.grille_maintien_s.size() : 0); return t; }();
             if (!journal.is_none())
               av = [journal, m_res](int ev, double cout) {
                 py::gil_scoped_acquire gil;
                 journal(ev, std::sqrt(2.0 * cout / static_cast<double>(std::max<std::size_t>(m_res, 1))));
               };
             const int max_ev = max_eval.is_none() ? 0 : max_eval.cast<int>();
             ca::ResultatCalibration r;
             {
               py::gil_scoped_release libre;  // plus aucun objet Python après ce point (sauf av, qui reprend le GIL)
               r = ca::calibrer(c.pieces, c.modele, retenus, x0, lo, hi, fils(n), max_ev, av);
             }
             py::dict params, inc;
             py::list sur_borne;
             for (std::size_t j = 0; j < retenus.size(); ++j) {
               params[retenus[j].c_str()] = std::exp(r.x[j]);
               inc[retenus[j].c_str()] = r.incertitude_rel[j];
               if (std::min(r.x[j] - lo[j], hi[j] - r.x[j]) < 1e-3) sur_borne.append(retenus[j]);
             }
             py::dict d;
             d["params"] = params;
             d["incertitude_rel"] = inc;
             d["correlations"] = r.covariance_ok ? py::object(py::cast(r.correlations)) : py::object(py::none());
             d["rms_log10"] = r.rms_log10;
             d["sur_borne"] = sur_borne;
             d["figes"] = figes;
             d["mode"] = "couches";
             d["n_pieces"] = c.pieces.size();
             d["iterations"] = r.iterations;
             d["evaluations"] = r.evaluations;
             d["arret"] = r.arret;
             d["residus"] = vers_tableau(r.residus);
             return d;
           }, py::arg("noms") = py::none(), py::arg("journal") = py::none(), py::arg("n_fils") = 0,
           py::arg("max_evaluations") = py::none(), py::arg("x0") = py::none(),
           "courbes.calibrer en C++ (Levenberg-Marquardt borné, jacobien parallèle). noms : "
           "projet.calibration_courbes.parametres si None ; journal(evaluations, rms) : avancement.");
  m.def("noms_parametres_calibration", &ca::noms_parametres, "Paramètres de calibration applicables en C++.");
  m.def("grille_calibration", &ca::grille, py::arg("lo"), py::arg("hi"), py::arg("n"), "courbes.grille");
}

}  // namespace

PYBIND11_MODULE(_noyau, m) {
  m.doc() = "Moteur C++ du modèle de densification du peuplier";
  m.def("version", &densif::version, "Version du moteur C++");
  m.def("version_modele", &densif::version_modele, "Version du modèle physique reproduit");
  m.def("tridiagonal", &tridiagonal, py::arg("a"), py::arg("b"), py::arg("c"), py::arg("d"),
        "Résout un système tridiagonal (Thomas). a : sous-diagonale (a[0] ignoré), b : diagonale, c : "
        "sur-diagonale (c[-1] ignoré), d : second membre.");
  lier_materiau(m);
  lier_thermique(m);
  lier_hydrique(m);
  lier_mecanique(m);
  lier_resolution(m);
  lier_calibration(m);
}
