#pragma once
// Estimations analytiques (densif5/thermique/estimation_analytique.py) : plaque chauffée sur ses deux faces,
// série de Fourier (Carslaw & Jaeger 1959, §3.3). Sert aux tests et aux animations.
namespace densif::thermique {

// θ = (T − Tp)/(Ti − Tp) à la position réduite ξ ∈ [0, 1] et au nombre de Fourier Fo.
double theta(double xi, double Fo, int n_termes = 60);
// Fo(t) = ∫ a dt / e(t)², e(t) = e0 (1 − min(v t / e0, eps_max)) ; t en s, e0 en mm, v en mm/min.
double fourier_compression(double t_s, double e0_mm, double v_mm_min, double a_m2_s, double eps_max);

}  // namespace densif::thermique
