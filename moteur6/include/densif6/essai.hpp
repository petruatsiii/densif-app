#pragma once
// Un essai (pièce, conditions initiales, mesures) tel que l'exporte outils/exporter_donnees.py depuis la lecture
// Python (densif6.donnees). Le moteur ne lit ni l'Excel ni les courbes : il reçoit ces structures remplies.
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace densif6 {

struct Courbe {
  std::string fichier;
  std::vector<double> t, d, F, d_bois;
  int i_fin_charge = 0, i_ouverture = 0, i_suivi = 0;
  bool suivi_valide = false;
  double duree_maintien_s() const { return t.empty() ? 0.0 : t[i_ouverture] - t[i_fin_charge]; }
};

struct MesureOuverture {
  double instantane_mm = 0, differe_mm = 0;
  std::vector<double> t, delta, rem_d, rem_F;
};

// Grandeurs mesurées dérivées (définitions figées de mesure/indicateurs.py, calculées par le Python à l'export).
struct Mesure {
  std::vector<double> charge_eps, charge_sigma;  // courbe de charge compensée du pied (ε, MPa)
  bool a_maintien = false;
  std::vector<double> maintien_t, maintien_r;  // r(t) = F/F(fin de charge)
  std::optional<MesureOuverture> ouverture;
};

struct Essai {
  std::string code, echantillon, phase, H, T_niv, v_niv, t_niv, M0_source, etiquette, etiquette_courte;
  std::optional<double> replicat;
  double T_plateaux_C = 0, T_initiale_C = 20, v_mm_min = 20, t_maintien_min = 0;
  double e0_mm = 0, L0_mm = 0, W0_mm = 0;
  std::optional<double> m_avant_g, m0_g, M0_pct, rho0, T_excel_C, M0_incertitude_pct, F_max_excel_kN;
  std::optional<double> e_apres_mm, W_apres_mm, L_apres_mm, m_apres_g, taux_compression;
  bool m0_etuve = false, utilisable = false;
  std::vector<std::string> exclu, notes;
  std::vector<std::pair<std::string, double>> historique_M;  // pesées datées (ISO, M %)
  std::optional<Courbe> courbe;
  std::optional<Mesure> mesure;
  double aire0_mm2() const { return L0_mm * W0_mm; }
};

// Pièce décrite par ses seules conditions initiales (simulateur, resolution/libre.py).
Essai essai_libre(const std::string& nom, double e0_mm, double L0_mm, double W0_mm, double rho0, double M0_pct,
                  double T_initiale_C, double T_plateaux_C, double v_mm_min, double t_maintien_min,
                  double taux_compression = 0.60, const std::string& H = "—");

// Désignation par les conditions (Essai.etiquette du Python).
std::string etiquette(const Essai& e, bool avec_code = true, bool courte = false);

}  // namespace densif6
