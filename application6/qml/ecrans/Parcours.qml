import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Le parcours : la chaîne des dix stations, une carte par station (question, domaine, vue ou non), puis les pages
// transversales du document du modèle.
Ecran {
    id: e
    chemin: "Comprendre le modèle"
    question: "Le parcours en dix stations"
    introduction: "De la pièce qui entre dans la presse jusqu'à la comparaison avec la mesure. Chaque station reçoit des grandeurs des stations précédentes, en calcule de nouvelles, et les transmet. Les stations 1 à 7 sont refaites à chaque pas de temps."
    readonly property int nVues: Etat.vues.length

    entete: Column {
        spacing: 6
        Text {
            anchors.right: parent.right
            text: e.nVues + " / 10 stations vues"
            color: Theme.texte
            font.family: Theme.police
            font.pixelSize: Theme.px(15)
            font.weight: Font.DemiBold
        }
        Rectangle {
            anchors.right: parent.right
            width: 220; height: 6; radius: 3; color: Theme.bordure
            Rectangle { width: parent.width * e.nVues / 10; height: 6; radius: 3; color: Theme.encre }
        }
    }

    Cadre {
        width: parent.width
        ChaineStations {
            width: parent.width
            height: 290
            onChoisie: (i) => Etat.ouvrir("section", "station" + i)
        }
    }

    Grid {
        id: grille
        width: parent.width
        columns: width > 1200 ? 5 : width > 800 ? 3 : 2
        spacing: 18
        Repeater {
            model: Donnees.stations
            AbstractButton {
                id: carte
                required property var modelData
                required property int index
                readonly property bool vue: Etat.vues.indexOf(index) >= 0
                readonly property color teinte: Theme.couleurStation(index)
                width: (grille.width - (grille.columns - 1) * grille.spacing) / grille.columns
                height: Theme.px(136)
                Accessible.name: "Station " + index + " : " + modelData.nom
                focusPolicy: Qt.StrongFocus
                onClicked: Etat.ouvrir("section", "station" + index)
                background: Rectangle {
                    radius: Theme.rayon
                    color: carte.hovered ? Theme.survol : Theme.surface
                    border.color: carte.visualFocus ? Theme.eau : carte.index === Etat.derniereStation ? Theme.encre : Theme.bordure
                    border.width: carte.index === Etat.derniereStation || carte.visualFocus ? 1.5 : 1
                    Rectangle { x: 0; y: 14; width: 4; height: parent.height - 28; radius: 2; color: carte.teinte }
                }
                contentItem: Column {
                    leftPadding: 22
                    rightPadding: 16
                    topPadding: 18
                    spacing: 8
                    Row {
                        spacing: 10
                        Rectangle {
                            width: 30; height: 30; radius: 15
                            color: carte.vue ? carte.teinte : "transparent"
                            border.color: carte.teinte
                            border.width: 2
                            Text {
                                anchors.centerIn: parent
                                text: carte.index
                                color: carte.vue ? Theme.inverse : carte.teinte
                                font.family: Theme.police
                                font.pixelSize: Theme.px(14)
                                font.weight: Font.Bold
                            }
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: carte.modelData.nom
                            color: Theme.texte
                            font.family: Theme.police
                            font.pixelSize: Theme.px(16)
                            font.weight: Font.DemiBold
                        }
                    }
                    Text {
                        width: carte.width - 38
                        text: (carte.modelData.question || "").charAt(0).toUpperCase() + (carte.modelData.question || "").slice(1)
                        wrapMode: Text.WordWrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.tailleTexte
                    }
                    Text {
                        text: carte.vue ? "vue" : carte.index >= 1 && carte.index <= 7 ? "refaite à chaque pas" : ""
                        color: Theme.texte3
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                    }
                }
            }
        }
    }

    Titre { niveau: 2; text: "Le document du modèle"; topPadding: 12 }
    Texte {
        width: Math.min(parent.width, 900)
        secondaire: true
        text: "Les pages qui ne sont pas des stations : le problème posé, ce que le modèle suppose, ce qu'il a ajusté, ce qu'il ne sait pas encore faire, et d'où vient chaque loi."
    }
    Grid {
        id: pages
        width: parent.width
        columns: width > 1100 ? 4 : 2
        spacing: 18
        Repeater {
            model: [
                { cle: "le_probleme", titre: "Le problème", texte: "Ce que fait la presse, ce qu'on mesure, et pourquoi un modèle couche par couche." },
                { cle: "le_parcours_en_dix_stations", titre: "Le parcours en dix stations", texte: "La chaîne entière sur une page : qui reçoit quoi, qui transmet quoi." },
                { cle: "hypotheses_propres_au_modele", titre: "Hypothèses propres au modèle", texte: "Ce que le modèle suppose, station par station, le contrôle fait ou à faire, et les mécanismes écartés." },
                { cle: "les_constantes_ajustees", titre: "Les constantes ajustées", texte: "Ce que la calibration a fixé sur les essais, et sur quelle base." },
                { cle: "retirer_une_brique_ce_que_chacune_apporte", titre: "Retirer une brique", texte: "L'étude d'ablation : ce que devient le modèle sans chacune de ses 29 briques, et lesquelles sont indispensables." },
                { cle: "limites_connues", titre: "Limites connues", texte: "Où le modèle s'écarte de la mesure, et quelles mesures trancheraient." },
                { cle: "v5_et_v6_lequel_est_le_modele_physique", titre: "v5 et v6", texte: "Ce qui a changé entre les deux modèles, et lequel est le modèle physique." },
                { cle: "glossaire_des_symboles", titre: "Glossaire des symboles", texte: "Chaque symbole, son sens, son unité et les stations où il apparaît." },
                { cle: "sources", titre: "Sources", texte: "Chaque loi et chaque constante : sa source, la raison de ce choix, son statut et ce qui a été lu." },
                { cle: "references", titre: "Références", texte: "La liste complète des articles, thèses et ouvrages cités." }
            ]
            AbstractButton {
                id: page
                required property var modelData
                width: (pages.width - (pages.columns - 1) * pages.spacing) / pages.columns
                height: Theme.px(118)
                Accessible.name: modelData.titre
                focusPolicy: Qt.StrongFocus
                onClicked: Etat.ouvrir("section", modelData.cle)
                background: Rectangle {
                    radius: Theme.rayon
                    color: page.hovered ? Theme.survol : Theme.surface
                    border.color: page.visualFocus ? Theme.eau : Theme.bordure
                }
                contentItem: Column {
                    padding: 20
                    spacing: 8
                    Row {
                        spacing: 8
                        Icone { nom: "livre"; taille: 18; couleur: Theme.texte2 }
                        Text {
                            text: page.modelData.titre
                            color: Theme.texte
                            font.family: Theme.police
                            font.pixelSize: Theme.px(15)
                            font.weight: Font.DemiBold
                        }
                    }
                    Text {
                        width: page.width - 40
                        text: page.modelData.texte
                        wrapMode: Text.WordWrap
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                    }
                }
            }
        }
    }
}
