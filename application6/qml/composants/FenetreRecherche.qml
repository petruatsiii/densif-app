import QtQuick
import QtQuick.Controls.Basic
import Densif

// Recherche globale (Ctrl+K) : une grandeur, une constante, une station, un symbole, une source, un essai.
Item {
    id: r
    visible: false
    function ouvrir() { visible = true; champ.text = ""; champ.forceActiveFocus() }
    function fermer() { visible = false }
    property var resultats: Recherche.chercher(champ.text, 30)
    property int choisi: 0
    onResultatsChanged: choisi = 0
    function aller(i) {
        const x = resultats[i]
        if (!x) return
        fermer()
        if (x.type === "essai") Etat.choisirPiece(x.cle)
        Etat.ouvrir(x.ecran, x.cle)
    }
    Rectangle { anchors.fill: parent; color: "#000"; opacity: 0.35 }
    MouseArea { anchors.fill: parent; onClicked: r.fermer() }
    Rectangle {
        width: Math.min(720, parent.width - 80)
        height: Math.min(560, 90 + liste.contentHeight)
        anchors.horizontalCenter: parent.horizontalCenter
        y: 90
        radius: Theme.rayon
        color: Theme.surface
        border.color: Theme.bordureForte
        MouseArea { anchors.fill: parent }
        Column {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10
            Rectangle {
                width: parent.width; height: 46; radius: Theme.rayonPetit
                color: Theme.surface2; border.color: Theme.bordure
                Icone { nom: "recherche"; taille: 18; couleur: Theme.texte2; x: 14; anchors.verticalCenter: parent.verticalCenter }
                TextInput {
                    id: champ
                    anchors.fill: parent; anchors.leftMargin: 44; anchors.rightMargin: 12
                    verticalAlignment: TextInput.AlignVCenter
                    color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleSousTitre
                    selectByMouse: true
                    Keys.onEscapePressed: r.fermer()
                    Keys.onDownPressed: { r.choisi = Math.min(r.choisi + 1, r.resultats.length - 1); liste.positionViewAtIndex(r.choisi, ListView.Contain) }
                    Keys.onUpPressed: { r.choisi = Math.max(r.choisi - 1, 0); liste.positionViewAtIndex(r.choisi, ListView.Contain) }
                    Keys.onReturnPressed: r.aller(r.choisi)
                    Keys.onEnterPressed: r.aller(r.choisi)
                    Text { visible: !champ.text; text: "Tg, seuil de la paroi, station 6, glossaire, D8a.2…"; color: Theme.texte3; font: champ.font; anchors.verticalCenter: parent.verticalCenter }
                }
            }
            ListView {
                id: liste
                width: parent.width
                height: parent.height - y
                clip: true
                model: r.resultats
                delegate: AbstractButton {
                    id: d
                    required property var modelData
                    required property int index
                    width: liste.width
                    height: 52
                    hoverEnabled: true
                    onClicked: r.aller(index)
                    background: Rectangle { radius: 8; color: d.index === r.choisi || d.hovered ? Theme.survol : "transparent" }
                    contentItem: Row {
                        spacing: 12
                        leftPadding: 10
                        Rectangle {
                            width: 78; height: 22; radius: 11
                            color: "transparent"; border.color: Theme.bordureForte
                            anchors.verticalCenter: parent.verticalCenter
                            Text { anchors.centerIn: parent; text: d.modelData.type; color: Theme.texte2; font.family: Theme.police; font.pixelSize: 12 }
                        }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            width: liste.width - 120
                            Text { width: parent.width; text: d.modelData.titre; textFormat: Text.StyledText; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; font.weight: Font.DemiBold; elide: Text.ElideRight }
                            Text { width: parent.width; text: d.modelData.detail; textFormat: Text.StyledText; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; elide: Text.ElideRight; visible: text !== "" }
                        }
                    }
                }
            }
        }
    }
}
