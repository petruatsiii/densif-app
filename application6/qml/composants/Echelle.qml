import QtQuick
import Densif

// Barre de couleurs d'une échelle, avec ses bornes.
Column {
    id: e
    property string palette: "chaleur"
    property real vMin: 0
    property real vMax: 1
    property bool centre: false
    property string unite: ""
    property int decimales: 0
    property string gauche: ""
    property string droite: ""
    spacing: 4
    width: 220
    Row {
        width: parent.width
        height: 10
        Repeater {
            model: 40
            Rectangle {
                required property int index
                width: e.width / 40
                height: 10
                color: Donnees.couleurEchelle(e.palette, index / 39, Theme.sombre)
            }
        }
    }
    Item {
        width: parent.width
        height: t1.implicitHeight
        Text { id: t1; text: e.gauche || (Donnees.nombre(e.centre ? -Math.max(Math.abs(e.vMin), Math.abs(e.vMax)) : e.vMin, e.decimales) + " " + e.unite); color: Theme.texte3; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
        Text { anchors.right: parent.right; text: e.droite || (Donnees.nombre(e.centre ? Math.max(Math.abs(e.vMin), Math.abs(e.vMax)) : e.vMax, e.decimales) + " " + e.unite); color: Theme.texte3; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
    }
}
