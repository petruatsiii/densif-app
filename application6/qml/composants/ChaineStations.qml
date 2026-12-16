import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Shapes
import Densif

// Les dix stations en chaîne ; 1 à 7 se répètent à chaque pas de temps, couche par couche.
Item {
    id: ch
    property int active: Etat.derniereStation
    property bool compacte: false
    signal choisie(int i)
    implicitHeight: compacte ? 60 : 300
    readonly property real pasX: width / 10
    readonly property real yCercle: compacte ? 26 : 120
    readonly property real r: compacte ? 16 : 34

    Rectangle {    // la boucle 1 → 7
        visible: !ch.compacte
        x: ch.pasX * 1 - 8
        width: ch.pasX * 7 + 16
        y: 18
        height: 266
        radius: Theme.rayon
        color: Theme.surface2
        border.color: Theme.bordure
        Surtitre { x: 22; y: 18; text: "À chaque pas de temps, couche par couche" }
    }
    Shape {
        visible: !ch.compacte
        anchors.fill: parent
        ShapePath {
            strokeColor: Theme.texte3
            strokeWidth: 1.4
            fillColor: "transparent"
            strokeStyle: ShapePath.DashLine
            dashPattern: [3, 4]
            startX: ch.pasX * 7.5; startY: ch.yCercle + ch.r + 44
            PathQuad { x: ch.pasX * 1.5; y: ch.yCercle + ch.r + 44; controlX: ch.pasX * 4.5; controlY: ch.yCercle + ch.r + 130 }
        }
        ShapePath {
            strokeColor: "transparent"
            fillColor: Theme.texte3
            startX: ch.pasX * 1.5; startY: ch.yCercle + ch.r + 34
            PathLine { x: ch.pasX * 1.5 - 6; y: ch.yCercle + ch.r + 46 }
            PathLine { x: ch.pasX * 1.5 + 6; y: ch.yCercle + ch.r + 46 }
        }
    }
    Text {
        visible: !ch.compacte
        x: ch.pasX * 6.5 - width / 2
        y: ch.yCercle - ch.r - 26
        text: "le cœur du calcul"
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
        font.weight: Font.Medium
    }
    Rectangle {   // trait qui relie les stations
        x: ch.pasX / 2
        width: ch.pasX * 9
        y: ch.yCercle
        height: 1.5
        color: Theme.bordureForte
    }
    Repeater {
        model: 10
        AbstractButton {
            id: st
            required property int index
            readonly property bool vue: Etat.vues.indexOf(index) >= 0
            readonly property bool enCours: index === ch.active || index === Etat.stationActive
            readonly property color teinte: Theme.couleurStation(index)
            x: ch.pasX * index
            width: ch.pasX
            height: ch.height
            focusPolicy: Qt.StrongFocus
            hoverEnabled: true
            Accessible.name: "Station " + index + " : " + nom.text
            onClicked: ch.choisie(index)
            Rectangle {
                visible: st.enCours
                width: 2 * ch.r + 12; height: width; radius: width / 2
                x: (st.width - width) / 2
                y: ch.yCercle - height / 2
                color: "transparent"
                border.color: st.teinte
                border.width: 2
                opacity: 0.35
            }
            Rectangle {
                width: 2 * ch.r; height: width; radius: ch.r
                x: (st.width - width) / 2
                y: ch.yCercle - ch.r
                color: st.vue || st.enCours ? st.teinte : Theme.surface
                border.color: st.visualFocus ? Theme.eau : st.teinte
                border.width: st.visualFocus ? 3 : 2.5
                scale: st.hovered ? 1.06 : 1
                Behavior on scale { NumberAnimation { duration: 120 } }
                Text {
                    anchors.centerIn: parent
                    text: st.index
                    color: st.vue || st.enCours ? "white" : st.teinte
                    font.family: Theme.police
                    font.pixelSize: ch.compacte ? Theme.px(13) : Theme.px(20)
                    font.weight: Font.DemiBold
                }
            }
            Text {
                id: nom
                visible: !ch.compacte
                width: st.width - 4
                x: 2
                y: ch.yCercle + ch.r + 12
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: (Donnees.stations[st.index] || {}).nom || ""
                color: Theme.texte
                font.family: Theme.police
                font.pixelSize: Theme.px(15)
                font.weight: st.enCours ? Font.DemiBold : Font.Medium
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
            Bulle { visible: ch.compacte && st.hovered; text: "Station " + st.index + " · " + ((Donnees.stations[st.index] || {}).nom || "") }
        }
    }
}
