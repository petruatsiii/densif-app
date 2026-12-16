import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Glossaire des symboles : filtre, sens, unité et stations où chaque symbole apparaît (liens vers la station).
Column {
    id: p
    spacing: 14
    property string filtre: ""
    readonly property var lignes: Donnees.glossaire.filter(g => !filtre
        || Recherche.normaliser(g.symbole + " " + g.sens).indexOf(Recherche.normaliser(filtre)) >= 0)
    TextField {
        width: Math.min(p.width, 420)
        placeholderText: "Filtrer les symboles (ex. Tg, humidité)…"
        font.family: Theme.police
        font.pixelSize: Theme.tailleTexte
        color: Theme.texte
        placeholderTextColor: Theme.texte3
        background: Rectangle { radius: Theme.rayonPetit; color: Theme.surface; border.color: Theme.bordure }
        onTextChanged: p.filtre = text
    }
    Cadre {
        width: p.width
        marge: 0
        Column {
            width: parent.width
            Repeater {
                model: p.lignes
                Rectangle {
                    required property var modelData
                    required property int index
                    width: parent.width
                    height: Math.max(44, rangee.implicitHeight + 18)
                    color: index % 2 ? Theme.survol : "transparent"
                    radius: Theme.rayon
                    RowLayout {
                        id: rangee
                        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 20; rightMargin: 20 }
                        spacing: 16
                        Text {
                            Layout.preferredWidth: 110
                            text: modelData.symbole
                            textFormat: Text.StyledText
                            color: Theme.texte
                            font.family: Theme.police
                            font.pixelSize: Theme.px(16)
                            font.weight: Font.DemiBold
                        }
                        Text {
                            Layout.fillWidth: true
                            text: modelData.sens
                            textFormat: Text.StyledText
                            wrapMode: Text.WordWrap
                            color: Theme.texte
                            font.family: Theme.police
                            font.pixelSize: Theme.tailleTexte
                        }
                        Text {
                            Layout.preferredWidth: 90
                            text: modelData.unite
                            textFormat: Text.StyledText
                            color: Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.tailleTexte
                        }
                        Row {
                            Layout.preferredWidth: 150
                            spacing: 6
                            Repeater {
                                model: modelData.stations || []
                                Bouton {
                                    required property var modelData
                                    genre: "contour"
                                    text: String(modelData)
                                    aide: "Ouvrir la station " + modelData
                                    implicitWidth: 34
                                    onClicked: Etat.ouvrir("section", "station" + modelData)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    Texte {
        visible: p.lignes.length === 0
        secondaire: true
        text: "Aucun symbole ne correspond à « " + p.filtre + " »."
    }
}
