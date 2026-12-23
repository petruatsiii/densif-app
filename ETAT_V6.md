# État d'avancement — application v6

Branche `v6`. Cahier des charges : `documentation/DEMARRAGE_APPLICATION_V6.md`. Plan : `PLAN_V6.md`.

## Prochaine action
1. L'utilisateur publie la **v2.2.0** (modèle 6.7.0) sur GitHub : étiquette `v2.2.0` sur la branche `v6`. La 2.1.0 n'est
   pas publiée (décision de l'utilisateur, 23/12/2026 : passer directement de la 2.0.0 à la 2.2.0).
2. Retours de l'utilisateur ; corrections en v2.2.N.
3. En attente de l'utilisateur (journal 6.7.0) : désactiver ou non les trois briques sans effet (migration, profil
   d'humidité, diffusion radiale).

## Fait
- 16/12/2026 : branche `v6` ; `reference_python_v6/` = modèle Python 6.3.4 (inchangé). `PLAN_V6.md` et maquettes
  « Atelier » validés par l'utilisateur (D1 : visibilité du dépôt inchangée ; D2 à D4 laissés à l'appréciation).
- W0 à W3 — moteur C++ `moteur6/` (bibliothèque `densif6`) : matériau, chaleur, eau, cellules, mécanique,
  mémoire, protocole ; outils (évaluation, calibration, validation, planchers, sensibilité, extrapolation,
  identifiabilité, bilan d'eau). Croisement C++ / Python (`tests_croisement6/`, module pybind11) : 89 tests verts ;
  sorties identiques au bit près sur les 72 essais ; évaluation globale à 1.6e-12 près ; calibration 3 à 4 fois
  plus rapide que le Python.
- W4 à W7 — interface Qt Quick : accueil, parcours (10 stations, 8 pages de document), simulateur (pièce active,
  conditions libres, protocole libre, exports CSV et PDF), intérieur de la pièce (16 grandeurs, carte, coupe,
  profils), essais, constantes, validation, outils avancés, suivi du calcul pas à pas, découvrir, réglages ; thèmes
  clair et sombre ; glossaire et sources (statuts LIT, DER, CAL, PROP, HYP, MES).
- W8 — tests de l'application : `tests_application` (11 tests Qt Test : contenu, simulation identique au moteur et
  aux références, simulation libre, constantes, recherche, lecteur zip, paquet de contenu de bout en bout, outils,
  contrastes WCAG clair et sombre) et `tests_qml` (32 tests Qt Quick Test : 11 écrans, 10 stations, 8 pages, sans
  erreur QML). `outils/tests.py` réécrit pour le v6 (familles cpp, application, croisement, contenu, référence).
  Mises à jour du contenu par paquet (`outils/maj/construire_maj_contenu6.py`, empreintes, non-régression,
  retour arrière). Installateurs : Inno Setup (Windows), AppImage (Linux) dans `publication.yml` (macOS abandonné à la demande de
  l'utilisateur ; `packaging/macos/` conservé, non construit).
- Chiffres de la porte W8 (16/12/2026, Linux) : `python outils/tests.py` complet → TOUT PASSE (cpp 8, application
  11 + 32, croisement 89, contenu toutes pièces dans les tolérances, référence Python 34). Non-régression : pire
  écart |Δσ|/σmax = 6.03e-08 (tolérance 1e-3). Installation Linux (`cmake --install` dans
  `dist/densif.AppDir/usr`) : `densif --verifier` et `--non-regression` OK sans écran ; AppImage construite et
  vérifiée (`--appimage-extract-and-run --verifier`).
- Intégration continue verte sur Linux et Windows (run 49863969303). Construction d'essai des installateurs : Windows
  et Linux verts, application installée contrôlée (`--verifier`, `--non-regression`) sur les deux.

- 16/12/2026 : **v2.0.0 publiée** par l'utilisateur (https://github.com/petruatsiii/densif-app/releases/tag/v2.0.0) ;
  run 49870761089 vert ; installateurs joints : `densif-2.0.0-windows-installateur.exe` (57.1 Mo),
  `densif-2.0.0-linux-x86_64.AppImage` (51.2 Mo).

- 23/12/2026 — **application 2.1.0, modèle 6.6.0** (demande de l'utilisateur, paquet `maj_densif6_vers_6.6.0.zip`) :
  - `reference_python_v6/` mis à jour par le paquet (chemins des données gardés) ; document LaTeX et PDF 6.6.0.
  - Moteur : seuil d'Eyring, plastification commune, module caoutchoutique unique, t/l exact, élasticité sur l'épaisseur
    actuelle, retrait, diffusion transverse de Siau et migration entre couches, facteur radial, plaque de Crank (milieu et
    bords), lois des cellules ouvertes, viscoélasticité à mémoire (option), calibration « ensemble », bilan d'eau bords
    compris. Toutes les options 6.3 restent basculables. Entrées impossibles refusées (NaN : lecture hors table avant).
  - `contenu6/donnees/essais.json` réexporté : la lecture Python 6.6.0 corrige la masse sèche des pièces H1 et H2 (bilan de
    masse). L'Excel, les courbes et `courbes.bin` sont inchangés.
  - Interface : page « Hypothèses propres au modèle » et « Références », sources avec raison et lecture, constantes sans
    effet signalées, option cellules ouvertes / nid d'abeilles, eau perdue dans les synthèses, « Essaie » des stations 2 à 6
    sur des grandeurs actives. Constantes et options modifiées sous un autre modèle : remises à la référence au démarrage.
  - Chiffres : `outils/tests.py` complet → TOUT PASSE (cpp 9, application 13 + 34, croisement 113, contenu, référence 46).
    Croisement ≤ 1e-12 sur les 72 essais. Non-régression : |Δσ|/σmax ≤ 5.4e-08. Autres phases 0.197 / 0.63 mm et autres
    vitesses 0.136 / 0.48 mm : les chiffres du journal 6.6.0 (F4).
  - Non porté : la commande `externe` (essais d'autres laboratoires) ; ses résultats sont à la station 9.

- 23/12/2026 — **application 2.2.0, modèle 6.7.0** (paquet `maj_densif6_vers_6.7.0.zip`). Lois, constantes et résultats
  identiques à la 6.6.0 ; la 6.7.0 ajoute l'étude d'ablation et complète le document (44 pages).
  - Moteur : 8 interrupteurs (chaleur d'évaporation, séchage, fermeture des vaisseaux, migration, flambement, charnières,
    seuil thermique, sensibilité à la vitesse), en place par défaut ; `ablation.hpp/.cpp` (niveau 1).
  - Outils → « Ablation » : les 29 briques retirées une à une sur le modèle en cours (environ 1 min sur 2 cœurs), avec la
    conclusion de l'étude complète. Briques et résultats publiés : `contenu6/parcours/ablation.json`, écrit par
    `outils/contenu.py` depuis `reference_python_v6/resultats/v6.7.0_…_ablation/` (versionné exprès, malgré .gitignore).
  - Les niveaux 2 et 3 (recalibration, extrapolation) ne se recalculent pas dans l'application : ils sont dans la page
    « Retirer une brique ».
  - Corrigé : au changement d'outil, l'ancienne vue lisait les résultats du nouveau (défaut déjà présent en 2.0.0).
  - Corrigé : sur une petite fenêtre (dès 1100 × 700), la recherche couvrait la pièce active et « Réglages » couvrait
    « Outils » (défauts déjà présents en 2.0.0).
  - Chiffres : `outils/tests.py` complet → TOUT PASSE (cpp 9, application 14 + 36, croisement 130, contenu, référence 52).
    Les 29 ablations redonnent les erreurs publiées à 1e-6 près (54 pièces). Non-régression : Δσ/σmax = 5.41e-08 ; épaisseurs 0 mm ; 3.6 s.

## Blocages
- Aucun.
