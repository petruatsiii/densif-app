#pragma once
// Où trouver le contenu (contenu6/) : celui du dossier utilisateur s'il a été mis à jour et qu'il est complet,
// sinon celui livré avec l'application (à côté de l'exécutable, dans Resources sous macOS, dans share/densif
// sous Linux), sinon celui des sources (développement).
#include <QString>
#include <QVersionNumber>

namespace Chemins {
QString utilisateur();        // dossier de données de l'utilisateur (créé au besoin)
QString contenuLivre();       // contenu livré avec l'application
QString contenuUtilisateur(); // contenu mis à jour (peut ne pas exister)
QString contenu();            // celui qui est utilisé
QVersionNumber versionContenu(const QString& dossier);
bool contenuComplet(const QString& dossier);
void forcerContenu(const QString& dossier);  // tests et --verifier
}  // namespace Chemins
