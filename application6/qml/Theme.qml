pragma Singleton
import QtQuick

// Jetons de la direction artistique « Atelier » (PLAN_V6.md, section 5). Aucun composant n'écrit une couleur en dur.
QtObject {
    id: t
    property bool sombre: false
    property real echelle: 1.0          // taille du texte, 0.9 à 1.3

    // Fonds et textes
    readonly property color fond: sombre ? "#17140f" : "#f6f3ee"
    readonly property color surface: sombre ? "#211d18" : "#ffffff"
    readonly property color surface2: sombre ? "#1b1814" : "#faf7f2"     // encart dans une carte
    readonly property color survol: sombre ? "#2a251f" : "#f1ece4"
    readonly property color bordure: sombre ? "#3a332b" : "#e7e1d8"
    readonly property color bordureForte: sombre ? "#574d41" : "#cfc6b9"
    readonly property color texte: sombre ? "#ece6dc" : "#1c1915"
    readonly property color texte2: sombre ? "#b8afa2" : "#57524c"        // secondaire (≥ 4.5:1 sur fond et surface)
    readonly property color texte3: sombre ? "#a39a8d" : "#6b645d"        // légendes
    readonly property color inverse: sombre ? "#17140f" : "#ffffff"
    readonly property color encre: sombre ? "#ece6dc" : "#1c1915"         // boutons pleins, prévision

    // Barre latérale (bois sombre)
    readonly property color nav: sombre ? "#100e0b" : "#1f1b17"
    readonly property color navTexte: "#d9d0c4"
    readonly property color navActif: sombre ? "#2c241c" : "#3a2f25"
    readonly property color marque: "#c2410c"

    // Couleurs à sens fixe
    readonly property color chaleur: sombre ? "#f28b4c" : "#c2410c"
    readonly property color chaleurTrait: sombre ? "#f28b4c" : "#d9541e"
    readonly property color eau: sombre ? "#78a9f2" : "#2563c9"
    readonly property color bois: sombre ? "#cf9f6b" : "#8a5a2b"
    readonly property color meca: sombre ? "#a3aebb" : "#46505c"
    readonly property color memoire: sombre ? "#c6a1e3" : "#7a3fa0"
    readonly property color mesure: eau
    readonly property color prevision: encre
    readonly property color succes: sombre ? "#6fcf97" : "#1f7a4a"
    readonly property color alerte: sombre ? "#f2a65a" : "#b45309"
    readonly property color erreur: sombre ? "#ff8a80" : "#b3261e"

    // Qt ignore linkColor en RichText : la couleur des liens est écrite dans le HTML, selon le thème
    function liens(html) { return String(html === undefined || html === null ? "" : html).replace(/<a href/g, "<a style='color:" + eau + "' href") }
    function domaine(d) {
        switch (d) {
        case "chaleur": return chaleur
        case "eau": return eau
        case "bois": return bois
        case "meca": return meca
        case "memoire": return memoire
        }
        return texte2
    }
    function paletteDomaine(d) { return d === "meca" ? "meca" : d }

    // Statuts : toujours une pastille avec son sigle, jamais une couleur seule
    function statut(s) {
        switch (s) {
        case "LIT": return sombre ? "#86b6ee" : "#1d5fa8"
        case "DER": return sombre ? "#c6a1e3" : "#7a3fa0"
        case "CAL": return sombre ? "#6fcf97" : "#1f7a4a"
        case "PROP": return sombre ? "#f2a65a" : "#b45309"
        case "HYP": return sombre ? "#a9b3bb" : "#5b6670"
        case "MES": return sombre ? "#cfa78f" : "#6d4c41"
        }
        return texte2
    }
    readonly property var sensStatuts: ({
        "LIT": "valeur de la littérature",
        "DER": "dérivée d'autres valeurs",
        "CAL": "calibrée sur les essais",
        "PROP": "proposition du modèle (hors références)",
        "HYP": "hypothèse",
        "MES": "mesurée"
    })

    // Couleurs des 10 stations (domaine de chacune)
    readonly property var domainesStations: ["bois", "chaleur", "eau", "bois", "bois", "bois", "meca", "meca", "meca", "meca"]
    function couleurStation(i) { return domaine(domainesStations[Math.max(0, Math.min(9, i))]) }

    // Typographie
    readonly property string police: "Inter"
    readonly property string policeTitre: "Inter Display"
    readonly property string policeMono: "JetBrains Mono"
    function px(n) { return Math.round(n * echelle) }
    readonly property int tailleTexte: px(14)
    readonly property int taillePetit: px(12.5)
    readonly property int tailleSurtitre: px(11.5)
    readonly property int tailleSousTitre: px(17)
    readonly property int tailleTitre: px(30)
    readonly property int tailleGrand: px(40)

    // Espaces et rayons
    readonly property int rayon: 14
    readonly property int rayonPetit: 8
    readonly property int marge: 44
    readonly property int espace: 20
    readonly property int duree: 200
}
