#include "verif.hpp"

#include "densif/version.hpp"

TEST(Version, NonVide) {
  VERIF(!(densif::version().empty()));
  VERIF_EGAL(densif::version_modele(), "5.0-E14c");
}
