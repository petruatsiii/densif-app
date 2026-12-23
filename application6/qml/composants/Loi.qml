import QtQuick
import QtQuick.Controls.Basic
import Densif

// Une loi : titre, statuts, puis (dépliée) l'équation, le sens de chaque terme, leurs statuts et sources.
// Repliée par défaut au niveau « Comprendre », dépliée au niveau « Approfondir ».
Column {
    id: l
    property var loi: ({})
    property bool ouverte: Etat.niveau >= 2
    readonly property bool proposition: (loi.statuts || []).indexOf("PROP") >= 0
    spacing: 0
    AbstractButton {
        id: tete
        width: l.width
        height: Math.max(titre.implicitHeight, 26) + 26
        focusPolicy: Qt.StrongFocus
        hoverEnabled: true
        Accessible.name: (l.ouverte ? "Replier " : "Déplier ") + (l.loi.titre || "")
        onClicked: l.ouverte = !l.ouverte
        background: Rectangle {
            color: tete.hovered ? Theme.surface2 : "transparent"
            radius: 6
            border.color: tete.visualFocus ? Theme.eau : "transparent"
        }
        contentItem: Item {
            Icone {
                nom: l.ouverte ? "chevron_bas" : "chevron_droite"
                taille: 16
                couleur: Theme.texte2
                x: 4
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                id: titre
                x: 30
                width: parent.width - 30 - pastilles.width - 16
                anchors.verticalCenter: parent.verticalCenter
                text: "<b>" + (l.loi.titre || "") + "</b>" + (l.loi.intro ? "<font color='" + Theme.texte2 + "'>" + l.loi.intro.replace(/^([,:\s]+)?/, " · ").replace(/[:\s]+$/, "") + "</font>" : "")
                textFormat: Text.RichText
                wrapMode: Text.WordWrap
                color: Theme.texte
                font.family: Theme.police
                font.pixelSize: Theme.px(15)
            }
            Row {
                id: pastilles
                anchors.right: parent.right
                anchors.rightMargin: 4
                anchors.verticalCenter: parent.verticalCenter
                spacing: 4
                Repeater { model: l.loi.statuts || []; Statut { required property string modelData; statut: modelData } }
            }
        }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }
    Column {
        visible: l.ouverte
        width: l.width
        leftPadding: 30
        topPadding: 6
        bottomPadding: 16
        spacing: 14
        Rectangle {
            visible: l.proposition
            width: l.width - 30
            height: avert.implicitHeight + 20
            radius: Theme.rayonPetit
            color: "transparent"
            border.color: Theme.statut("PROP")
            Texte {
                id: avert
                x: 12; y: 10
                width: parent.width - 24
                petit: true
                text: "<b><font color='" + Theme.statut("PROP") + "'>Proposition du modèle.</font></b> Cette loi (ou un de ses termes) n'est pas tirée telle quelle de la littérature : c'est une hypothèse du modèle, inspirée des références citées, à confirmer par les essais indiqués dans les pages « Limites connues » et « Sources »."
            }
        }
        Repeater {
            model: l.loi.blocs || []
            // Loader par URL : BlocDocument contient lui-même des Loi (pas de dépendance cyclique de types)
            Loader {
                required property var modelData
                width: l.width - 30
                Component.onCompleted: setSource("BlocDocument.qml", { bloc: modelData, largeur: l.width - 30 })
            }
        }
    }
    Rectangle { width: l.width; height: 1; color: Theme.bordure }
}
