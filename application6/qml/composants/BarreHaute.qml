import QtQuick
import QtQuick.Controls.Basic
import Densif

// Barre du haut : nom et version, pièce active (pastille), recherche, niveaux de lecture, thème.
Rectangle {
    id: h
    signal rechercher()
    signal retour()
    property bool retourPossible: false
    implicitHeight: 72
    color: Theme.surface
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.bordure }

    Row {
        anchors.verticalCenter: parent.verticalCenter
        x: 28
        spacing: 18
        Bouton {
            visible: h.retourPossible
            genre: "contour"
            icone: "fleche_gauche"
            text: ""
            leftPadding: 10; rightPadding: 10
            aide: "Revenir (Alt+←)"
            anchors.verticalCenter: parent.verticalCenter
            onClicked: h.retour()
        }
        Row {
            spacing: 6
            anchors.verticalCenter: parent.verticalCenter
            Text { text: "densif"; color: Theme.texte; font.family: Theme.policeTitre; font.pixelSize: Theme.px(20); font.weight: Font.DemiBold }
            Text { text: "v" + Donnees.versionModele.split(".").slice(0, 2).join("."); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.px(17); anchors.baseline: parent.children[0].baseline }
        }
        PastillePiece { anchors.verticalCenter: parent.verticalCenter }
    }
    Row {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        anchors.rightMargin: 24
        spacing: 12
        AbstractButton {
            id: champ
            width: Theme.px(250)
            height: Theme.px(40)
            focusPolicy: Qt.StrongFocus
            Accessible.name: "Rechercher"
            onClicked: h.rechercher()
            background: Rectangle {
                radius: Theme.rayonPetit
                color: Theme.surface2
                border.color: champ.visualFocus ? Theme.eau : Theme.bordure
                border.width: champ.visualFocus ? 2 : 1
            }
            contentItem: Item {
                Icone { nom: "recherche"; taille: 16; couleur: Theme.texte2; x: 12; anchors.verticalCenter: parent.verticalCenter }
                Text { x: 38; text: "Rechercher…"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; anchors.verticalCenter: parent.verticalCenter }
                Rectangle {
                    anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                    width: k.implicitWidth + 12; height: 22; radius: 5
                    color: "transparent"; border.color: Theme.bordureForte
                    Text { id: k; anchors.centerIn: parent; text: "Ctrl K"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: 12 }
                }
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
        Segmente {
            options: ["Découvrir", "Comprendre", "Approfondir"]
            courant: Etat.niveau
            onChoisi: (i) => Etat.setNiveau(i)
        }
        Bouton {
            icone: Theme.sombre ? "soleil" : "lune"
            text: ""
            leftPadding: 11; rightPadding: 11
            aide: Theme.sombre ? "Thème clair" : "Thème sombre"
            onClicked: Etat.setSombre(!Theme.sombre)
        }
    }
}
