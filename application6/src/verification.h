#pragma once
// Vérifications en ligne de commande : --verifier (contenu lisible et complet, moteur qui tourne)
// et --non-regression (moteur contre les sorties de référence du Python v6 rangées dans contenu6/references).
#include <cstdio>

namespace Verification {
int verifier(FILE* sortie);
int nonRegression(FILE* sortie);
}  // namespace Verification
