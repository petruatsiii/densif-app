import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Suivre le calcul : le moteur avance d'un bloc (une station) ou d'un pas à la fois, sur la pièce active. On voit
// la station qui travaille, ce qu'elle a changé, et le temps passé dans chaque bloc.
Ecran {
    id: e
    chemin: "Comprendre le modèle"
    question: "Suivre le calcul pas à pas"
    introduction: "À chaque pas de temps, le moteur enchaîne les mêmes blocs, dans l'ordre de la liste ci-dessous : choix du pas (station 7), eau (2), chaleur (1), propriétés de la paroi (3 et 4), mécanique des cellules et écrasement (5 et 6), mémoire (8). Avancez d'un bloc pour voir ce qu'il change."
    readonly property var et: suivi.etat
    readonly property int stationCourante: suivi.dernierBloc >= 0 && suivi.dernierBloc < suivi.blocs.length ? suivi.blocs[suivi.dernierBloc].station : -1
    readonly property var profil: (suivi.echange || []).find(x => !x.scalaire) || null
    readonly property real totalChronos: (suivi.chronos || []).reduce((a, c) => a + c.secondes, 0)

    Suivi { id: suivi; code: Etat.code }
    onStationCouranteChanged: Etat.stationActive = stationCourante
    Component.onDestruction: Etat.stationActive = -1
    Timer {
        id: auto
        interval: 60
        repeat: true
        onTriggered: { if (suivi.fini) stop(); else suivi.unBloc() }
    }

    entete: Text {
        text: "Pièce active : " + (Etat.essai.etiquette || "")
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.tailleTexte
    }

    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 14
            Flow {
                width: parent.width
                spacing: 10
                Bouton { genre: "plein"; icone: "pas"; text: "Un bloc"; enabled: !suivi.fini && !auto.running; onClicked: suivi.unBloc() }
                Bouton { text: "Un pas"; enabled: !suivi.fini && !auto.running; onClicked: suivi.unPas() }
                Bouton { text: "10 pas"; enabled: !suivi.fini && !auto.running; onClicked: suivi.pas(10) }
                Bouton { text: "Fin de la phase"; enabled: !suivi.fini && !auto.running; onClicked: suivi.finSegment() }
                Bouton { icone: auto.running ? "pause" : "lecture"; text: auto.running ? "Pause" : "Dérouler"; enabled: !suivi.fini; onClicked: auto.running ? auto.stop() : auto.start() }
                Bouton { icone: "retour"; text: "Recommencer"; onClicked: { auto.stop(); suivi.reinitialiser() } }
            }
            Rectangle {
                width: parent.width; height: 6; radius: 3; color: Theme.bordure
                Rectangle { width: parent.width * suivi.progression; height: 6; radius: 3; color: Theme.chaleur }
            }
            Flow {
                width: parent.width
                spacing: 34
                Repeater {
                    model: [
                        ["temps", Donnees.nombre(e.et.t || 0, 2) + " s"], ["phase", e.et.nomSegment || "—"], ["pas", String(e.et.nPas || 0)],
                        ["dernier pas", Donnees.nombre(e.et.dt || 0, 3) + " s"], ["contrainte", Donnees.nombre(e.et.sigma || 0, 3) + " MPa"],
                        ["course", Donnees.nombre(e.et.u || 0, 3) + " mm"]
                    ]
                    Column {
                        required property var modelData
                        spacing: 2
                        Text { text: modelData[0]; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                        Text { text: modelData[1]; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.px(18); font.weight: Font.DemiBold; font.features: { "tnum": 1 } }
                    }
                }
            }
            ChaineStations {
                width: Math.min(parent.width, 560)
                height: 52
                compacte: true
                active: e.stationCourante
                onChoisie: (i) => Etat.ouvrir("section", "station" + i)
            }
        }
    }

    RowLayout {
        width: parent.width
        spacing: 22
        Cadre {
            Layout.preferredWidth: 380
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 6
                Surtitre { text: "Les blocs d'un pas" }
                Repeater {
                    model: suivi.chronos.length ? suivi.chronos : suivi.blocs
                    Rectangle {
                        id: bl
                        required property var modelData
                        required property int index
                        width: parent.width
                        height: Theme.px(40)
                        radius: 6
                        color: index === suivi.dernierBloc ? Theme.survol : "transparent"
                        border.color: index === suivi.blocSuivant ? Theme.encre : "transparent"
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 8
                            anchors.rightMargin: 8
                            spacing: 10
                            Rectangle {
                                width: 36; height: 24; radius: 12
                                color: bl.modelData.station >= 0 ? Theme.couleurStation(bl.modelData.station) : Theme.texte3
                                Text { anchors.centerIn: parent; text: bl.modelData.station === 3 ? "3·4" : bl.modelData.station === 6 ? "5·6" : bl.modelData.station; color: "white"; font.family: Theme.police; font.pixelSize: Theme.px(11); font.weight: Font.Bold }
                            }
                            Text { Layout.fillWidth: true; text: bl.modelData.nom; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; font.weight: bl.index === suivi.dernierBloc ? Font.DemiBold : Font.Normal }
                            Rectangle {
                                Layout.preferredWidth: 70
                                height: 6; radius: 3; color: Theme.bordure
                                Rectangle { width: e.totalChronos > 0 ? parent.width * (bl.modelData.secondes || 0) / e.totalChronos : 0; height: 6; radius: 3; color: Theme.meca }
                            }
                            Text { Layout.preferredWidth: 64; horizontalAlignment: Text.AlignRight; text: bl.modelData.secondes !== undefined ? Donnees.nombre(1000 * bl.modelData.secondes, 1) + " ms" : ""; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                        }
                    }
                }
                Texte { width: parent.width; petit: true; secondaire: true; text: "Cadre noir : le prochain bloc. Durées : temps de calcul cumulé de chaque bloc depuis le début." }
            }
        }
        Cadre {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: suivi.dernierBloc >= 0 ? "Ce que le bloc « " + suivi.blocs[suivi.dernierBloc].nom + " » a changé" : "Avancez d'un bloc pour voir ce qu'il change" }
                Repeater {
                    model: suivi.echange
                    RowLayout {
                        required property var modelData
                        width: parent.width
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 4; text: (modelData.titre || modelData.nom) + (modelData.unite && modelData.unite !== "—" ? " (" + modelData.unite + ")" : ""); textFormat: Text.StyledText; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; elide: Text.ElideRight }
                        Text {
                            Layout.fillWidth: true; Layout.preferredWidth: 4; horizontalAlignment: Text.AlignRight
                            readonly property int d: Stations.decimales[modelData.nom] !== undefined ? Stations.decimales[modelData.nom] : 3
                            text: modelData.scalaire ? Donnees.nombre(modelData.avant, d) + " → " + Donnees.nombre(modelData.apres, d)
                                : "face " + Donnees.nombre(modelData.avantFace, d) + " → " + Donnees.nombre(modelData.apresFace, d) + " · cœur " + Donnees.nombre(modelData.avantCoeur, d) + " → " + Donnees.nombre(modelData.apresCoeur, d)
                            color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 }
                        }
                    }
                }
                Row {
                    visible: !!e.profil
                    spacing: 16
                    Legende { couleur: Theme.texte3; texte: "avant le bloc"; pointille: true }
                    Legende { couleur: e.profil ? Theme.domaine(e.profil.domaine) : Theme.encre; texte: "après" }
                }
                Graphique {
                    visible: !!e.profil
                    width: parent.width
                    height: 240
                    titreX: "couche (plateau du bas à gauche)"
                    titreY: e.profil ? (e.profil.titre || e.profil.nom) : ""
                    lectureSurvol: false
                    series: {
                        if (!e.profil) return []
                        const n = e.profil.profilAvant.length, x = []
                        for (let i = 0; i < n; ++i) x.push(i)
                        return [{ x: x, y: e.profil.profilAvant, couleur: Theme.texte3, largeur: 1.6, pointille: true },
                                { x: x, y: e.profil.profilApres, couleur: Theme.domaine(e.profil.domaine), largeur: 2.2 }]
                    }
                }
            }
        }
    }
}
