import QtQuick
import QtQuick.Controls.Basic
import Densif

// Sélecteur à segments (niveaux de lecture, modes).
Rectangle {
    id: s
    property var options: []
    property int courant: 0
    signal choisi(int i)
    implicitWidth: rang.implicitWidth + 2
    implicitHeight: Theme.px(38)
    radius: Theme.rayonPetit
    color: Theme.surface
    border.color: Theme.bordureForte
    Row {
        id: rang
        x: 1; y: 1
        height: parent.height - 2
        Repeater {
            model: s.options
            AbstractButton {
                id: o
                required property int index
                required property var modelData
                height: rang.height
                width: Math.max(Theme.px(64), libelle.implicitWidth + 28)
                focusPolicy: Qt.StrongFocus
                Accessible.name: modelData
                onClicked: { s.courant = index; s.choisi(index) }
                background: Rectangle {
                    radius: Theme.rayonPetit - 1
                    color: o.index === s.courant ? Theme.encre : o.hovered ? Theme.survol : "transparent"
                    border.color: o.visualFocus ? Theme.eau : "transparent"
                    border.width: 2
                }
                contentItem: Text {
                    id: libelle
                    text: o.modelData
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: o.index === s.courant ? Theme.inverse : Theme.texte2
                    font.family: Theme.police
                    font.pixelSize: Theme.tailleTexte
                    font.weight: o.index === s.courant ? Font.DemiBold : Font.Medium
                }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
        }
    }
}
