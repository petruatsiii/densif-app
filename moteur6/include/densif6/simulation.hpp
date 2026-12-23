#pragma once
// Simulation d'un essai entier (resolution/integrateur.py et simulation.py), sous forme d'objet reprenable :
//   pas()          un pas de temps complet ;
//   sous_calcul()  le bloc suivant seulement (eau, chaleur, propriétés, mécanique, mémoire) ;
//   etat()         copie de l'état de toutes les couches ;
//   chronos()      temps passé dans chaque bloc, nombre de pas et d'itérations de Newton.
// simuler() = boucle de pas() jusqu'à la fin : mêmes nombres que le noyau Python, dans le même ordre.
#include <array>
#include <atomic>
#include <functional>
#include <map>
#include <string>
#include <vector>

#include "densif6/essai.hpp"
#include "densif6/parametres.hpp"
#include "densif6/physique.hpp"

namespace densif6 {

enum TypeSegment : int { POSE = 0, CHARGE = 1, MAINTIEN = 2, REMONTEE = 3, FORCE = 4, SORTIE = 5 };
const char* nom_segment(int type);  // « pose », « charge », « maintien », « remontée », « force », « sortie »

// Un segment du protocole, tel que dans config/exemple_simulation.json.
struct Segment {
  int type = POSE;
  double duree_s = 0;        // pose, maintien, sortie, force
  double taux = 0;           // charge : course visée / e0
  double vitesse_mm_min = 0; // charge, remontée
  double force_N = 0;        // remontée (force d'arrêt), force
};

// Ce que config/projet.json dit du protocole, de la presse, de la discrétisation et des outils.
struct Projet {
  double mise_en_place_s = 35, maintien_minimal_s = 1, vitesse_ouverture_mm_min = 20, force_suivi_N = 200;
  double duree_suivi_s = 60, delai_pied_a_coulisse_s = 10, h_air_W_m2K = 20, T_ambiante_C = 20,
         h_air_ambiant_W_m2K = 10;
  double raideur_kN_mm = 100;
  int n_couches = 40;
  double increment_charge = 0.002, dt_maintien_max_s = 5, dt_ouverture_s = 0.1, dt_pose_s = 0.5;
  std::string maillage = "tchebychev";
  // calibration et évaluation
  double cal_vitesse_mm_min = 20, cal_eps_lo = 0.005, cal_eps_hi = 0.55, cal_t_max_maintien_s = 600;
  int cal_n_points_courbe = 28, cal_tours = 2;
  // échelles de l'étape « ensemble » (log10 σ, r, mm)
  double cal_echelle_charge = 0.07, cal_echelle_maintien = 0.04, cal_echelle_ouverture = 0.30;
  struct Etape {
    std::string nom;
    std::vector<std::string> parametres;
  };
  std::vector<Etape> cal_etapes;
  // indicateurs (mesure/indicateurs.py)
  double ind_fenetre_module_eps = 0.01, ind_eps_max_module = 0.08, ind_plateau_lo = 0.1, ind_plateau_hi = 0.3;
  // intervalles
  double demi_largeur_epaisseur_mm = 0.25;
};

// Le modèle complet : constantes, options, projet, tableau des paramètres.
struct Modele {
  Constantes materiau;
  Options options;
  Projet projet;
  // Bornes de calibration (« plage ») et constantes figées (MES ou « fige »), par chemin.
  std::map<std::string, std::pair<double, double>> plages;
  std::map<std::string, bool> figees;
  Param p;  // construire(materiau, options), mis à jour par preparer()
  void preparer() { p = construire(materiau, options); }
  Modele avec(const std::map<std::string, double>& valeurs) const;  // copie, constantes remplacées
};

std::vector<Segment> protocole_standard(const Essai& e, const Projet& pr, double taux = -1.0);

// Profil d'humidité initial (physique/conditionnement.py).
double diffusivite_eau_liee(double T_C, double M_pct);
// Loi D(T en °C, M en kg/kg) en m²/s ; vide : eau liée × facteur_D (v6.0–6.3).
using LoiDiffusion = std::function<double(double, double)>;
std::vector<double> profil_demi(const std::vector<std::pair<std::string, double>>& historique, double M0,
                                double e0_mm, double T_cond_C, double facteur_D, int n = 20, double M_max = 30.0,
                                const LoiDiffusion& D_transv = nullptr);
// Humidité (kg/kg) de chaque couche ; vide si l'histoire n'est pas connue.
std::vector<double> profil_couches(const Essai& e, const std::vector<double>& z_rel, double facteur_D,
                                   const LoiDiffusion& D_transv = nullptr);

// Résultat lisible d'une simulation (simulation.Resultat).
struct Resultat {
  std::vector<Segment> segments;
  std::vector<int> types;  // type de chaque segment
  std::vector<double> t, course_mm, course_bois_mm, sigma_MPa;
  std::vector<int> iseg;
  int N = 0;                       // couches
  std::vector<double> T, M;        // (pas, N) rangés par pas
  std::vector<double> eps, memoire, ecrasement;  // (pas, N) si enregistrement complet
  // instantanés de fin de segment (nseg, N) et scalaires (t, course traverse, course bois, σ)
  std::vector<double> fin_T, fin_M, fin_eps, fin_memoire, fin_ecrasement, fin_mecanosorption;
  std::vector<double> fin_M_moyenne;  // humidité moyenne de la couche, bords secs compris (bilan de masse, v6.6)
  std::vector<std::array<double, 4>> fin_scal;
  std::vector<double> z0_mm, h0_mm;
  double e0_mm = 0;
  double u_contact_mm = 0;               // retrait au moment où la traverse touche la pièce (v6.5)
  std::vector<double> M_debut, poids_couches;  // profil d'humidité à la pesée « avant », part d'épaisseur des couches
  Elements el;

  std::vector<int> indices(int type) const;  // indices des segments d'un type
  // (ε, σ) pendant la charge ; (temps depuis la fin de charge, σ) pendant le maintien, fin de charge comprise
  void charge(std::vector<double>& eps_out, std::vector<double>& sig_out) const;
  void maintien(std::vector<double>& t_out, std::vector<double>& sig_out) const;
  double epaisseur_apres_mm() const;
  struct Ouverture {
    double instantane_mm = 0, differe_mm = 0, e_apres_mm = 0, e_min_mm = 0, r_ouv = 0;
    std::vector<double> rem_d, rem_F, suivi_t, suivi_delta;
  };
  Ouverture ouverture(double aire_mm2) const;
  bool a_segment(int type) const;
};

// État de toutes les couches à un instant (pour les stations, l'intérieur et le suivi pas à pas).
struct Etat {
  double t = 0, dt = 0, u = 0, ub = 0, sigma = 0;
  int segment = 0, type_segment = 0, n_pas = 0;
  bool fini = false;
  int bloc_suivant = 0;
  std::vector<double> z_mm, h0_mm, h_mm;  // centre des couches (épaisseur initiale), épaisseurs initiale et actuelle
  std::vector<double> T, M, TgL, TgH, TsL, TsH, tau, Ew, Ew_el, EN, sys, aw, tau_fix;
  std::vector<double> s_c, psi_c, eD, E0, sv;     // moyennes pondérées des classes
  std::vector<double> x, memoire, memoire_stockee, mecanosorption, eps, rho;  // idem
  std::vector<double> M_moyenne;  // humidité moyenne de la couche, bords secs compris (M : milieu de la pièce)
  std::vector<double> retrait;    // retrait de la couche depuis l'humidité initiale
  std::vector<double> dM;  // eau perdue pendant le dernier pas
};

struct Chronos {
  std::array<double, 6> secondes{};  // pas de temps, eau, chaleur, propriétés, mécanique, mémoire
  long n_pas = 0, n_newton = 0, n_reponses = 0;
};

class Simulation {
 public:
  enum Bloc : int { PAS_DE_TEMPS = 0, EAU = 1, CHALEUR = 2, PROPRIETES = 3, MECANIQUE = 4, MEMOIRE = 5, N_BLOCS = 6 };
  static const char* nom_bloc(int b);
  static int station_du_bloc(int b);  // station du parcours où le bloc est décrit (affichage)

  Simulation(const Modele& m, const Essai& e, std::vector<Segment> segments = {}, int n_couches = 0,
             double dt_charge = 0.0, bool enregistrement_complet = false);

  bool fini() const { return fini_; }
  int bloc_suivant() const { return bloc_; }
  int sous_calcul();       // exécute le bloc suivant ; renvoie le bloc exécuté (-1 si fini)
  bool pas();              // un pas de temps complet ; false si la simulation était déjà finie
  void simuler(const std::atomic<bool>* annuler = nullptr);
  Etat etat() const;
  const Chronos& chronos() const { return chronos_; }
  Resultat resultat() const;
  double progression() const;  // 0 à 1 (temps simulé / durée prévue)
  const Param& parametres() const { return p_; }

 private:
  void preparer_segment();
  void fin_segment();
  void etat_couches(double dt);
  double M_moyenne(int i) const;
  double reponse(double sig, std::vector<double>& x_out, std::vector<double>& eps_out, double* dtot);
  void bloc_pas_de_temps();
  void bloc_eau();
  void bloc_chaleur();
  void bloc_proprietes();
  void bloc_mecanique();
  void bloc_memoire();

  // entrées
  Param p_;
  const TableActivite* tab_ = nullptr;
  Elements el_;
  std::vector<Segment> segs_;
  std::vector<std::array<double, 3>> seg_;  // tableau du noyau
  std::vector<double> h0_, h0mm_;
  double rho0_ = 0, A_mm2_ = 0, k_N_mm_ = 0, Lm_ = 0, Wm_ = 0, T_plateau_ = 0, T_air_enc_ = 0, h_air_enc_ = 0;
  double T_amb_ = 0, h_amb_ = 0, e0_mm_ = 0;
  std::array<double, 4> dts_{};
  long n_max_ = 0;
  int N_ = 0, NE_ = 0;
  bool complet_ = false;
  double duree_prevue_ = 1;
  // état
  std::vector<double> T_, M_, eps_c_, dM_, taur_, Cap_, hc_, kc_, Estar_v_, x_new_, eps_new_;
  std::vector<double> x_, dmem_, dsto_, ems_, cperm_, sc_, psic_, eD_, E0_, sv_, eD_v_;  // (N, NE)
  std::vector<double> M_init_, defl_, dvL_, dvH_, flex_, flex_new_, dflex_, esh_, msec_, FoL_, FoW_, kD_, Ew_;
  double u_contact_ = 0;
  std::vector<double> dmode_;                                                         // (N, NE, 3)
  std::array<double, 3> w_mode_{}, m_mode_{};
  bool fixe_sechage_ = false, fixation_ = false;
  double h_m_enc_ = 0, h_m_amb_ = 0;
  int js_ = 0, ty_ = 0, ty_prec_ = -1, bloc_ = PAS_DE_TEMPS;
  double t_ = 0, t0_ = 0, u_ = 0, ub_ = 0, sig_ = 0, dsig_prec_ = 0, dt_ = 0;
  long n_pas_seg_ = 0;
  bool fini_seg_ = false, fini_ = false;
  // enregistrements
  Resultat r_;
  Chronos chronos_;
};

// Simulation complète (simulation.simuler) : protocole standard si segments est vide.
Resultat simuler(const Modele& m, const Essai& e, const std::vector<Segment>& segments = {}, int n_couches = 0,
                 double dt_charge = 0.0, bool enregistrement_complet = false);

}  // namespace densif6
