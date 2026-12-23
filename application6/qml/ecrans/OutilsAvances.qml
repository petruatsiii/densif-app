import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import Densif

// Outils avancés : les calculs du modèle de référence (main.py) refaits en C++, avec avancement, journal et
// export. La calibration ne change rien tant qu'on ne l'applique pas, et ne touche jamais aux fichiers du modèle.
Ecran {
    id: e
    chemin: "Tester le modèle"
    question: "Outils avancés"
    introduction: "Les calculs longs du modèle : planchers de répétabilité, calibration, sensibilité, extrapolation, identifiabilité, ablation, bilan d'eau. Ils tournent sur " + Donnees.nCoeurs + " cœurs et utilisent les constantes en cours."
    property int k: 0
    property string message: ""
    readonly property var outils: [
        { tache: "planchers", titre: "Planchers de répétabilité", texte: "Les écarts entre réplicats mesurés d'une même condition : ce qu'aucun modèle ne peut faire mieux.", duree: "instantané", options: {} },
        { tache: "calibration", titre: "Calibration", texte: "Ajuste ensemble (Levenberg-Marquardt) les " + (Donnees.projet.etapes || []).reduce((n, x) => n + x.parametres.length, 0) + " constantes calibrées sur l'essai entier (courbe, maintien, épaisseur), avec les pièces de la phase A à 20 mm/min. Le résultat ne s'applique qu'à votre demande.", duree: "une à quelques minutes", options: { selection: "A20" } },
        { tache: "sensibilite", titre: "Sensibilité", texte: "Chaque constante calibrée est déplacée de ±10 % : effet sur les écarts à la mesure.", duree: "une minute environ", options: { selection: "A20", pas: 0.1 } },
        { tache: "extrapolation", titre: "Extrapolation", texte: "Calibre sur une partie des conditions et prévoit les autres (humidité, température, maintien).", duree: "plusieurs minutes", options: {} },
        { tache: "identifiabilite", titre: "Identifiabilité", texte: "Les constantes calibrées sont-elles déterminées par les mesures ? Corrélations et incertitudes relatives au point de calibration.", duree: "une minute environ", options: { selection: "A20", pas: 0.02 } },
        { tache: "ablation", titre: "Ablation", texte: "Retire une brique du modèle à la fois et garde tout le reste, constantes comprises : ce que chacune des 29 briques change aux écarts à la mesure (phase A à 20 mm/min, 20 couches).", duree: "une minute environ", options: { selection: "A20" } },
        { tache: "bilan_eau", titre: "Bilan d'eau", texte: "Perte d'humidité prévue par le modèle (bords secs compris) comparée à la perte de masse pesée avant et après l'essai. Les pesées ne servent pas à la calibration.", duree: "quelques secondes", options: { selection: "tout" } }
    ]
    readonly property var o: outils[k]
    readonly property var res: Outils.resultats[o.tache]

    RowLayout {
        width: parent.width
        spacing: 22
        Cadre {
            Layout.preferredWidth: 280
            Layout.alignment: Qt.AlignTop
            marge: 14
            Column {
                width: parent.width
                spacing: 2
                Repeater {
                    model: e.outils
                    AbstractButton {
                        id: b
                        required property var modelData
                        required property int index
                        width: parent.width
                        height: Theme.px(40)
                        onClicked: e.k = index
                        background: Rectangle { radius: 6; color: e.k === b.index ? Theme.survol : b.hovered ? Theme.surface2 : "transparent" }
                        contentItem: RowLayout {
                            Text {
                                Layout.fillWidth: true
                                leftPadding: 8
                                text: b.modelData.titre
                                color: Theme.texte
                                font.family: Theme.police
                                font.pixelSize: Theme.tailleTexte
                                font.weight: e.k === b.index ? Font.DemiBold : Font.Normal
                            }
                            Rectangle {
                                visible: !!Outils.resultats[b.modelData.tache] || (Outils.enCours && Outils.tache === b.modelData.tache)
                                Layout.rightMargin: 10
                                width: 8; height: 8; radius: 4
                                color: Outils.enCours && Outils.tache === b.modelData.tache ? Theme.chaleur : Theme.succes
                            }
                        }
                    }
                }
            }
        }
        Column {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 18
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 12
                    PanneauOutil {
                        width: parent.width
                        tache: e.o.tache
                        libelle: e.o.titre
                        description: e.o.texte
                        duree: e.o.duree
                        options: e.o.options
                    }
                    Row {
                        spacing: 10
                        visible: !!e.res && !!e.res.lignes
                        Bouton { icone: "telecharger"; text: "Exporter en CSV"; onClicked: dialogue.open() }
                        Text { height: 36; verticalAlignment: Text.AlignVCenter; text: e.message; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                    }
                }
            }
            Loader {
                width: parent.width
                active: !!e.res
                sourceComponent: {
                    switch (e.o.tache) {
                    case "planchers": return vPlanchers
                    case "calibration": return vCalibration
                    case "sensibilite": return vSensibilite
                    case "extrapolation": return vExtrapolation
                    case "identifiabilite": return vIdentifiabilite
                    case "ablation": return vAblation
                    case "bilan_eau": return vBilan
                    }
                    return null
                }
            }
        }
    }

    FileDialog {
        id: dialogue
        fileMode: FileDialog.SaveFile
        currentFolder: Exports.dossierDocuments()
        nameFilters: ["CSV (*.csv)"]
        defaultSuffix: "csv"
        selectedFile: Exports.dossierDocuments() + "/densif_" + e.o.tache + ".csv"
        onAccepted: {
            const err = Outils.exporterCsv(e.o.tache, selectedFile)
            e.message = err ? err : "Enregistré : " + Exports.cheminLocal(selectedFile)
        }
    }

    function nomConstante(chemin) {
        const c = Donnees.constante(chemin)
        return c && c.nom ? c.nom : chemin
    }

    // Chaque vue lit SES résultats : au changement d'outil, l'ancienne vue vit encore un instant
    readonly property var resultats: Outils.resultats
    // ---- Vues des résultats -------------------------------------------------------------------------------------
    Component {
        id: vPlanchers
        Cadre {
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: "Écarts entre réplicats (plancher)" }
                TableauSyntheses { width: parent.width; lots: [{ nom: "plancher", synthese: e.resultats.planchers.planchers }] }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: "Dispersion de l'épaisseur après ouverture entre réplicats : " + Donnees.nombre(e.resultats.planchers.planchers.dispersion, 2) + " mm. Un écart du modèle de cet ordre ne se distingue pas de la variabilité du bois."
                }
            }
        }
    }
    Component {
        id: vCalibration
        Cadre {
            Column {
                width: parent.width
                spacing: 12
                RowLayout {
                    width: parent.width
                    Surtitre { text: "Constantes calibrées" }
                    Item { Layout.fillWidth: true }
                    Bouton {
                        genre: "plein"
                        text: "Appliquer au modèle en cours"
                        onClicked: { Outils.appliquerCalibration(); e.message = "Constantes appliquées (réversible dans « Constantes »)." }
                    }
                }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: "Appliquer change les constantes de l'application seulement (comme un réglage dans « Constantes ») ; les fichiers du modèle et sa calibration ne sont jamais modifiés."
                }
                Repeater {
                    model: Object.keys(e.resultats.calibration.calibration.params || {})
                    RowLayout {
                        required property string modelData
                        width: parent.width
                        readonly property real avant: (e.resultats.calibration.avant || {})[modelData]
                        readonly property real apres: e.resultats.calibration.calibration.params[modelData]
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 4; text: e.nomConstante(modelData); color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; elide: Text.ElideRight }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; horizontalAlignment: Text.AlignRight; text: Donnees.nombre(avant, 4); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.tailleTexte }
                        Text { Layout.preferredWidth: 30; horizontalAlignment: Text.AlignHCenter; text: "→"; color: Theme.texte3; font.pixelSize: Theme.tailleTexte }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; text: Donnees.nombre(apres, 4); color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte; font.weight: Font.DemiBold }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; horizontalAlignment: Text.AlignRight; text: avant ? (apres >= avant ? "+" : "") + Donnees.nombre(100 * (apres - avant) / avant, 1) + " %" : ""; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                    }
                }
                Surtitre { text: "Étapes"; topPadding: 8 }
                Repeater {
                    model: e.resultats.calibration.calibration.etapes || []
                    Texte {
                        required property var modelData
                        width: parent.width
                        petit: true
                        text: "Tour " + modelData.tour + " · <b>" + modelData.etape + "</b> · " + modelData.nPieces + " pièces · " + modelData.evaluations + " évaluations · rms " + Donnees.nombre(modelData.rms, 4)
                              + (modelData.enButee.length ? " · <font color='" + Theme.chaleur + "'>en butée : " + modelData.enButee.join(", ") + "</font>" : "")
                    }
                }
            }
        }
    }
    Component {
        id: vSensibilite
        Cadre {
            Column {
                width: parent.width
                spacing: 10
                Surtitre { text: "Effet d'un déplacement de ±" + Donnees.nombre(100 * e.resultats.sensibilite.pas, 0) + " % sur l'épaisseur après ouverture (rms, mm)" }
                Text { text: "référence : " + Donnees.nombre(e.resultats.sensibilite.reference.eApres, 3) + " mm · courbe " + Donnees.nombre(e.resultats.sensibilite.reference.courbe, 4); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                Repeater {
                    model: e.resultats.sensibilite.lignes
                    RowLayout {
                        required property var modelData
                        width: parent.width
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 4; text: e.nomConstante(modelData.nom); elide: Text.ElideRight; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; horizontalAlignment: Text.AlignRight; text: "−: " + Donnees.nombre(modelData.moins.eApres, 3) + " mm"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; horizontalAlignment: Text.AlignRight; text: "+: " + Donnees.nombre(modelData.plus.eApres, 3) + " mm"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                        Text { Layout.fillWidth: true; Layout.preferredWidth: 2; horizontalAlignment: Text.AlignRight; text: "courbe " + Donnees.nombre(modelData.moins.courbe, 3) + " / " + Donnees.nombre(modelData.plus.courbe, 3); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                    }
                }
            }
        }
    }
    Component {
        id: vExtrapolation
        Cadre {
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: "Tests d'extrapolation" }
                TableauSyntheses {
                    width: parent.width
                    lots: (e.resultats.extrapolation.tests || []).map(t => ({ nom: t.nom + " (" + t.nTest + ")", synthese: t.synthese }))
                }
                Repeater {
                    model: (e.resultats.extrapolation.tests || []).filter(t => t.enButee.length)
                    Texte { required property var modelData; width: parent.width; petit: true; text: modelData.nom + " : en butée " + modelData.enButee.join(", ") }
                }
            }
        }
    }
    Component {
        id: vIdentifiabilite
        Cadre {
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: "Corrélations entre constantes calibrées" }
                Text { text: "conditionnement : " + Donnees.nombre(e.resultats.identifiabilite.conditionnement, 1); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                Grid {
                    columns: (e.resultats.identifiabilite.noms || []).length + 1
                    spacing: 2
                    Repeater {
                        model: {
                            const n = e.resultats.identifiabilite.noms || [], C = e.resultats.identifiabilite.correlation || []
                            const cases = [{ t: "", v: NaN }]
                            for (let j = 0; j < n.length; ++j) cases.push({ t: String(j + 1), v: NaN })
                            for (let i = 0; i < n.length; ++i) {
                                cases.push({ t: (i + 1) + ". " + e.nomConstante(n[i]) + " (±" + Donnees.nombre(100 * (e.resultats.identifiabilite.incertitude[i] || 0), 0) + " %)", v: NaN, nom: true })
                                for (let j = 0; j < n.length; ++j) cases.push({ t: Donnees.nombre((C[i] || [])[j], 2), v: (C[i] || [])[j] })
                            }
                            return cases
                        }
                        Rectangle {
                            required property var modelData
                            width: modelData.nom ? 330 : 52
                            height: 26
                            radius: 3
                            color: isNaN(modelData.v) ? "transparent" : Donnees.couleurEchelle("divergent", (modelData.v + 1) / 2, Theme.sombre)
                            Text {
                                anchors.fill: parent
                                anchors.leftMargin: 4
                                horizontalAlignment: modelData.nom ? Text.AlignLeft : Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                elide: Text.ElideRight
                                text: modelData.t
                                color: !isNaN(modelData.v) && Math.abs(modelData.v) > 0.6 ? "white" : Theme.texte
                                font.family: Theme.police
                                font.pixelSize: Theme.px(11)
                            }
                        }
                    }
                }
                Texte { width: parent.width; petit: true; secondaire: true; text: "Une corrélation proche de ±1 signifie que les mesures ne séparent pas les deux constantes : l'une compense l'autre." }
            }
        }
    }
    Component {
        id: vAblation
        Cadre {
            Column {
                id: abl
                width: parent.width
                spacing: 10
                readonly property var ref: e.resultats.ablation.reference || {}
                readonly property var mesures: [["courbe", "courbe", 3], ["maintien", "maintiens", 3], ["eApres", "épaisseur (mm)", 2], ["eau", "eau (pts)", 1]]
                Surtitre { text: "Écart à la mesure sans chaque brique (rms)" }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: "En <font color='" + Theme.chaleur + "'><b>orange</b></font> : écart plus grand d'au moins 25 % sans la brique ; en <b>gras</b> : d'au moins 5 %. "
                          + "La conclusion est celle de l'étude complète du modèle de référence : constantes recalibrées sans la brique, conditions jamais vues, hausses distinguées du bruit entre planches. "
                          + "Une brique « sans effet » peut rester pour une raison physique."
                }
                Bouton { text: "Lire l'étude complète"; onClicked: Etat.ouvrir("section", "retirer_une_brique_ce_que_chacune_apporte") }
                RowLayout {
                    width: parent.width
                    spacing: 8
                    Text { Layout.fillWidth: true; text: "brique retirée → remplacée par"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.DemiBold }
                    Repeater {
                        model: abl.mesures
                        Text { required property var modelData; Layout.preferredWidth: Theme.px(82); horizontalAlignment: Text.AlignRight; text: modelData[1]; wrapMode: Text.WordWrap; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.DemiBold }
                    }
                    Text { Layout.preferredWidth: Theme.px(100); text: "conclusion"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.DemiBold }
                }
                Repeater {
                    model: [{ nom: "Aucune (modèle complet)", remplacement: "", station: 0, conclusion: "", erreur: "", instables: 0, courbe: abl.ref.courbe, maintien: abl.ref.maintien, eApres: abl.ref.eApres, eau: abl.ref.eau }].concat(e.resultats.ablation.lignes || [])
                    Rectangle {
                        id: lig
                        required property var modelData
                        required property int index
                        width: abl.width
                        height: rang.implicitHeight + 12
                        radius: 4
                        color: index % 2 ? "transparent" : Theme.surface2
                        RowLayout {
                            id: rang
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 8
                            Column {
                                Layout.fillWidth: true
                                Text { width: parent.width; leftPadding: 6; wrapMode: Text.WordWrap; text: (lig.modelData.station ? "St. " + lig.modelData.station + " · " : "") + lig.modelData.nom; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: lig.index ? Font.Normal : Font.DemiBold }
                                Text { visible: text !== ""; width: parent.width; leftPadding: 6; wrapMode: Text.WordWrap; text: lig.modelData.erreur ? "calcul impossible" : (lig.modelData.remplacement ? "→ " + lig.modelData.remplacement : "") + (lig.modelData.instables ? " · calcul instable (" + lig.modelData.instables + " pièces)" : ""); color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.px(11) }
                            }
                            Repeater {
                                model: abl.mesures
                                Text {
                                    required property var modelData
                                    readonly property var v: lig.modelData[modelData[0]]
                                    readonly property real rapport: v && abl.ref[modelData[0]] ? v / abl.ref[modelData[0]] : 1
                                    Layout.preferredWidth: Theme.px(82)
                                    horizontalAlignment: Text.AlignRight
                                    text: v === undefined || v === null ? "—" : Donnees.nombre(v, modelData[2])
                                    color: rapport >= 1.25 ? Theme.chaleur : Theme.texte
                                    font.family: Theme.police
                                    font.pixelSize: Theme.taillePetit
                                    font.weight: rapport >= 1.05 ? Font.Bold : Font.Normal
                                    font.features: { "tnum": 1 }
                                }
                            }
                            Text { Layout.preferredWidth: Theme.px(100); text: lig.modelData.conclusion; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit }
                        }
                    }
                }
            }
        }
    }
    Component {
        id: vBilan
        Cadre {
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: "Perte d'humidité : prévue contre pesée (points de M)" }
                Text {
                    text: e.resultats.bilan_eau.n + " pièces pesées · écart moyen prévu − mesuré : " + Donnees.nombre(e.resultats.bilan_eau.ecartMoyen, 2) + " points · écart quadratique : " + Donnees.nombre(e.resultats.bilan_eau.ecartRms, 2) + " points"
                    color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit
                }
                Graphique {
                    width: Math.min(parent.width, 700)
                    height: 380
                    titreX: "perte mesurée (points de M)"
                    titreY: "perte prévue (points de M)"
                    lectureSurvol: false
                    series: {
                        const x = [], y = []
                        for (const l of e.resultats.bilan_eau.lignes) if (l.pertePrevue !== null && l.perteMesuree !== null) { x.push(l.perteMesuree); y.push(l.pertePrevue) }
                        const m = Math.max(1, ...x, ...y)
                        return [{ x: [0, m], y: [0, m], couleur: Theme.texte3, largeur: 1 }, { x: x, y: y, couleur: Theme.eau, points: true }]
                    }
                }
            }
        }
    }
}
