import QtQuick
import Densif

// Pastille d'un statut (LIT, DER, CAL, PROP, HYP, MES), avec son sigle et une infobulle.
Rectangle {
    id: s
    property string statut: "LIT"
    property string texte: ""
    readonly property color teinte: Theme.statut(statut)
    implicitWidth: rang.implicitWidth + 16
    implicitHeight: Theme.px(22)
    radius: height / 2
    color: "transparent"
    border.color: teinte
    border.width: 1.2
    Row {
        id: rang
        anchors.centerIn: parent
        spacing: 5
        Rectangle { width: 5; height: 5; radius: 2.5; color: s.teinte; anchors.verticalCenter: parent.verticalCenter }
        Text {
            text: s.statut + (s.texte ? " · " + s.texte : "")
            color: s.teinte
            font.family: Theme.police
            font.pixelSize: Theme.px(11.5)
            font.weight: Font.DemiBold
            font.letterSpacing: 0.4
        }
    }
    HoverHandler { id: survol }
    Bulle { visible: survol.hovered; text: s.statut + " : " + (Theme.sensStatuts[s.statut] || "") }
}
