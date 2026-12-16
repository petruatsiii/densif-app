import QtQuick
import QtQuick.Controls.Basic
import Densif

// Bouton : « plein » (encre), « contour » (bordure) ou « lien » (texte seul).
Button {
    id: b
    property string genre: "contour"
    property string icone: ""
    property bool iconeApres: false
    property string aide: ""
    padding: genre === "lien" ? 2 : 10
    leftPadding: genre === "lien" ? 2 : 18
    rightPadding: genre === "lien" ? 2 : 18
    font.family: Theme.police
    font.pixelSize: Theme.tailleTexte
    font.weight: Font.DemiBold
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    readonly property color couleurTexte: genre === "plein" ? Theme.inverse : genre === "lien" ? Theme.texte : Theme.texte
    contentItem: Row {
        spacing: 8
        layoutDirection: b.iconeApres ? Qt.RightToLeft : Qt.LeftToRight
        Icone {
            visible: b.icone !== ""
            nom: b.icone || "info"
            taille: Theme.px(16)
            couleur: b.couleurTexte
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: b.text
            color: b.enabled ? b.couleurTexte : Theme.texte3
            font: b.font
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    background: Rectangle {
        visible: b.genre !== "lien"
        radius: Theme.rayonPetit
        color: b.genre === "plein" ? (b.down ? Qt.darker(Theme.encre, 1.2) : Theme.encre)
                                   : (b.down ? Theme.survol : b.hovered ? Theme.surface2 : Theme.surface)
        border.color: b.visualFocus ? Theme.eau : (b.genre === "plein" ? Theme.encre : Theme.bordureForte)
        border.width: b.visualFocus ? 2 : 1
        opacity: b.enabled ? 1 : 0.5
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    Bulle { visible: b.aide !== "" && b.hovered; text: b.aide }
}
