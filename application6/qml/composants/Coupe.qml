import QtQuick
import Densif

// Coupe de la pièce dans son épaisseur : une bande par couche (couche 0 sur le plateau du bas), colorée par une
// grandeur du moteur, de hauteur égale à l'épaisseur actuelle de la couche. Les plateaux serrent la pièce.
Item {
    id: c
    property var valeurs: []          // une valeur par couche
    property var hauteurs: []         // épaisseurs actuelles (mm)
    property real e0: 20              // épaisseur initiale (mm) : échelle verticale
    property string palette: "chaleur"
    property real vMin: 0
    property real vMax: 1
    property bool centre: false
    property int choisie: -1
    property bool plateaux: true
    property bool plateauHautPose: true    // le plateau du haut touche la pièce
    signal coucheChoisie(int i)
    implicitWidth: 160
    implicitHeight: 300

    readonly property real hPlateau: plateaux ? 12 : 0
    readonly property real hUtile: height - 2 * hPlateau - 8
    readonly property real total: {
        let s = 0
        for (let i = 0; i < hauteurs.length; ++i) s += hauteurs[i]
        return s
    }
    function teinte(v) {
        let a = vMin, b = vMax
        if (centre) { const m = Math.max(Math.abs(a), Math.abs(b)); a = -m; b = m }
        return Donnees.couleurEchelle(palette, (v - a) / Math.max(b - a, 1e-12), Theme.sombre)
    }

    Rectangle {   // plateau du bas
        visible: c.plateaux
        x: 0; width: c.width
        y: c.height - c.hPlateau
        height: c.hPlateau
        radius: 4
        color: Theme.meca
    }
    Item {
        id: piece
        x: 10
        width: c.width - 20
        y: c.height - c.hPlateau - 4 - height
        height: c.hUtile * c.total / Math.max(c.e0, 1e-9)
        Behavior on height { enabled: false }
        Repeater {
            model: c.valeurs.length
            Rectangle {
                required property int index
                readonly property real bas: {
                    let s = 0
                    for (let i = 0; i < index; ++i) s += c.hauteurs[i]
                    return s
                }
                x: 0
                width: piece.width
                y: piece.height - (bas + c.hauteurs[index]) / Math.max(c.total, 1e-9) * piece.height
                height: Math.max(0.6, c.hauteurs[index] / Math.max(c.total, 1e-9) * piece.height + 0.4)
                color: c.teinte(c.valeurs[index])
                border.width: index === c.choisie ? 2 : 0
                border.color: Theme.encre
                MouseArea {
                    anchors.fill: parent
                    onClicked: c.coucheChoisie(parent.index)
                    cursorShape: Qt.PointingHandCursor
                }
            }
        }
    }
    Rectangle {   // plateau du haut
        visible: c.plateaux
        x: 0; width: c.width
        y: c.plateauHautPose ? piece.y - 4 - c.hPlateau : 0
        height: c.hPlateau
        radius: 4
        color: Theme.meca
    }
}
