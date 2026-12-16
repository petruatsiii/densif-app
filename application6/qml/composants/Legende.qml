import QtQuick
import Densif

// Légende d'une courbe : un trait (plein ou pointillé) et son nom.
Row {
    property color couleur: Theme.encre
    property string texte: ""
    property bool pointille: false
    property bool point: false
    spacing: 7
    Item {
        width: 20; height: 12
        anchors.verticalCenter: parent.verticalCenter
        Rectangle { visible: !point && !pointille; width: 20; height: 2.5; radius: 1; color: couleur; anchors.verticalCenter: parent.verticalCenter }
        Row {
            visible: pointille
            spacing: 3
            anchors.verticalCenter: parent.verticalCenter
            Repeater { model: 4; Rectangle { width: 3; height: 2; color: couleur } }
        }
        Rectangle { visible: point; width: 10; height: 10; radius: 5; color: couleur; anchors.centerIn: parent }
    }
    Text {
        text: parent.texte
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
        textFormat: Text.StyledText
        anchors.verticalCenter: parent.verticalCenter
    }
}
