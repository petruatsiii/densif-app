import QtQuick
import QtQuick.Controls.Basic
import Densif

// Un écran : une question en titre, une introduction, puis le contenu (qui défile).
Flickable {
    id: ecr
    property var cle: null
    property string chemin: ""        // fil d'Ariane (« Tester le modèle · Simulateur »)
    property string question: ""
    property string introduction: ""
    property alias entete: droiteEntete.data
    default property alias contenu: corps.data
    readonly property real largeurUtile: Math.min(width - 2 * Theme.marge, 1500)
    contentWidth: width
    contentHeight: colonne.implicitHeight + 2 * Theme.marge
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
    Keys.onUpPressed: flick(0, 800)
    Keys.onDownPressed: flick(0, -800)

    Column {
        id: colonne
        x: (ecr.width - ecr.largeurUtile) / 2
        y: Theme.marge - 8
        width: ecr.largeurUtile
        spacing: 22
        Item {
            width: parent.width
            height: Math.max(gauche.implicitHeight, droiteEntete.childrenRect.height)
            visible: ecr.question !== "" || ecr.chemin !== ""
            Column {
                id: gauche
                width: parent.width - droiteEntete.childrenRect.width - 24
                spacing: 10
                Text { visible: ecr.chemin !== ""; text: ecr.chemin; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.tailleTexte }
                Titre { width: parent.width; text: ecr.question; visible: text !== "" }
                Texte { width: Math.min(parent.width, 900); text: ecr.introduction; secondaire: true; visible: text !== ""; font.pixelSize: Theme.px(16) }
            }
            Item {
                id: droiteEntete
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                width: childrenRect.width
                height: childrenRect.height
            }
        }
        Column {
            id: corps
            width: parent.width
            spacing: 22
        }
    }
}
