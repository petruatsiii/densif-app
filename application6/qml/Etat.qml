pragma Singleton
import QtQuick
import QtCore
import Densif

// État partagé de l'application : pièce active (calculée dès l'ouverture), niveau de lecture, progression dans le
// parcours, préférences. Mémorisé entre deux sessions (QSettings).
QtObject {
    id: etat

    property string code: reglages.code
    readonly property var essai: Donnees.essaiInfo(code)
    property int niveau: reglages.niveau            // 0 Découvrir, 1 Comprendre, 2 Approfondir
    property var vues: []                           // stations vues
    property int derniereStation: reglages.derniereStation
    property bool verifierMisesAJour: reglages.verifierMisesAJour
    property int stationActive: -1                  // station allumée par le suivi du calcul

    // La pièce active, calculée avec l'état de chaque couche à chaque pas (pour les stations et l'intérieur)
    property Simu piece: Simu {
        code: etat.code
        instantanes: true
        delai: 0
    }

    // Le simulateur : conditions libres et protocole libre. Tant qu'il n'est pas utilisé, c'est la pièce active
    // qui est montrée (simulateur, intérieur, suivi du calcul).
    property bool libreActif: false
    property Simu libre: Simu {
        code: etat.code
        instantanes: true
        actif: etat.libreActif
        delai: 250
    }
    readonly property Simu simulation: libreActif ? libre : piece

    signal ouvrir(string ecran, var cle)

    function choisirPiece(c) {
        if (!c || c === code) return
        code = c
        reglages.code = c
    }
    function marquerVue(i) {
        if (vues.indexOf(i) < 0) {
            const v = vues.slice()
            v.push(i)
            v.sort((a, b) => a - b)
            vues = v
            reglages.vues = JSON.stringify(v)
        }
        derniereStation = i
        reglages.derniereStation = i
    }
    function oublierProgression() {
        vues = []
        reglages.vues = "[]"
        derniereStation = 0
        reglages.derniereStation = 0
    }
    function setNiveau(n) { niveau = n; reglages.niveau = n }
    function setVerifier(v) { verifierMisesAJour = v; reglages.verifierMisesAJour = v }

    property Settings reglages: Settings {
        category: "interface"
        property string code: "D8a.2"
        property int niveau: 1
        property string vues: "[]"
        property int derniereStation: 0
        property bool sombre: false
        property real echelle: 1.0
        property bool verifierMisesAJour: false
    }

    Component.onCompleted: {
        try { vues = JSON.parse(reglages.vues) } catch (e) { vues = [] }
        if (!Donnees.essaiInfo(reglages.code).code) reglages.code = "D8a.2"
        Theme.sombre = reglages.sombre
        Theme.echelle = reglages.echelle
    }
    function setSombre(s) { Theme.sombre = s; reglages.sombre = s }
    function setEchelle(e) {
        const v = Math.max(0.9, Math.min(1.3, Math.round(e * 20) / 20))
        Theme.echelle = v
        reglages.echelle = v
    }
}
