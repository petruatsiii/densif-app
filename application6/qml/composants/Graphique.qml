import QtQuick
import Densif

// Courbe (C++) avec un curseur vertical facultatif et une lecture au survol, posés par-dessus sans redessiner.
Item {
    id: g
    property alias series: courbe.series
    property alias bandes: courbe.bandes
    property alias marqueurs: courbe.marqueurs
    property alias lignesH: courbe.lignesH
    property alias titreX: courbe.titreX
    property alias titreY: courbe.titreY
    property alias xMin: courbe.xMin
    property alias xMax: courbe.xMax
    property alias yMin: courbe.yMin
    property alias yMax: courbe.yMax
    property alias xLog: courbe.xLog
    property alias yLog: courbe.yLog
    property alias courbe: courbe
    property real curseurX: NaN               // abscisse du curseur (NaN : pas de curseur)
    property bool lectureSurvol: true
    property var formatLecture: null          // function(x) → texte
    signal clic(real x)
    implicitHeight: 260

    Courbe {
        id: courbe
        anchors.fill: parent
        couleurTexte: Theme.texte2
        couleurGrille: Theme.bordure
        couleurFond: Theme.surface
        police.family: Theme.police
        police.pixelSize: Theme.px(12)
    }
    Rectangle {
        id: trait
        visible: !isNaN(g.curseurX) && x >= courbe.zone.x - 1 && x <= courbe.zone.x + courbe.zone.width + 1
        x: isNaN(g.curseurX) ? 0 : courbe.pixelX(g.curseurX) - width / 2 + 0 * courbe.x0 * courbe.x1
        y: courbe.zone.y
        width: 2
        height: courbe.zone.height
        color: Theme.encre
        opacity: 0.55
    }
    Rectangle {
        id: survolTrait
        visible: zoneSouris.containsMouse && g.lectureSurvol
        x: zoneSouris.x + zoneSouris.mouseX
        y: courbe.zone.y
        width: 1
        height: courbe.zone.height
        color: Theme.texte3
    }
    Rectangle {
        visible: survolTrait.visible && g.formatLecture !== null
        x: Math.min(zoneSouris.x + zoneSouris.mouseX + 10, g.width - width - 4)
        y: courbe.zone.y + 4
        width: lecture.implicitWidth + 14
        height: lecture.implicitHeight + 8
        radius: 6
        color: Theme.encre
        Text {
            id: lecture
            anchors.centerIn: parent
            text: g.formatLecture ? g.formatLecture(courbe.valeurX(zoneSouris.x + zoneSouris.mouseX)) : ""
            color: Theme.inverse
            font.family: Theme.police
            font.pixelSize: Theme.taillePetit
            textFormat: Text.StyledText
        }
    }
    MouseArea {
        id: zoneSouris
        x: courbe.zone.x
        y: courbe.zone.y
        width: courbe.zone.width
        height: courbe.zone.height
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        onPressed: (m) => g.clic(courbe.valeurX(x + m.x))
        onPositionChanged: (m) => { if (pressed) g.clic(courbe.valeurX(x + m.x)) }
    }
}
