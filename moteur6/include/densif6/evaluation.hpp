#pragma once
// Évaluation d'un modèle sur des pièces (analyse/evaluation.py, mesure/forme.py, mesure/indicateurs.py pour les
// courbes prévues, analyse/plancher.py). Mêmes grandeurs, mêmes grilles, mêmes définitions que le Python.
#include <array>
#include <cmath>
#include <atomic>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "densif6/essai.hpp"
#include "densif6/simulation.hpp"

namespace densif6 {

enum Partie : int { P_COURBE = 1, P_MAINTIEN = 2, P_OUVERTURE = 4, P_TOUT = 7 };

constexpr int N_CRITERES = 10;
// E_app, sigma_y, sigma_pl, pente_rel, eps_D, remontee, E_el, sigma_coude, eps_coude, larg_coude
const std::array<const char*, N_CRITERES>& noms_criteres();
bool critere_log(int k);  // écart en log10 (sinon écart absolu)

struct IndicateursCharge {
  double E_app = NAN, sigma_pl = NAN, pente_pl = NAN, eps_y = NAN, sigma_y = NAN, eps_max = NAN, sigma_max = NAN,
         W_tot = NAN, eps_D = NAN;
  bool eps_D_atteint = false;
};
IndicateursCharge indicateurs_charge(const std::vector<double>& eps, const std::vector<double>& sig, const Projet& pr);
struct Elastique {
  double E_el = NAN, sigma_coude = NAN, eps_coude = NAN, larg_coude = NAN;
};
Elastique elastique(const std::vector<double>& eps, const std::vector<double>& sig);
// Les 10 critères d'une courbe (remontee non remplie)
std::array<double, N_CRITERES> indicateurs_courbe(const std::vector<double>& eps, const std::vector<double>& sig,
                                                  const Projet& pr);
std::array<double, N_CRITERES> ecarts_forme(const std::vector<double>& eps_p, const std::vector<double>& sig_p,
                                            const std::vector<double>& eps_m, const std::vector<double>& sig_m,
                                            const Projet& pr);

std::vector<double> grille(double lo, double hi, int n);
bool a_maintien(const Essai& e);
std::vector<double> grille_maintien(const Essai& e, double t_max = 600.0);
std::vector<double> relaxation_mesuree(const Essai& e, const std::vector<double>& g);

struct LigneEvaluation {
  std::string code, conditions, H, phase;
  double T = 0, t_maintien_min = 0, v_mm_min = 0, M0 = NAN;
  std::optional<double> replicat;
  std::string pli;
  // courbe
  bool a_courbe = false;
  std::vector<double> grille_courbe, ecarts_courbe, eps, sigma;
  double rms_log = NAN, biais_log = NAN;
  std::array<double, N_CRITERES> forme{};
  // maintien
  bool a_maint = false;
  std::vector<double> t_maintien, r_prevu, r_mesure;
  double maintien_rms = NAN, maintien_biais = NAN;
  // ouverture
  bool a_ouv = false;
  double e_apres_prevu_mm = NAN, instantane_prevu_mm = NAN, differe_prevu_mm = NAN, r_ouv = NAN;
  std::optional<double> e_apres_mesure_mm, ecart_mm, instantane_mesure_mm, differe_mesure_mm, suivi_rms_mm,
      remontee_rms_log;
  std::optional<double> eau_prevue_pts, eau_mesuree_pts;  // eau perdue pendant l'essai (points d'humidité)
  std::vector<double> suivi_t, suivi_delta, rem_d, rem_F;
  std::shared_ptr<Resultat> resultat;
};

// Eau perdue du début à la fin de la simulation, bords secs compris (points d'humidité).
double eau_perdue_pts(const Resultat& r);
LigneEvaluation evaluer_piece(const Modele& m, const Essai& e, int parties = P_TOUT, bool garder = false);
// Mêmes grandeurs depuis une simulation déjà faite (protocole standard, tronqué selon parties).
LigneEvaluation evaluer_resultat(const Modele& m, const Essai& e, std::shared_ptr<Resultat> r, int parties = P_TOUT,
                                 bool garder = false);

// Avancement : (fait, total, code de la pièce). Appelé depuis le fil qui l'a terminée.
using Avancement = std::function<void(int, int, const std::string&)>;
int n_coeurs();
// Évalue les pièces en parallèle (ordre conservé). annuler : arrêt demandé (lève std::runtime_error).
std::vector<LigneEvaluation> evaluer(const Modele& m, const std::vector<const Essai*>& essais, int parties = P_TOUT,
                                     bool garder = false, const Avancement& av = nullptr,
                                     const std::atomic<bool>* annuler = nullptr);

struct StatCritere {
  double rms = NAN, biais = NAN;
  int n = 0;
};
struct Synthese {
  int n = 0;
  double courbe_rms_log = NAN, courbe_biais_log = NAN, maintien_rms = NAN, e_apres_rms_mm = NAN,
         e_apres_biais_mm = NAN, instantane_rms_mm = NAN, differe_rms_mm = NAN, suivi_rms_mm = NAN,
         remontee_rms_log = NAN, eau_biais_pts = NAN, eau_rms_pts = NAN;
  bool a_forme = false;
  std::array<StatCritere, N_CRITERES> forme{};
};
Synthese synthese(const std::vector<LigneEvaluation>& lignes);

// Bilan d'eau (audit du 14/12/2026) : eau perdue prévue par le modèle (moyenne des couches pondérée par leur
// épaisseur initiale, du début à la fin de la simulation) face à celle des pesées avant et après l'essai,
// rapportée à la masse anhydre m0 (ou, à défaut, m_avant / (1 + M0)). En points d'humidité.
struct BilanEau {
  std::string code, conditions, H;
  double M0 = NAN, M_fin_prevue = NAN, perte_prevue_pts = NAN, perte_mesuree_pts = NAN;
};
std::vector<BilanEau> bilan_eau(const Modele& m, const std::vector<const Essai*>& essais,
                                const Avancement& av = nullptr, const std::atomic<bool>* annuler = nullptr);

struct Planchers {
  double courbe_rms_log = NAN, maintien_rms = NAN, e_apres_rms_mm = NAN, e_apres_dispersion_mm = NAN,
         instantane_rms_mm = NAN, differe_rms_mm = NAN;
};
Planchers planchers(const std::vector<Essai>& essais, const Projet& pr);

}  // namespace densif6
