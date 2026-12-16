import QtQuick
import QtQuick.Controls.Basic
import Densif

// Curseur de temps sur les instantanés d'une simulation, avec lecture animée et les phases de l'essai.
Item {
    id: c
    property Simu piece
    property int indice: 0
    signal indiceChoisi(int i)
    readonly property int n: piece && piece.pret ? piece.nInstantanes : 0
    readonly property var etat: piece && piece.pret ? piece.instantane(indice) : ({})
    readonly property var temps: piece && piece.pret ? piece.temps : []
    implicitHeight: 64

    Timer {
        id: lecture
        interval: 40
        repeat: true
        onTriggered: {
            const pas = Math.max(1, Math.round(c.n / 240))
            if (c.indice + pas >= c.n - 1) { c.indiceChoisi(c.n - 1); stop() }
            else c.indiceChoisi(c.indice + pas)
        }
    }
    Bouton {
        id: jouer
        width: 40; height: 40
        leftPadding: 0; rightPadding: 0
        genre: "plein"
        icone: lecture.running ? "pause" : "lecture"
        text: ""
        aide: lecture.running ? "Pause" : "Lecture"
        background: Rectangle { radius: 20; color: Theme.encre }
        onClicked: {
            if (lecture.running) lecture.stop()
            else { if (c.indice >= c.n - 1) c.indiceChoisi(0); lecture.start() }
        }
    }
    Slider {
        id: s
        x: 52
        width: c.width - 52 - etiquette.width - 16
        y: 2
        from: 0
        to: Math.max(1, c.n - 1)
        stepSize: 1
        value: c.indice
        focusPolicy: Qt.StrongFocus
        Accessible.name: "Temps"
        onMoved: c.indiceChoisi(Math.round(value))
        background: Rectangle {
            x: s.leftPadding
            y: s.topPadding + s.availableHeight / 2 - 2
            width: s.availableWidth
            height: 4
            radius: 2
            color: Theme.bordure
            Rectangle { width: s.visualPosition * parent.width; height: 4; radius: 2; color: Theme.encre }
        }
        handle: Rectangle {
            x: s.leftPadding + s.visualPosition * (s.availableWidth - width)
            y: s.topPadding + s.availableHeight / 2 - height / 2
            width: 20; height: 20; radius: 10
            color: Theme.surface
            border.color: s.visualFocus ? Theme.eau : Theme.encre
            border.width: s.visualFocus ? 3 : 2
        }
    }
    Repeater {   // phases sous le curseur
        model: c.piece && c.piece.pret ? c.piece.phases : []
        Text {
            required property var modelData
            readonly property int i0: c.piece.indiceTemps(modelData.debut)
            x: s.x + s.leftPadding + i0 / Math.max(1, c.n - 1) * s.availableWidth
            y: 38
            readonly property int i1: c.piece.indiceTemps(modelData.fin)
            // nom affiché seulement s'il tient dans la largeur de la phase (les phases brèves restent muettes)
            visible: (i1 - i0) / Math.max(1, c.n - 1) * s.availableWidth >= implicitWidth + 6 && x < s.x + s.width - 30
            text: modelData.nom
            color: Theme.texte2
            font.family: Theme.police
            font.pixelSize: Theme.taillePetit
        }
    }
    Text {
        id: etiquette
        anchors.right: parent.right
        y: 10
        text: "<b>t = " + Donnees.nombre(c.etat.t, c.etat.t < 100 ? 1 : 0) + " s</b> · " + (c.etat.nomSegment || "")
        textFormat: Text.StyledText
        color: Theme.texte
        font.family: Theme.police
        font.pixelSize: Theme.tailleTexte
        font.features: { "tnum": 1 }
        width: 190
        horizontalAlignment: Text.AlignRight
    }
}
