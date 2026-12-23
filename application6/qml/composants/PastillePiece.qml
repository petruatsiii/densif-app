import QtQuick
import QtQuick.Controls.Basic
import Densif

// La pièce active, toujours visible : ses conditions, son code, son état de calcul. Un clic ouvre la liste des essais.
AbstractButton {
    id: p
    readonly property var e: Etat.essai
    property bool compacte: false   // fenêtre étroite : la pastille verte suffit à dire « calculée »
    implicitWidth: rang.implicitWidth + 30
    implicitHeight: Theme.px(42)
    focusPolicy: Qt.StrongFocus
    Accessible.name: "Pièce active : " + (e.etiquette || "")
    hoverEnabled: true
    onClicked: choix.open()
    background: Rectangle {
        radius: height / 2
        color: p.hovered ? Theme.surface2 : Theme.surface
        border.color: p.visualFocus ? Theme.eau : Theme.bordureForte
        border.width: p.visualFocus ? 2 : 1
    }
    contentItem: Row {
        id: rang
        spacing: 10
        leftPadding: 8
        Rectangle {
            width: Theme.px(28); height: width; radius: width / 2
            color: Theme.eau
            anchors.verticalCenter: parent.verticalCenter
            Text { anchors.centerIn: parent; text: p.e.H || "?"; color: "white"; font.family: Theme.police; font.pixelSize: Theme.px(11.5); font.weight: Font.Bold }
        }
        Text {
            text: (p.e.etiquetteCourte || "") + "  <font color='" + Theme.texte2 + "'>(" + Etat.code + ")</font>"
            textFormat: Text.StyledText
            color: Theme.texte
            font.family: Theme.police
            font.pixelSize: Theme.tailleTexte
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
        Icone { nom: "chevron_bas"; taille: 16; couleur: Theme.texte2; anchors.verticalCenter: parent.verticalCenter }
        Row {
            spacing: 6
            anchors.verticalCenter: parent.verticalCenter
            Rectangle {
                width: 8; height: 8; radius: 4
                color: Etat.piece.enCours ? Theme.alerte : Etat.piece.erreur ? Theme.erreur : Theme.succes
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                visible: !p.compacte || Etat.piece.enCours || !!Etat.piece.erreur
                text: Etat.piece.enCours ? "calcul… " + Math.round(Etat.piece.avancement * 100) + " %"
                                         : Etat.piece.erreur ? "erreur" : "calculée"
                color: Etat.piece.enCours ? Theme.alerte : Etat.piece.erreur ? Theme.erreur : Theme.succes
                font.family: Theme.police
                font.pixelSize: Theme.tailleTexte
            }
        }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }

    Popup {
        id: choix
        y: p.height + 6
        width: 620
        height: 520
        padding: 0
        modal: false
        focus: true
        onOpened: { filtre.text = ""; filtre.forceActiveFocus() }
        background: Rectangle { color: Theme.surface; radius: Theme.rayon; border.color: Theme.bordureForte }
        Column {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10
            Text { text: "Choisir la pièce active"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleSousTitre; font.weight: Font.DemiBold }
            Texte { width: parent.width; secondaire: true; petit: true; text: "Les pièces sont nommées par leurs conditions (humidité, plateaux, vitesse, maintien), le code entre parenthèses. Tous les écrans suivent la pièce choisie." }
            Rectangle {
                width: parent.width; height: 38; radius: Theme.rayonPetit
                color: Theme.surface2; border.color: Theme.bordure
                TextInput {
                    id: filtre
                    anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
                    verticalAlignment: TextInput.AlignVCenter
                    color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte
                    selectByMouse: true
                    Keys.onDownPressed: liste.forceActiveFocus()
                    Text { visible: !filtre.text; text: "Filtrer : H2, 170 °C, D8a…"; color: Theme.texte3; font: filtre.font; anchors.verticalCenter: parent.verticalCenter }
                }
            }
            ListView {
                id: liste
                width: parent.width
                height: parent.height - y
                clip: true
                keyNavigationEnabled: true
                model: Donnees.essais.filter(x => {
                    const f = Recherche.normaliser(filtre.text)
                    return !f || f.split(/\s+/).every(m => Recherche.normaliser(x.etiquette + " " + x.code + " phase " + x.phase).indexOf(m) >= 0)
                })
                section.property: "phase"
                section.delegate: Surtitre { required property string section; text: "Phase " + section; topPadding: 10; bottomPadding: 4 }
                delegate: AbstractButton {
                    id: d
                    required property var modelData
                    required property int index
                    width: liste.width
                    height: 40
                    hoverEnabled: true
                    onClicked: { Etat.choisirPiece(modelData.code); choix.close() }
                    Keys.onReturnPressed: clicked()
                    background: Rectangle {
                        radius: 6
                        color: d.modelData.code === Etat.code ? Theme.survol : (d.hovered || d.ListView.isCurrentItem && liste.activeFocus) ? Theme.surface2 : "transparent"
                    }
                    contentItem: Row {
                        spacing: 10
                        leftPadding: 8
                        Rectangle {
                            width: 26; height: 26; radius: 13; color: d.modelData.utilisable ? Theme.eau : Theme.texte3
                            anchors.verticalCenter: parent.verticalCenter
                            Text { anchors.centerIn: parent; text: d.modelData.H; color: "white"; font.pixelSize: 11; font.bold: true; font.family: Theme.police }
                        }
                        Text {
                            text: d.modelData.etiquette + "  <font color='" + Theme.texte2 + "'>(" + d.modelData.code + ")</font>"
                            textFormat: Text.StyledText
                            color: d.modelData.utilisable ? Theme.texte : Theme.texte2
                            font.family: Theme.police; font.pixelSize: Theme.tailleTexte
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            visible: !d.modelData.utilisable || d.modelData.exclu.length > 0
                            text: d.modelData.exclu.length ? "exclue : " + d.modelData.exclu.join(", ") : "non utilisable"
                            color: Theme.alerte
                            font.family: Theme.police; font.pixelSize: Theme.taillePetit
                            elide: Text.ElideRight
                            width: 180
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }
                }
            }
        }
    }
}
