import QtQuick
import QtQuick.Layouts
import Densif

// Sources : chaque objet du modèle, sa station, sa source et son statut (LIT, DER, CAL, PROP, HYP, MES).
// Filtre par statut ; liste « à vérifier » en tête, telle que l'a écrite la documentation du modèle.
Column {
    id: p
    spacing: 18
    readonly property var statuts: ["Tous", "LIT", "DER", "CAL", "PROP", "HYP", "MES"]
    property int choix: 0
    readonly property var lignes: Donnees.sources.filter(l => choix === 0
        || (l.statuts || [l.statut]).some(s => String(s).indexOf(statuts[choix]) === 0))

    Cadre {
        visible: Donnees.aVerifier.length > 0
        width: p.width
        color: Theme.survol
        Column {
            width: parent.width
            spacing: 10
            Row {
                spacing: 8
                Icone { nom: "attention"; couleur: Theme.chaleur; taille: 18 }
                Surtitre { text: "À vérifier avant de citer" }
            }
            Repeater {
                model: Donnees.aVerifier
                Texte {
                    required property var modelData
                    width: parent.width
                    text: "• " + modelData
                }
            }
        }
    }
    RowLayout {
        width: p.width
        Segmente {
            options: p.statuts
            courant: p.choix
            onChoisi: (i) => p.choix = i
        }
        Item { Layout.fillWidth: true }
        Texte { secondaire: true; petit: true; text: p.lignes.length + " / " + Donnees.sources.length + " lignes" }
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
                    height: rangee.implicitHeight + 22
                    color: index % 2 ? Theme.survol : "transparent"
                    radius: Theme.rayon
                    RowLayout {
                        id: rangee
                        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 20; rightMargin: 20 }
                        spacing: 16
                        Text {
                            Layout.preferredWidth: 46
                            text: modelData.station !== "" ? "St. " + modelData.station : ""
                            color: Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                        }
                        Texte {
                            Layout.preferredWidth: (p.width - 260) * 0.45
                            text: modelData.objet
                        }
                        Texte {
                            Layout.fillWidth: true
                            secondaire: true
                            text: Theme.liens(modelData.source) + (modelData.pourquoi ? "<br/><i>" + modelData.pourquoi + "</i>" : "")
                                  + (modelData.lecture && modelData.lecture !== "—" ? "<br/>Lecture : " + modelData.lecture : "")
                        }
                        Flow {
                            Layout.preferredWidth: 120
                            spacing: 4
                            Repeater {
                                model: modelData.statuts && modelData.statuts.length ? modelData.statuts : [modelData.statut]
                                Statut { required property var modelData; statut: String(modelData).split(" ")[0] }
                            }
                        }
                    }
                }
            }
        }
    }
}
