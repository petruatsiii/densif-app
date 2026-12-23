// Module Python densif6_core : sert UNIQUEMENT aux tests de croisement avec reference_python_v6 (l'application
// appelle la bibliothèque C++ directement). Les configurations passent en texte JSON.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <stdexcept>

#include "densif6/ablation.hpp"
#include "densif6/calibration.hpp"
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
  d["fin_M_moyenne"] = tableau2(r.fin_M_moyenne, ns, N);
  d["u_contact_mm"] = r.u_contact_mm;
  d["M_debut"] = tableau(r.M_debut);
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
  if (nom == "seuil_eyring") return {seuil_eyring(A(0), A(1), A(2), A(3), q)};
  if (nom == "retention") return {retention(A(0))};
  if (nom == "module_paroi_memoire") return {module_paroi_memoire(A(0), A(1), A(2), A(3), q)};
  if (nom == "diffusivite_eau_liee") return {diffusivite_eau_liee_M(A(0), A(1))};
  if (nom == "diffusivite_transverse") return {diffusivite_transverse(A(0), A(1), A(2), A(3), q, table_selon(A(4) > 0.5), A(5))};
  if (nom == "reste_plaque") return {reste_plaque(A(0))};
  if (nom == "coeur_plaque") return {coeur_plaque(A(0))};
  if (nom == "taux_coeur") return {taux_coeur(A(0), A(1))};
  if (nom == "part_bord") return {part_bord(A(0))};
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
const BaseEssais& base(const std::string& dossier) {
  static std::map<std::string, BaseEssais> cache;
  auto it = cache.find(dossier);
  if (it == cache.end()) it = cache.emplace(dossier, charger_essais(dossier)).first;
  return it->second;
}
py::object opt(const std::optional<double>& v) { return v ? py::object(py::float_(*v)) : py::object(py::none()); }
py::dict ligne_dict(const LigneEvaluation& o) {
  py::dict d;
  d["code"] = o.code;
  d["conditions"] = o.conditions;
  if (o.a_courbe) {
    d["ecarts_courbe"] = tableau(o.ecarts_courbe);
    d["rms_log"] = o.rms_log;
    d["biais_log"] = o.biais_log;
    py::dict f;
    for (int k = 0; k < N_CRITERES; ++k) f[noms_criteres()[k]] = o.forme[k];
    d["forme"] = f;
  }
  if (o.a_maint) {
    d["t_maintien"] = tableau(o.t_maintien);
    d["r_prevu"] = tableau(o.r_prevu);
    d["r_mesure"] = tableau(o.r_mesure);
    d["maintien_rms"] = o.maintien_rms;
    d["maintien_biais"] = o.maintien_biais;
  }
  if (o.a_ouv) {
    d["e_apres_prevu_mm"] = o.e_apres_prevu_mm;
    d["ecart_mm"] = opt(o.ecart_mm);
    d["instantane_prevu_mm"] = o.instantane_prevu_mm;
    d["differe_prevu_mm"] = o.differe_prevu_mm;
    d["r_ouv"] = o.r_ouv;
    if (o.instantane_mesure_mm) d["instantane_mesure_mm"] = *o.instantane_mesure_mm;
    if (o.differe_mesure_mm) d["differe_mesure_mm"] = *o.differe_mesure_mm;
    if (o.suivi_rms_mm) d["suivi_rms_mm"] = *o.suivi_rms_mm;
    if (o.remontee_rms_log) d["remontee_rms_log"] = *o.remontee_rms_log;
    if (o.eau_mesuree_pts) {
      d["eau_prevue_pts"] = *o.eau_prevue_pts;
      d["eau_mesuree_pts"] = *o.eau_mesuree_pts;
    }
  }
  return d;
}
py::dict synthese_dict(const Synthese& s) {
  py::dict d;
  d["n"] = s.n;
  d["courbe_rms_log"] = s.courbe_rms_log;
  d["courbe_biais_log"] = s.courbe_biais_log;
  d["maintien_rms"] = s.maintien_rms;
  d["e_apres_rms_mm"] = s.e_apres_rms_mm;
  d["e_apres_biais_mm"] = s.e_apres_biais_mm;
  d["instantane_rms_mm"] = s.instantane_rms_mm;
  d["differe_rms_mm"] = s.differe_rms_mm;
  d["suivi_rms_mm"] = s.suivi_rms_mm;
  d["remontee_rms_log"] = s.remontee_rms_log;
  d["eau_biais_pts"] = s.eau_biais_pts;
  d["eau_rms_pts"] = s.eau_rms_pts;
  if (s.a_forme) {
    py::dict f;
    for (int k = 0; k < N_CRITERES; ++k) {
      py::dict c;
      c["rms"] = s.forme[k].rms;
      c["biais"] = s.forme[k].biais;
      c["n"] = s.forme[k].n;
      f[noms_criteres()[k]] = c;
    }
    d["forme"] = f;
  }
  return d;
}
std::vector<const Essai*> choisir(const BaseEssais& b, const std::vector<std::string>& codes) {
  std::vector<const Essai*> E;
  for (const auto& c : codes) {
    const Essai* e = b.trouver(c);
    if (!e) throw std::invalid_argument("essai inconnu : " + c);
    E.push_back(e);
  }
  return E;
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
  m.def("evaluer", [](const std::string& pj, const std::string& ma, const std::string& mo, const std::string& dossier,
                      std::vector<std::string> codes, int parties) {
    const Modele md = modele(pj, ma, mo);
    const auto E = choisir(base(dossier), codes);
    std::vector<LigneEvaluation> L;
    {
      py::gil_scoped_release libre;
      L = evaluer(md, E, parties);
    }
    py::list out;
    for (const auto& o : L) out.append(ligne_dict(o));
    return py::make_tuple(out, synthese_dict(synthese(L)));
  }, py::arg("projet"), py::arg("materiau"), py::arg("modele"), py::arg("dossier"), py::arg("codes"),
     py::arg("parties") = 7);
  m.def("ablation", [](const std::string& pj, const std::string& ma, const std::string& mo, const std::string& dossier,
                       std::vector<std::string> codes, const std::string& briques, int n_couches) {
    const Modele md = modele(pj, ma, mo);
    const auto E = choisir(base(dossier), codes);
    std::vector<LigneAblation> L;
    {
      py::gil_scoped_release libre;
      L = ablation(md, E, briques_depuis(Json::lire(briques)), n_couches);
    }
    py::dict d;
    for (const auto& l : L) {
      py::dict s = synthese_dict(l.synthese);
      s["instables"] = l.instables;
      s["erreur"] = l.erreur;
      d[py::str(l.cle)] = s;
    }
    return d;
  });
  m.def("planchers", [](const std::string& pj, const std::string& dossier) {
    const Planchers P = planchers(base(dossier).essais, projet_depuis(Json::lire(pj)));
    py::dict d;
    d["courbe_rms_log"] = P.courbe_rms_log;
    d["maintien_rms"] = P.maintien_rms;
    d["e_apres_rms_mm"] = P.e_apres_rms_mm;
    d["e_apres_dispersion_mm"] = P.e_apres_dispersion_mm;
    d["instantane_rms_mm"] = P.instantane_rms_mm;
    d["differe_rms_mm"] = P.differe_rms_mm;
    return d;
  });
  m.def("calibrer_etape", [](const std::string& pj, const std::string& ma, const std::string& mo,
                             const std::string& dossier, std::vector<std::string> codes, int i_etape) {
    const Modele md = modele(pj, ma, mo);
    const auto E = choisir(base(dossier), codes);
    ResultatEtape r;
    {
      py::gil_scoped_release libre;
      r = calibrer_etape(E, md, md.projet.cal_etapes.at(static_cast<size_t>(i_etape)));
    }
    py::dict d;
    d["params"] = r.params;
    d["rms"] = r.rms;
    d["incertitude_rel"] = r.incertitude_rel;
    d["en_butee"] = r.en_butee;
    d["evaluations"] = r.evaluations;
    return d;
  });
}
