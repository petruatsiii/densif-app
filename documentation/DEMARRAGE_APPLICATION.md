# Démarrage du projet « application de modélisation » — cahier des charges

À coller (ou joindre) au début de la nouvelle conversation, avec le zip `densif_v5_E14b.zip`.

## Contexte
Ce dossier est le modèle physique 1D de densification thermo-hydro-mécanique du peuplier (TFE UCLouvain), version
**5.0-E14b**, en Python (`main.py`, paquet `densif5/`, configuration `config/`, données `donnees/`, 128 tests dans
`tests/`). Documents de référence dans `references_app/documents/` (physique complète + synthèse avec le grand schéma),
résultats de validation croisée E14 dans `references_app/validation_E14/`, figures de référence dans
`references_app/figures/`. Le journal complet (E0 → E14b, briques retenues et rejetées) est dans
`documentation/JOURNAL_V5.md`, le résumé dans `documentation/MODELE_PHYSIQUE.md`.

## Objectif
Un logiciel de modélisation complet et propre, utilisable par d'autres (professeurs, jury, étudiants), pour **tester** le modèle et
**comprendre** tout le travail : données, constantes, lois, validation, limites.

## Exigences
1. **Vraie application de bureau, installable sur Windows, macOS et Linux** (pas un site web) : installateurs
   Windows (.exe ou .msi), macOS (.dmg) et Linux (AppImage ou .deb), sans Python à installer pour l'utilisateur.
   Construction automatique des trois installateurs (intégration continue, par exemple GitHub Actions avec une
   machine par système). Signaler les limites : sans certificat de signature, Windows et macOS affichent un
   avertissement au premier lancement.
2. **Tous les calculs en C++** : thermique, séchage, transition vitreuse, modules de paroi, cellules, viscosité
   (Eyring), mécanosorption, couches en série, ouverture, protocoles libres, et aussi les calculs lourds de
   calibration et de validation croisée (calcul parallèle sur tous les cœurs). Le moteur Python actuel sert de
   référence : tests de non-régression (mêmes courbes à une tolérance près sur les 54 pièces de la phase A) et
   mesure du gain de vitesse C++ / Python affichée dans l'application. Interface Qt (PySide6 ou Qt C++, à choisir
   dans le plan) ; aucun calcul physique dans l'interface.
3. **Suivi du calcul en temps réel** : voir comment le logiciel calcule, pas seulement le résultat.
   - Chronométrage par étape et par bloc physique (thermique, séchage, Tg, mécanique, itérations de Newton,
     ouverture), nombre de pas de temps et d'itérations, temps total, comparaison avec Python.
   - Mode « pas à pas » pédagogique : lancer, mettre en pause, avancer d'un pas de temps ou d'un sous-calcul, et
     inspecter à chaque étape ce que chaque bloc reçoit et renvoie (températures, humidités, T − Tg, modules,
     contraintes, déformations par couche).
   - Ordre des calculs visible : le grand schéma s'allume sur le bloc en cours de calcul.
4. **Simulateur** : conditions initiales libres (humidité, densité, dimensions, températures, vitesse, maintien,
   taux), protocole standard ou libre (paliers, décharges, recharges, fluage), résultats en direct.
5. **Intérieur de la pièce** : évolution dans le temps et dans l'épaisseur de T, M, T − Tg, modules de paroi,
   déformations (élastique, visqueuse, mécanosorptive), densité, contrainte ; cartes espace-temps, profils animés avec
   curseur de temps, schéma de la pièce qui s'écrase couche par couche.
6. **Données** : tous les essais (phases A, B, C), courbes mesurées superposées aux prédictions ; pièces désignées par
   leurs conditions, code entre parenthèses.
7. **Constantes** : chaque constante avec valeur, unité, sens physique, statut (LIT / DER / CAL / PROP / HYP / MES),
   source avec page ou équation, effet d'une variation ; curseurs pour les faire varier et voir l'effet en direct ;
   retour à la calibration de référence ; possibilité d'activer ou de désactiver chaque brique (mécanosorption,
   module élastique propre, seuil non local, etc.) pour voir ce qu'elle apporte ; sauvegarde de jeux de constantes.
8. **Validation** : validation croisée par réplicat, planchers, stabilité des constantes entre plis, figures
   (courbes, début de courbe, maintiens, recouvrance), intervalles à 95 %, avertissements hors domaine.
9. **Explication complète du modèle dans le logiciel** : grand schéma cliquable, une page par bloc (équations terme
   par terme, rôle physique, pourquoi il est nécessaire, sources), histoire E0 → E14, briques rejetées, limites,
   mesures à faire. Deux niveaux de lecture : un résumé simple pour tout le monde, et le détail complet
   (équations, hypothèses, sources avec pages, chiffres de validation) pour ceux qui creusent. Glossaire, infobulles
   sur chaque grandeur et chaque constante, liens entre les explications, les constantes et les graphiques.
10. **Grand schéma interactif (à refaire entièrement, celui de la synthèse PDF n'est pas assez clair)** :
    - zoom et déplacement libres (molette, glisser), vue d'ensemble puis zoom progressif ;
    - plusieurs niveaux de détail : vue d'ensemble (entrées → boucle → ouverture → sorties), puis chaque bloc
      s'ouvre en sous-blocs (par exemple « thermique » → bilan d'énergie, conduction, capacité, chaleur latente,
      conditions aux limites), jusqu'aux équations ;
    - cliquer sur un bloc ouvre sa fiche : ce qu'il calcule, ses entrées et sorties, ses équations terme par terme,
      ses constantes (modifiables depuis la fiche), sa source, pourquoi il est nécessaire, et un petit graphique qui
      montre son effet ;
    - flèches lisibles : ordre des calculs d'une couleur, rétroactions (densité → conduction, fermeture des pores →
      séchage, séchage → Tg → raideur, |dM| → mécanosorption) d'une autre, chaque flèche avec la grandeur échangée ;
    - pendant un calcul, le bloc actif s'allume (lien avec le suivi en temps réel) ; on peut cliquer sur un bloc pour
      voir ses valeurs à l'instant choisi ;
    - légende claire (statut des constantes, types de flèches), recherche d'une grandeur ou d'une constante qui
      surligne les blocs concernés, export en image haute résolution.
11. **Schémas animés qui montrent ce que chaque équation modélise** (pas seulement des formules), réglables par
    curseurs et calculés par le vrai moteur C++. Exemples :
    - thermique : la chaleur qui entre par les faces, le cœur qui reste froid, l'effet des 35 s de pose ;
    - séchage : l'eau qui quitte les couches chaudes, la vapeur bloquée quand les pores se ferment ;
    - transition vitreuse : la courbe Tg(M) de Kwei, un point (T, M) qui passe de vitreux à caoutchoutique ;
    - modules de paroi : la raideur qui chute en passant Tg, élastique contre effondrement ;
    - cellules : un nid d'abeilles qui fléchit, flambe, s'effondre puis dont les parois se touchent (densification),
      synchronisé avec la courbe contrainte-déformation ;
    - couches en série : la couche la plus molle qui s'écrase d'abord, le front d'effondrement qui avance ;
    - viscosité et mécanosorption : un amortisseur d'Eyring, la force qui chute au maintien, le fluage qui accélère
      quand la couche sèche ;
    - ouverture : les parois qui se décollent, part instantanée et part différée, effet du maintien.
    Chaque animation est accessible depuis le bloc correspondant du grand schéma.
12. **En plus** : analyse de sensibilité, comparaison de deux scénarios, export CSV / PDF, prédiction à l'aveugle.

## Mises à jour sans chemin à taper
- **Dans l'application** : menu « Mises à jour » → « Installer une mise à jour… » (ou glisser le dossier / le .zip
  dans la fenêtre), ou dépôt du paquet dans un dossier `mises_a_jour/` que l'application examine au démarrage. Elle
  reconnaît seule le paquet, vérifie qu'il correspond à la version installée (version de départ → version
  d'arrivée), affiche ce qui va changer, sauvegarde l'existant, applique, lance les tests de non-régression et
  propose de redémarrer ; retour arrière possible vers la version précédente.
- **Deux sortes de mises à jour** : le contenu (constantes, calibration, données, textes d'explication, schémas)
  s'applique directement dans l'application ; le code compilé (moteur C++, interface) passe par une mise à jour
  intégrée qui télécharge et installe la nouvelle version (ou un nouvel installateur), car une application installée
  ne peut pas remplacer ses propres fichiers compilés pendant qu'elle tourne.
- **Projet Python actuel** : `appliquer_maj.py` doit trouver seul le projet (le paquet est déposé dans le dossier du
  projet, ou le script cherche `main.py` + `densif5/` dans le dossier parent), sans argument à taper ; à intégrer dès
  la prochaine mise à jour du modèle.

## Règles de travail (inchangées)
- Ne jamais modifier l'Excel ni les fichiers de données ; ne rien recalibrer sans demande.
- Livraisons par paquets de mise à jour avec `appliquer_maj.py` (copies `.avant_maj`), pas le projet entier.
- Décimales avec un point ; textes en français ; avancement affiché pour les calculs longs ; l'application doit
  tourner sous Windows, macOS et Linux.
- Signaler ce qui sort de la littérature ; ne citer que des chiffres et des pages vérifiés.
- Commencer par un plan détaillé (architecture, étapes, ce qui sera livré à chaque étape) et le faire valider avant
  d'écrire du code.

## À intégrer aussi
- La figure des maintiens en validation croisée par condition (`15_maintiens_validation_croisee`, r(t) mesuré /
  prévu), à produire automatiquement par `valider` (prévu pour la prochaine mise à jour du modèle).
- Question à trancher avant une mise en ligne publique : les données expérimentales peuvent-elles être publiques
  (accord des promoteurs) ?
