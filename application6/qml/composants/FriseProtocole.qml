import QtQuick
import Densif

// La frise du protocole : une case par phase, de largeur proportionnelle à sa durée (avec un minimum lisible),
// et le paramètre qui la pilote (vitesse, taux, durée, force).
Item {
    id: f
    property var phases: []
    property real tCurseur: NaN
    implicitHeight: 64
    readonly property real total: phases.reduce((a, p) => a + Math.max(p.duree, 0), 0)
    readonly property real minLargeur: 54
    // largeurs : proportionnelles à la racine de la durée, pour que les phases brèves restent visibles
    readonly property var poids: phases.map(p => Math.sqrt(Math.max(p.duree, 0.1)))
    readonly property real sommePoids: poids.reduce((a, b) => a + b, 0)
    function couleur(type) {
        switch (type) {
        case 0: return Theme.texte3      // pose
        case 1: return Theme.chaleur     // charge
        case 2: return Theme.bois        // maintien
        case 3: return Theme.eau         // remontée
        case 4: return Theme.memoire     // force
        case 5: return Theme.meca        // sortie
        }
        return Theme.texte3
    }
    function detail(p) {
        if (p.type === 1) return Donnees.nombre(p.vitesse, 0) + " mm/min → " + Donnees.nombre(p.taux * 100, 0) + " %"
        if (p.type === 3) return Donnees.nombre(p.vitesse, 0) + " mm/min"
        if (p.type === 4) return Donnees.nombre(p.force, 0) + " N"
        return f.duree(p.duree)
    }
    function duree(s) { return s >= 120 ? Donnees.nombre(s / 60, 1) + " min" : Donnees.nombre(s, s < 10 ? 1 : 0) + " s" }
    Row {
        id: rangee
        width: parent.width
        spacing: 3
        Repeater {
            model: f.phases
            Rectangle {
                id: c
                required property var modelData
                required property int index
                width: Math.max(f.minLargeur, (f.width - 3 * (f.phases.length - 1) - f.minLargeur * f.phases.length) * f.poids[index] / Math.max(f.sommePoids, 1e-9) + f.minLargeur)
                height: f.height
                radius: 8
                color: Qt.rgba(f.couleur(modelData.type).r, f.couleur(modelData.type).g, f.couleur(modelData.type).b, 0.14)
                border.color: f.couleur(modelData.type)
                border.width: 1
                clip: true
                Column {
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 8; rightMargin: 6 }
                    spacing: 2
                    Text {
                        width: parent.width
                        text: c.modelData.nom
                        elide: Text.ElideRight
                        color: Theme.texte
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                        font.weight: Font.DemiBold
                    }
                    Text {
                        width: parent.width
                        text: f.detail(c.modelData)
                        elide: Text.ElideRight
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.px(11)
                    }
                }
                Rectangle {
                    visible: !isNaN(f.tCurseur) && f.tCurseur >= c.modelData.debut && f.tCurseur <= c.modelData.fin
                    x: (f.tCurseur - c.modelData.debut) / Math.max(c.modelData.duree, 1e-9) * (c.width - 2)
                    width: 2; height: parent.height
                    color: Theme.encre
                }
            }
        }
    }
}
