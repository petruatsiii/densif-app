import QtQuick
import QtQuick.Controls.Basic
import Densif

// Barre du haut : nom et version, pièce active (pastille), recherche, niveaux de lecture, thème.
Rectangle {
    id: h
    signal rechercher()
    signal retour()
    property bool retourPossible: false
    readonly property bool etroite: width < Theme.px(1120)
    implicitHeight: 72
    color: Theme.surface
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.bordure }

    Row {
        id: gauche
        anchors.verticalCenter: parent.verticalCenter
        x: h.etroite ? 16 : 28
        spacing: h.etroite ? 12 : 18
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
            Text { visible: !h.etroite; text: "v" + Donnees.versionModele.split(".").slice(0, 2).join("."); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.px(17); anchors.baseline: parent.children[0].baseline }
        }
        PastillePiece { compacte: h.etroite; anchors.verticalCenter: parent.verticalCenter }
    }
    Row {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        anchors.rightMargin: 24
        spacing: 12
        AbstractButton {
            id: champ
            // se réduit à la loupe quand la fenêtre est étroite, sans jamais couvrir la pièce active
            readonly property real place: h.width - gauche.x - gauche.width - 20 - niveaux.width - theme.width - 2 * 12 - 24
            readonly property bool complet: place >= Theme.px(170)
            width: complet ? Math.min(place, Theme.px(250)) : Theme.px(40)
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
                Text { visible: champ.complet; x: 38; text: "Rechercher…"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; anchors.verticalCenter: parent.verticalCenter }
                Rectangle {
                    visible: champ.complet
                    anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                    width: k.implicitWidth + 12; height: 22; radius: 5
                    color: "transparent"; border.color: Theme.bordureForte
                    Text { id: k; anchors.centerIn: parent; text: "Ctrl K"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: 12 }
                }
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
        Segmente {
            id: niveaux
            options: ["Découvrir", "Comprendre", "Approfondir"]
            courant: Etat.niveau
            onChoisi: (i) => Etat.setNiveau(i)
        }
        Bouton {
            id: theme
            icone: Theme.sombre ? "soleil" : "lune"
            text: ""
            leftPadding: 11; rightPadding: 11
            aide: Theme.sombre ? "Thème clair" : "Thème sombre"
            onClicked: Etat.setSombre(!Theme.sombre)
        }
    }
}
