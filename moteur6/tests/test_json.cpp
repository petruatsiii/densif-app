#include "densif6/json.hpp"
#include "verif.hpp"

using densif6::Json;

TEST(json, aller_retour) {
  const Json j = Json::lire(R"({"a": 1.5, "b": [1, 2e-3, -4], "c": "éé\n", "d": true, "e": null})");
  VERIF_EGAL(j["a"].nombre(), 1.5);
  VERIF_EGAL(j["b"].taille(), 3u);
  VERIF_EGAL(j["b"][1].nombre(), 2e-3);
  VERIF_EGAL(j["c"].texte(), std::string("éé\n"));
  VERIF(j["d"].booleen());
  VERIF(j["e"].nul());
  VERIF(j["absent"].nul());
  const Json k = Json::lire(j.ecrire(2));
  VERIF_EGAL(k.ecrire(), j.ecrire());
}

TEST(json, nombres_exacts) {
  for (double x : {0.1, 1.0 / 3.0, 6.02214076e23, -2.5e-300, 0.10000001557370543, 370.91688629721})
    VERIF_EGAL(densif6::lire_nombre(densif6::texte_nombre(x)), x);
}

TEST(json, erreurs) {
  VERIF_LEVE(Json::lire("{\"a\": }"), std::runtime_error);
  VERIF_LEVE(Json::lire("[1, 2"), std::runtime_error);
}
