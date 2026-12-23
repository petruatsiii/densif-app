import QtQuick
import QtQuick.Controls.Basic
import Densif

// Barre latérale fine, bois sombre : les grandes parties de l'application.
Rectangle {
    id: b
    property string courant: "accueil"
    signal choisi(string nom)
    color: Theme.nav
    // onze boutons : plus bas quand la fenêtre est petite, pour que « Réglages » ne couvre pas les autres
    readonly property real hauteurElement: Math.max(46, Math.min(62, (height - 176) / 11))
    readonly property bool serre: hauteurElement < 56
    readonly property var groupes: [
        [["accueil", "Accueil", "accueil"], ["decouvrir", "Découvrir", "decouvrir"], ["parcours", "Parcours", "parcours"]],
        [["simulateur", "Simulateur", "simulateur"], ["interieur", "Intérieur", "interieur"], ["donnees", "Données", "donnees"],
         ["constantes", "Constantes", "constantes"], ["validation", "Validation", "validation"]],
        [["outils", "Outils", "outils"], ["suivi", "Suivi", "suivi"]]
    ]
    Column {
        anchors.fill: parent
        anchors.topMargin: 16
        spacing: 4
        Rectangle {
            width: 48; height: 48; radius: 12
            color: Theme.marque
            anchors.horizontalCenter: parent.horizontalCenter
            Text { anchors.centerIn: parent; text: "d6"; color: "white"; font.family: Theme.policeTitre; font.pixelSize: 21; font.weight: Font.Bold }
        }
        Item { width: 1; height: 12 }
        Repeater {
            model: b.groupes
            Column {
                required property var modelData
                required property int index
                width: b.width
                spacing: 4
                Rectangle {
                    visible: index > 0
                    width: 44; height: 1; color: "#3b332b"
                    anchors.horizontalCenter: parent.horizontalCenter
                }
                Item { visible: index > 0; width: 1; height: 4 }
                Repeater {
                    model: modelData
                    ElementNav {
                        required property var modelData
                        nom: modelData[0]
                        libelle: modelData[1]
                        icone: modelData[2]
                        actif: b.courant === modelData[0]
                        onClicked: b.choisi(modelData[0])
                    }
                }
            }
        }
    }
    ElementNav {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 14
        nom: "reglages"; libelle: "Réglages"; icone: "reglages"
        actif: b.courant === "reglages"
        onClicked: b.choisi("reglages")
    }
    component ElementNav: AbstractButton {
        id: e
        property string nom
        property string libelle
        property string icone
        property bool actif: false
        width: 72
        height: b.hauteurElement
        x: (b.width - width) / 2
        focusPolicy: Qt.StrongFocus
        Accessible.name: libelle
        hoverEnabled: true
        background: Rectangle {
            radius: 10
            color: e.actif ? Theme.navActif : e.hovered ? "#2b241e" : "transparent"
            border.color: e.visualFocus ? "#78a9f2" : "transparent"
            border.width: 2
            Rectangle {
                visible: e.actif
                width: 3; height: 30; radius: 1.5
                color: Theme.marque
                x: -6
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        contentItem: Column {
            spacing: b.serre ? 2 : 4
            topPadding: b.serre ? 3 : 8
            Icone {
                nom: e.icone
                taille: 22
                couleur: e.actif ? "#ffffff" : Theme.navTexte
                anchors.horizontalCenter: parent.horizontalCenter
            }
            Text {
                text: e.libelle
                color: e.actif ? "#ffffff" : Theme.navTexte
                font.family: Theme.police
                font.pixelSize: 12
                font.weight: e.actif ? Font.DemiBold : Font.Medium
                anchors.horizontalCenter: parent.horizontalCenter
            }
        }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }
}
