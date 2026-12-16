// Module Python densif6_core : sert UNIQUEMENT aux tests de croisement avec reference_python_v6 (l'application
// appelle la bibliothèque C++ directement). Les configurations passent en texte JSON.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <stdexcept>

#include "densif6/config.hpp"
#include "densif6/simulation.hpp"

namespace py = pybind11;
using namespace densif6;

namespace {
py::array_t<double> tableau(const std::vector<double>& v) {
  py::array_t<double> a(static_cast<py::ssize_t>(v.size()));
  std::copy(v.begin(), v.end(), a.mutable_data());
  return a;
}
py::array_t<double> tableau2(const std::vector<double>& v, size_t lignes, size_t colonnes) {
  py::array_t<double> a({static_cast<py::ssize_t>(lignes), static_cast<py::ssize_t>(colonnes)});
  if (lignes * colonnes != v.size()) throw std::runtime_error("dimensions incohérentes");
  std::copy(v.begin(), v.end(), a.mutable_data());
  return a;
}
Modele modele(const std::string& projet, const std::string& materiau, const std::string& mod) {
  return modele_depuis(Json::lire(projet), Json::lire(materiau), Json::lire(mod));
}
std::vector<double> vec(py::array_t<double, py::array::c_style | py::array::forcecast> a) {
  return std::vector<double>(a.data(), a.data() + a.size());
}

py::dict resultat_dict(const Resultat& r) {
  py::dict d;
  const size_t n = r.t.size(), N = static_cast<size_t>(r.N), ns = r.segments.size();
  d["t"] = tableau(r.t);
  d["u"] = tableau(r.course_mm);
  d["ub"] = tableau(r.course_bois_mm);
  d["s"] = tableau(r.sigma_MPa);
  std::vector<double> is(r.iseg.begin(), r.iseg.end());
  d["iseg"] = tableau(is);
  d["T"] = tableau2(r.T, n, N);
  d["M"] = tableau2(r.M, n, N);
  if (!r.eps.empty()) {
    d["eps"] = tableau2(r.eps, n, N);
    d["memoire"] = tableau2(r.memoire, n, N);
    d["ecrasement"] = tableau2(r.ecrasement, n, N);
  }
  d["fin_T"] = tableau2(r.fin_T, ns, N);
  d["fin_M"] = tableau2(r.fin_M, ns, N);
  d["fin_eps"] = tableau2(r.fin_eps, ns, N);
  d["fin_memoire"] = tableau2(r.fin_memoire, ns, N);
  d["fin_ecrasement"] = tableau2(r.fin_ecrasement, ns, N);
  d["fin_mecanosorption"] = tableau2(r.fin_mecanosorption, ns, N);
  std::vector<double> sc;
  for (const auto& q : r.fin_scal) sc.insert(sc.end(), q.begin(), q.end());
  d["fin_scal"] = tableau2(sc, ns, 4);
  d["z0_mm"] = tableau(r.z0_mm);
  d["e0_mm"] = r.e0_mm;
  return d;
}

std::vector<double> fonction(const std::string& nom, const std::vector<double>& p, const std::vector<double>& a) {
  const double* q = p.data();
  auto A = [&](size_t i) {
    if (i >= a.size()) throw std::invalid_argument(nom + " : argument manquant");
    return a[i];
  };
  if (nom == "tg_lignine_C") return {tg_lignine_C(A(0), q)};
  if (nom == "tg_hemicelluloses_C") return {tg_hemicelluloses_C(A(0), q)};
  if (nom == "tau_mobilite_s") return {tau_mobilite_s(A(0), A(1), q)};
  if (nom == "tau_fixation_s") return {tau_fixation_s(A(0), A(1), q)};
  if (nom == "module_paroi") return {module_paroi(A(0), A(1), A(2), A(3), q)};
  if (nom == "module_paroi_caoutchouc") return {module_paroi_caoutchouc(q)};
  if (nom == "module_paroi_vitreux_ref") return {module_paroi_vitreux_ref(q)};
  if (nom == "seuil_paroi") return {seuil_paroi(A(0), A(1), q)};
  if (nom == "proprietes") {
    const auto c = proprietes(A(0), A(1), A(2), A(3), A(4), A(5), A(6), A(7), q);
    return {c.s_c, c.psi_c, c.eD, c.E0, c.sv};
  }
  if (nom == "contact") {
    const auto c = contact(A(0), A(1), A(2), q);
    return {c.a, c.b};
  }
  if (nom == "part_elastique") return {part_elastique(A(0), A(1), A(2), A(3), q)};
  if (nom == "vitesse") {
    const auto v = vitesse(A(0), A(1), A(2), A(3), A(4), A(5), A(6), A(7), A(8), A(9), A(10), A(11), q);
    return {v.r, v.drdx, v.drds};
  }
  if (nom == "ecrasement") {
    const auto c = ecrasement(A(0), A(1), A(2), A(3), A(4), A(5), A(6), A(7), A(8), A(9), A(10), q);
    return {c.a, c.b};
  }
  if (nom == "activite") return {activite(A(0), A(1), table_selon(A(2) > 0.5), A(3))};
  if (nom == "rho_vapeur") return {rho_vapeur(A(0), A(1), table_selon(A(2) > 0.5), A(3))};
  if (nom == "chaleur_desorption_J_kg") return {chaleur_desorption_J_kg(A(0), A(1), q)};
  if (nom == "diffusivite_vapeur_air") return {diffusivite_vapeur_air(A(0), q)};
  if (nom == "conductivite") return {conductivite(A(0), A(1), q)};
  if (nom == "chaleur_massique") return {chaleur_massique(A(0), A(1), q)};
  if (nom == "p_sat_Pa") return {p_sat_Pa(A(0))};
  if (nom == "M_isotherme") return {M_isotherme(A(0), A(1), A(2) > 0.5)};
  throw std::invalid_argument("fonction inconnue : " + nom);
}
}  // namespace

PYBIND11_MODULE(densif6_core, m) {
  m.doc() = "Moteur C++ du modèle v6 (tests de croisement)";
  m.def("noms_parametres", &noms_parametres);
  m.def("parametres", [](const std::string& pj, const std::string& ma, const std::string& mo) {
    return tableau(modele(pj, ma, mo).p);
  });
  m.def("elements", [](const std::string& pj, const std::string& ma, const std::string& mo, double rho0) {
    const Modele md = modele(pj, ma, mo);
    const Elements e = elements(md.materiau, md.options, rho0);
    py::dict d;
    d["poids"] = tableau(e.poids);
    d["rr"] = tableau(e.rr);
    d["tl"] = tableau(e.tl);
    d["pop"] = e.pop;
    d["rr_bois"] = e.rr_bois;
    d["rr_vaisseaux"] = e.rr_vaisseaux;
    d["rr_fibres"] = e.rr_fibres;
    d["fraction_vaisseaux"] = e.fraction_vaisseaux;
    return d;
  });
  m.def("maillage", [](double e0_m, int n, const std::string& t) { return tableau(maillage(e0_m, n, t)); });
  m.def("fonction", [](const std::string& nom, py::array_t<double> p, std::vector<double> a) {
    return fonction(nom, vec(p), a);
  });
  m.def("table_activite", [](bool prolongee) { return tableau2(table_selon(prolongee).v, 101, 401); });
  m.def("conduction_implicite", [](py::array_t<double> T, py::array_t<double> C, py::array_t<double> h,
                                   py::array_t<double> k, double dt, int tb, double Tb, double hb, int th, double Th,
                                   double hh) {
    std::vector<double> t = vec(T);
    conduction_implicite(t, vec(C), vec(h), vec(k), dt, tb, Tb, hb, th, Th, hh);
    return tableau(t);
  });
  m.def("somme_np", [](py::array_t<double> a) {
    const auto v = vec(a);
    return somme_np(v.data(), v.size());
  });
  m.def("interp", [](py::array_t<double> x, py::array_t<double> xp, py::array_t<double> fp) {
    const auto vx = vec(x), vxp = vec(xp), vfp = vec(fp);
    std::vector<double> out;
    for (double xi : vx) out.push_back(interp(xi, vxp.data(), vfp.data(), vxp.size()));
    return tableau(out);
  });
  m.def("linspace", [](double a, double b, int n) { return tableau(linspace(a, b, n)); });
  m.def("profil_demi", [](std::vector<std::pair<std::string, double>> h, double M0, double e0, double T, double fd) {
    return tableau(profil_demi(h, M0, e0, T, fd));
  });
  m.def("simuler",
        [](const std::string& pj, const std::string& ma, const std::string& mo, const std::string& essai_json,
           const std::string& segments_json, int n, double dt_charge, bool complet) {
          const Modele md = modele(pj, ma, mo);
          const Essai e = essai_depuis(Json::lire(essai_json), {});
          std::vector<Segment> segs;
          if (!segments_json.empty()) segs = segments_depuis(Json::lire(segments_json));
          Resultat r;
          {
            py::gil_scoped_release libre;
            r = simuler(md, e, segs, n, dt_charge, complet);
          }
          return resultat_dict(r);
        },
        py::arg("projet"), py::arg("materiau"), py::arg("modele"), py::arg("essai"), py::arg("segments") = "",
        py::arg("n") = 0, py::arg("dt_charge") = 0.0, py::arg("complet") = false);
}
