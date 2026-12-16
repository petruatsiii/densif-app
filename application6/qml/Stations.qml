pragma Singleton
import QtQuick
import Densif

// Ce que montre chaque station pour la pièce active : la grandeur de la coupe, les profils, le tableau
// « reçoit / calcule / transmet », la phrase de lecture (écrite avec les valeurs du moteur) et l'essai proposé.
// Toutes les valeurs viennent de Simu (le moteur) ; ici, on choisit seulement quoi montrer.
QtObject {
    function f(x, d) { return Donnees.nombre(x, d) }
    function signe(x, d) { return (x > 0 ? "+" : "") + Donnees.nombre(x, d) }

    readonly property var decimales: ({
        "T": 1, "M": 1, "aw": 3, "dM": 3, "TgL": 1, "TgH": 1, "TsL": 1, "TsH": 1, "logTau": 2, "Ew": 0, "Ew_el": 0,
        "EN": 1, "sys": 1, "s_c": 2, "E0": 1, "eD": 3, "x": 3, "eps": 3, "h": 3, "rho": 0, "memoire": 3,
        "memoire_stockee": 3, "mecanosorption": 4, "logTauFix": 2, "z": 2
    })

    function config(n) {
        switch (n) {
        case 0: return {
            titre: "La pièce telle qu'elle entre dans la presse",
            grandeur: "M", palette: "eau", instant: "debut",
            profils: ["M"], table: ["M", "rho", "h", "T"],
            lecture: (v, s, p) => "Avant la pose, la pièce mesure " + f(p.e0, 2) + " mm et sa masse volumique anhydre vaut "
                     + f(p.rho0, 0) + " kg/m³. Son humidité n'est pas uniforme : " + f(v("M").coeur, 1) + " % au cœur et "
                     + f(v("M").face, 1) + " % sur la face du bas, reconstruites depuis les pesées datées de la pièce quand elles existent. "
                     + "Elle est découpée en " + s.M.length + " couches, plus fines près des plateaux.",
            essai: { condition: "M0", libelle: "Humidité initiale M0", unite: "%", de: 0, a: 25, decimales: 1, domaine: "eau", effet: "charge",
                     texte: "L'humidité initiale change la Tg de toute la pièce (station 3), donc la contrainte à laquelle elle s'écrase." }
        }
        case 1: return {
            titre: "La chaleur entre par les plateaux ; le cœur reste froid",
            grandeur: "T", palette: "chaleur", echelleFixe: "T", instant: "mi",
            profils: ["T"], table: ["T"],
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s (" + s.nomSegment + "), la face posée sur le plateau est à " + f(v("T").face, 1)
                     + " °C, le cœur à " + f(v("T").coeur, 1) + " °C et la face du haut à " + f(v("T").haut, 1) + " °C. "
                     + "La chaleur ne traverse l'épaisseur que lentement : pendant la charge, le cœur garde presque la température qu'il avait en entrant.",
            essai: { chemin: "thermique.conductivite_B", facteur: 0.5, libelle: "Conductivité : B", domaine: "chaleur", effet: "charge",
                     texte: "Un bois plus conducteur chauffe son cœur plus vite : la pièce se ramollit plus profondément." }
        }
        case 2: return {
            titre: "Les faces sèchent, le cœur garde son eau",
            grandeur: "M", palette: "eau", instant: "mi",
            profils: ["M"], table: ["M", "aw", "dM"],
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s, l'humidité vaut " + f(v("M").face, 1) + " % sur la face posée, "
                     + f(v("M").coeur, 1) + " % au cœur et " + f(v("M").haut, 1) + " % sur la face du haut. "
                     + "L'eau quitte d'abord les couches chaudes, près des plateaux.",
            essai: { chemin: "eau.facteur_diffusion_transverse", libelle: "Facteur de diffusion transverse", domaine: "eau", effet: "charge", log: true,
                     texte: "La vitesse à laquelle l'eau sort des couches chaudes change leur Tg, donc la contrainte." }
        }
        case 3: return {
            titre: "Le cœur humide se ramollit, les faces séchées restent dures",
            grandeur: "TsL", palette: "divergent", centre: true, instant: "mi",
            profils: ["TsL"], zero: true, table: ["T", "M", "TgL", "TgH", "TsL"],
            lecture: (v, s, p) => {
                const c = v("TsL").coeur, fa = v("TsL").face, h = v("TsL").haut
                return "À t = " + f(s.t, 0) + " s, le <b>cœur</b> (M = " + f(v("M").coeur, 1) + " %) a une Tg de la lignine de "
                     + f(v("TgL").coeur, 0) + " °C pour une température de " + f(v("T").coeur, 0) + " °C : T* = " + signe(c, 1) + " °C, il est "
                     + (c > 0 ? "<b>caoutchoutique</b>" : "<b>vitreux</b>") + ". La couche posée sur le plateau (M = " + f(v("M").face, 1)
                     + " %) a une Tg de " + f(v("TgL").face, 0) + " °C : T* = " + signe(fa, 1) + " °C, elle est "
                     + (fa > 0 ? "caoutchoutique" : "vitreuse") + ". La face du haut : T* = " + signe(h, 1) + " °C."
            },
            essai: { chemin: "transition_vitreuse.lignine_k", libelle: "k de la lignine en place", domaine: "bois", effet: "charge",
                     texte: "k règle combien l'eau abaisse la Tg de la lignine. La plage du curseur est celle de la littérature." }
        }
        case 4: return {
            titre: "La paroi est raide là où elle est vitreuse",
            grandeur: "Ew", palette: "bois", instant: "mi",
            profils: ["Ew", "sys"], yLog: true, table: ["TsL", "Ew", "EN", "sys"],
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s, le module de la paroi vaut " + f(v("Ew").face, 0) + " MPa sur la face posée et "
                     + f(v("Ew").coeur, 0) + " MPa au cœur ; son seuil d'écoulement " + f(v("sys").face, 1) + " MPa et " + f(v("sys").coeur, 1)
                     + " MPa. La paroi caoutchoutique cède sous une contrainte bien plus faible.",
            essai: { chemin: "paroi.seuil_paroi_MPa", libelle: "Seuil d'écoulement de la paroi", domaine: "bois", effet: "charge", log: true,
                     texte: "Le seuil de la paroi fixe le niveau du plateau de la courbe σ(ε)." }
        }
        case 5: return {
            titre: "Les cellules fléchissent, flambent puis se densifient",
            grandeur: "x", palette: "meca", instant: "fin",
            profils: ["x"], table: ["s_c", "E0", "eD", "x"], alveoles: true,
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s, les cellules de la face posée sont écrasées à " + f(100 * v("x").face, 0)
                     + " %, celles du cœur à " + f(100 * v("x").coeur, 0) + " %. Leur contrainte de flambement vaut "
                     + f(v("s_c").face, 2) + " MPa sur la face et " + f(v("s_c").coeur, 2) + " MPa au cœur : la couche la plus molle s'écrase la première.",
            essai: { chemin: "cellules.dispersion_densite_locale", libelle: "Dispersion de la densité locale", domaine: "bois", effet: "charge",
                     texte: "Des cellules de densités différentes flambent à des contraintes différentes : le plateau s'arrondit." }
        }
        case 6: return {
            titre: "La pièce s'écrase couche par couche",
            grandeur: "eps", palette: "meca", instant: "fin",
            profils: ["eps"], table: ["eps", "x", "rho", "h"], graphe: "charge",
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s, la contrainte vaut " + f(s.sigma, 2) + " MPa. La couche posée sur le plateau est écrasée de "
                     + f(100 * v("eps").face, 0) + " %, le cœur de " + f(100 * v("eps").coeur, 0) + " % : l'écrasement se concentre là où la paroi est molle.",
            essai: { chemin: "mecanosorption.mu", libelle: "Coefficient de mécanosorption μ", domaine: "meca", effet: "charge", log: true,
                     texte: "La mécanosorption ajoute une déformation quand l'humidité change sous charge." }
        }
        case 7: return {
            titre: "Un pas après l'autre",
            grandeur: "T", palette: "chaleur", echelleFixe: "T", instant: "mi",
            profils: ["T"], table: ["T", "M", "eps"], graphe: "dt",
            lecture: (v, s, p) => "Le moteur a fait " + s.nPas + " pas jusqu'à t = " + f(s.t, 1) + " s ; le dernier a duré " + f(s.dt, 3)
                     + " s. Pendant la charge, les pas sont courts (une petite part de l'écrasement chacun) ; au maintien, ils s'allongent."
        }
        case 8: return {
            titre: "Le maintien fige une partie de la forme",
            grandeur: "memoire", palette: "memoire", instant: "finMaintien",
            profils: ["memoire"], table: ["memoire", "memoire_stockee", "logTauFix"], graphe: "relaxation",
            lecture: (v, s, p) => "À t = " + f(s.t, 0) + " s (" + s.nomSegment + "), la mémoire élastique non fixée vaut δ = "
                     + f(v("memoire").face, 3) + " sur la face posée et " + f(v("memoire").coeur, 3) + " au cœur, pour δs = "
                     + f(v("memoire_stockee").face, 3) + " et " + f(v("memoire_stockee").coeur, 3) + " stockées pendant l'écrasement. "
                     + "Le temps de fixation y vaut 10<sup>" + f(v("logTauFix").face, 1) + "</sup> s et 10<sup>" + f(v("logTauFix").coeur, 1) + "</sup> s.",
            essai: { chemin: "memoire.tau_fixation_vapeur_180C_s", libelle: "Temps de fixation à 180 °C", domaine: "memoire", effet: "epaisseur", log: true,
                     texte: "Une fixation plus rapide garde plus de forme : l'épaisseur après sortie diminue." }
        }
        case 9: return {
            titre: "La prévision face à la mesure",
            grandeur: "rho", palette: "bois", instant: "derniere",
            profils: ["rho"], table: ["rho", "h", "M"], graphe: "comparaison",
            lecture: (v, s, p) => p.mesureMemePiece !== undefined ? ("Contrainte en fin de charge : " + f(p.sigmaFinCharge, 2) + " MPa prévus, "
                     + (p.sigmaFinChargeMesure !== undefined ? f(p.sigmaFinChargeMesure, 2) + " MPa mesurés. " : "pas de mesure. ")
                     + (p.eApres !== undefined ? "Épaisseur après sortie : " + f(p.eApres - p.demiLargeur, 2) + " – " + f(p.eApres + p.demiLargeur, 2) + " mm prévus"
                     + (p.eApresMesure !== undefined ? ", " + f(p.eApresMesure, 2) + " mm mesurés" + (Math.abs(p.eApresMesure - p.eApres) <= p.demiLargeur ? " (dans la plage)." : " (hors plage).") : ".") : "")) : "",
            essai: { chemin: "memoire.fraction_contacts_elastiques", libelle: "Fraction de contacts élastiques", domaine: "memoire", effet: "epaisseur",
                     texte: "La part des contacts entre parois qui reste élastique règle la reprise d'épaisseur à l'ouverture." }
        }
        }
        return {}
    }
}
