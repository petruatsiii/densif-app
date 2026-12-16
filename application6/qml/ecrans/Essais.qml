import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Les essais mesurés : la liste par phase (avec les pièces exclues et pourquoi), et pour la pièce choisie, la
// mesure posée sur la prévision du moteur.
Ecran {
    id: e
    chemin: "Les données"
    question: "Les essais mesurés"
    introduction: "Les " + Donnees.essais.length + " pièces de peuplier densifiées et mesurées : conditions, épaisseur après ouverture, courbes quand elles existent. Choisissez une pièce pour poser sa mesure sur la prévision du moteur, ou en faire la pièce active."
    property string filtre: ""
    property int phase: 0
    readonly property var phases: ["Toutes", "A", "B", "C"]
    property string choisi: cle || Etat.code
    readonly property var liste: Donnees.essais.filter(x => (phase === 0 || x.phase === phases[phase])
        && (!filtre || Recherche.normaliser(x.code + " " + x.etiquette + " " + (x.notes || []).join(" ")).indexOf(Recherche.normaliser(filtre)) >= 0))
    readonly property var info: Donnees.essaiInfo(choisi)

    Simu {
        id: sim
        code: e.choisi
        actif: e.choisi !== Etat.code
    }
    readonly property Simu s: choisi === Etat.code ? Etat.piece : sim

    RowLayout {
        width: parent.width
        spacing: 22
        // ---- Liste ----------------------------------------------------------------------------------------------
        Cadre {
            Layout.preferredWidth: Math.min(560, e.largeurUtile * 0.42)
            Layout.alignment: Qt.AlignTop
            marge: 20
            Column {
                width: parent.width
                spacing: 12
                RowLayout {
                    width: parent.width
                    spacing: 10
                    Segmente { options: e.phases; courant: e.phase; onChoisi: (i) => e.phase = i }
                    TextField {
                        Layout.fillWidth: true
                        placeholderText: "Filtrer (code, H2, 160 °C…)"
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                        color: Theme.texte
                        placeholderTextColor: Theme.texte3
                        background: Rectangle { radius: Theme.rayonPetit; color: Theme.surface; border.color: Theme.bordure }
                        onTextChanged: e.filtre = text
                    }
                }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: "Phase A : la série principale, qui sert à la calibration et à la validation croisée. Phases B et C : les autres séries, prévues sans calibration propre (station 9)."
                }
                RowLayout {
                    width: parent.width
                    spacing: 6
                    Repeater {
                        model: [["pièce", 1.2], ["M0", 0.7], ["T", 0.6], ["v", 0.7], ["maintien", 0.8], ["e après", 0.8]]
                        Text {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: modelData[1] * 100
                            text: modelData[0]
                            color: Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                            font.weight: Font.DemiBold
                            horizontalAlignment: modelData[0] === "pièce" ? Text.AlignLeft : Text.AlignRight
                        }
                    }
                }
                ListView {
                    id: vue
                    width: parent.width
                    height: Math.min(contentHeight, 620)
                    clip: true
                    model: e.liste
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {}
                    delegate: AbstractButton {
                        id: ligne
                        required property var modelData
                        required property int index
                        readonly property bool exclu: (modelData.exclu || []).length > 0 || !modelData.utilisable
                        width: vue.width
                        height: Theme.px(36)
                        focusPolicy: Qt.StrongFocus
                        Accessible.name: modelData.etiquette
                        onClicked: e.choisi = modelData.code
                        background: Rectangle {
                            radius: 6
                            color: ligne.modelData.code === e.choisi ? Theme.survol : ligne.hovered ? Theme.surface2 : "transparent"
                            border.color: ligne.modelData.code === Etat.code ? Theme.encre : ligne.visualFocus ? Theme.eau : "transparent"
                        }
                        contentItem: RowLayout {
                            spacing: 6
                            opacity: ligne.exclu ? 0.55 : 1
                            Text {
                                Layout.fillWidth: true; Layout.preferredWidth: 120
                                leftPadding: 6
                                text: ligne.modelData.code + (ligne.exclu ? "  ✕" : "") + (ligne.modelData.aCourbe ? "" : "  ·")
                                color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.Medium
                            }
                            Text { Layout.fillWidth: true; Layout.preferredWidth: 70; horizontalAlignment: Text.AlignRight; text: Donnees.nombre(ligne.modelData.M0, 1) + " %"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                            Text { Layout.fillWidth: true; Layout.preferredWidth: 60; horizontalAlignment: Text.AlignRight; text: Donnees.nombre(ligne.modelData.T, 0) + " °C"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                            Text { Layout.fillWidth: true; Layout.preferredWidth: 70; horizontalAlignment: Text.AlignRight; text: Donnees.nombre(ligne.modelData.v, 0) + " mm/min"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                            Text { Layout.fillWidth: true; Layout.preferredWidth: 80; horizontalAlignment: Text.AlignRight; text: Donnees.nombre(ligne.modelData.tMaintien, 0) + " min"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                            Text { Layout.fillWidth: true; Layout.preferredWidth: 80; rightPadding: 6; horizontalAlignment: Text.AlignRight; text: ligne.modelData.eApres !== null && ligne.modelData.eApres !== undefined ? Donnees.nombre(ligne.modelData.eApres, 2) + " mm" : "—"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 } }
                        }
                    }
                }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: e.liste.length + " pièce(s). ✕ : pièce exclue des comparaisons (la raison s'affiche à droite). · : pas de courbe enregistrée."
                }
            }
        }

        // ---- Pièce choisie --------------------------------------------------------------------------------------
        Column {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 18
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 10
                    RowLayout {
                        width: parent.width
                        Column {
                            Layout.fillWidth: true
                            spacing: 4
                            Surtitre { text: "Pièce " + e.info.code + " · phase " + e.info.phase }
                            Titre { niveau: 2; width: parent.width; text: e.info.etiquette || "" }
                        }
                        Bouton {
                            genre: e.choisi === Etat.code ? "contour" : "plein"
                            enabled: e.choisi !== Etat.code
                            text: e.choisi === Etat.code ? "Pièce active" : "En faire la pièce active"
                            onClicked: Etat.choisirPiece(e.choisi)
                        }
                    }
                    Flow {
                        width: parent.width
                        spacing: 22
                        Repeater {
                            model: [
                                ["e0", Donnees.nombre(e.info.e0, 2) + " mm"], ["ρ0", Donnees.nombre(e.info.rho0, 0) + " kg/m³"],
                                ["M0", Donnees.nombre(e.info.M0, 1) + " %"], ["pièce à", Donnees.nombre(e.info.Tinit, 0) + " °C"],
                                ["e après (mesure)", e.info.eApres !== null && e.info.eApres !== undefined ? Donnees.nombre(e.info.eApres, 2) + " mm" : "—"],
                                ["e après (prévision)", e.s.pret && e.s.resume.eApres !== null ? Donnees.nombre(e.s.resume.eApres, 2) + " mm" : "…"]
                            ]
                            Column {
                                required property var modelData
                                spacing: 2
                                Text { text: modelData[0]; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                                Text { text: modelData[1]; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; font.features: { "tnum": 1 } }
                            }
                        }
                    }
                    Repeater {
                        model: (e.info.exclu || []).concat(e.info.notes || [])
                        Texte {
                            required property var modelData
                            required property int index
                            width: parent.width
                            petit: true
                            text: (index < (e.info.exclu || []).length ? "<b>Exclue :</b> " : "Note : ") + modelData
                        }
                    }
                }
            }
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 8
                    RowLayout {
                        width: parent.width
                        Surtitre { text: "Charge : contrainte et écrasement" }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: e.s.pret && e.s.resume.rmsCourbe !== null && e.s.resume.rmsCourbe !== undefined
                                  ? "écart quadratique " + Donnees.nombre(e.s.resume.rmsCourbe, 3) + " MPa" : e.s.enCours ? "calcul…" : ""
                            color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit
                        }
                    }
                    Row {
                        spacing: 16
                        Legende { couleur: Theme.prevision; texte: "prévision" }
                        Legende { couleur: Theme.mesure; texte: "mesure"; visible: !!e.s.chargeMesure.x }
                    }
                    Graphique {
                        width: parent.width
                        height: 250
                        titreX: "écrasement ε"
                        titreY: "σ (MPa)"
                        series: {
                            const l = []
                            if (e.s.chargeMesure.x) l.push(Object.assign({}, e.s.chargeMesure, { couleur: Theme.mesure, largeur: 2 }))
                            if (e.s.charge.x) l.push(Object.assign({}, e.s.charge, { couleur: Theme.prevision, largeur: 2.4 }))
                            return l
                        }
                    }
                    Texte { visible: !e.info.aCourbe; secondaire: true; petit: true; text: "Pas de courbe de charge enregistrée pour cette pièce : seule l'épaisseur après ouverture se compare." }
                }
            }
            Cadre {
                width: parent.width
                visible: !!e.s.relaxationMesure.x || !!e.s.relaxation.x
                Column {
                    width: parent.width
                    spacing: 8
                    Surtitre { text: "Maintien : relaxation" }
                    Graphique {
                        width: parent.width
                        height: 200
                        titreX: "temps de maintien (s)"
                        titreY: "σ / σ fin de charge"
                        yMin: 0
                        series: {
                            const l = []
                            if (e.s.relaxationMesure.x) l.push(Object.assign({}, e.s.relaxationMesure, { couleur: Theme.mesure, largeur: 2 }))
                            if (e.s.relaxation.x) l.push(Object.assign({}, e.s.relaxation, { couleur: Theme.prevision, largeur: 2.4 }))
                            return l
                        }
                    }
                }
            }
        }
    }
}
