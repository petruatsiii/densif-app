#include "densif/resolution/protocole.hpp"

#include <algorithm>

namespace densif::resolution {

double Phase::course(double t_s) const {
  if (duree_s <= 0) return course_fin_mm;
  const double f = std::min(std::max((t_s - t_debut_s) / duree_s, 0.0), 1.0);
  return course_debut_mm + f * (course_fin_mm - course_debut_mm);
}

std::vector<Phase> phases(const ConditionsEssai& e, const ReglagesProtocole& r, bool avec_maintien) {
  using thermique::ConditionLimite;
  const double Tp = e.T_plateaux_C;
  const ConditionLimite contact = ConditionLimite::contact(Tp, r.resistance_contact_m2K_W);
  ConditionLimite pose = r.contact_pose_convection ? ConditionLimite::convection(Tp, r.h_contact_pose_W_m2K) : contact;
  if (r.contact_pose_resistance) pose = ConditionLimite::contact(Tp, r.resistance_pose_m2K_W);
  const ConditionLimite air = ConditionLimite::convection(Tp, r.h_air_W_m2K);
  const double course_max = e.taux_compression * e.e0_mm;
  const double t_mp = r.mise_en_place_s;
  const double t_ch = course_max / (e.v_mm_min / 60.0);
  std::vector<Phase> out;
  if (t_mp > 0) out.push_back({"mise_en_place", -t_mp, t_mp, pose, air, 0.0, 0.0});
  out.push_back({"charge", 0.0, t_ch, contact, contact, 0.0, course_max});
  if (avec_maintien && e.t_maintien_min > 0)
    out.push_back({"maintien", t_ch, 60.0 * e.t_maintien_min, contact, contact, course_max, course_max});
  return out;
}

}  // namespace densif::resolution
