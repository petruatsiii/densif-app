import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Validation : la dernière validation enregistrée avec le modèle, puis la validation refaite ici (évaluation de
// toutes les pièces, validation croisée par planches) avec les constantes en cours.
Ecran {
    id: e
    chemin: "Tester le modèle"
    question: "Le modèle prévoit-il des pièces qu'il n'a jamais vues ?"
    introduction: "La validation croisée calibre le modèle sans une partie des planches, puis prévoit les pièces de ces planches. On compare l'épaisseur après ouverture prévue à la mesure, avec la plage de ±" + Donnees.nombre(Donnees.projet.demiLargeur || 0.25, 2) + " mm due à la variation entre le ventre et les côtés d'une pièce."
    readonly property var iv: Donnees.intervallesEnregistres
    readonly property var val: Outils.resultats["validation"]
    readonly property var eva: Outils.resultats["evaluation"]
    readonly property real dl: Donnees.projet.demiLargeur || 0.25

    function pct(x) { return x === undefined || x === null ? "—" : Donnees.nombre(100 * x, 0) + " %" }
    function points(lignes) {
        const x = [], y = []
        for (const l of lignes || []) if (l.eMesure !== null && l.eMesure !== undefined && l.ePrevu !== null) { x.push(l.eMesure); y.push(l.ePrevu) }
        return { x: x, y: y }
    }

    // ---- Enregistrée --------------------------------------------------------------------------------------------
    Cadre {
        width: parent.width
        visible: !!e.iv.couverture
        Column {
            width: parent.width
            spacing: 14
            Surtitre { text: "Validation enregistrée avec le modèle " + Donnees.versionModele }
            Texte {
                width: Math.min(parent.width, 980)
                secondaire: true
                text: "Calcul du modèle de référence (" + (e.iv.source || "source à compléter") + "), " + (e.iv.n_pieces || "?") + " pièces de la phase A. Part des pièces dont l'épaisseur mesurée tombe dans la plage prévue :"
            }
            Row {
                spacing: 18
                Repeater {
                    model: [
                        ["phase A · validation croisée", "phase_A"],
                        ["autres planches", "autres_planches"],
                        ["autres vitesses", "autres_vitesses"]
                    ]
                    ChiffreCle {
                        required property var modelData
                        readonly property var c: (e.iv.couverture || {})[modelData[1]] || {}
                        width: (e.largeurUtile - 2 * 28 - 36) / 3
                        height: Theme.px(128)
                        titre: modelData[0]
                        valeur: e.pct(c.dans_plage)
                        detail: "dans ±" + Donnees.nombre(e.dl, 2) + " mm · " + e.pct(c.dans_2_plages) + " dans ±" + Donnees.nombre(2 * e.dl, 2) + " mm · " + (c.n || 0) + " pièces"
                    }
                }
            }
            Texte {
                width: Math.min(parent.width, 980)
                petit: true
                secondaire: true
                text: "Écart médian " + Donnees.nombre((e.iv.epaisseur_mm || {}).ecart_median, 2) + " mm, écart quadratique " + Donnees.nombre((e.iv.epaisseur_mm || {}).ecart_rms, 2) + " mm sur l'épaisseur après ouverture. Les autres vitesses sont prévues hors du domaine de calibration (20 mm/min) : c'est une extrapolation, et elle se voit."
            }
            Image {
                width: Math.min(parent.width, 1100)
                fillMode: Image.PreserveAspectFit
                source: Donnees.urlFigure("courbes_v6_mesures.png")
                smooth: true
                mipmap: true
            }
            Text {
                text: "Courbes prévues par le modèle " + Donnees.versionModele + " sans avoir vu la planche, et mesures (figure du document du modèle)."
                color: Theme.texte3
                font.family: Theme.police
                font.pixelSize: Theme.taillePetit
            }
        }
    }

    // ---- Refaire ici --------------------------------------------------------------------------------------------
    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 18
            Surtitre { text: "Refaire avec les constantes en cours" + (Donnees.nModifications ? " (" + Donnees.nModifications + " modifiée(s))" : "") }
            PanneauOutil {
                width: parent.width
                tache: "evaluation"
                libelle: "Évaluer toutes les pièces"
                description: "Le modèle tel qu'il est prévoit chaque pièce utilisable ; on compare à la mesure (courbe, relaxation, épaisseur)."
                duree: "quelques secondes"
                options: ({ selection: "tout" })
            }
            Rectangle { width: parent.width; height: 1; color: Theme.bordure }
            PanneauOutil {
                width: parent.width
                tache: "validation"
                libelle: "Validation croisée par planches"
                description: "Trois plis : le modèle est recalibré sans les planches du pli, puis prévoit leurs pièces. Les autres vitesses sont prévues avec la calibration sur toute la phase A."
                duree: "plusieurs minutes (calibrations complètes)"
            }
        }
    }

    Cadre {
        width: parent.width
        visible: !!e.val || !!e.eva
        Column {
            width: parent.width
            spacing: 14
            Surtitre { text: "Épaisseur après ouverture : prévue contre mesurée" }
            Row {
                spacing: 16
                Legende { visible: !!e.val; couleur: Theme.chaleur; point: true; texte: "validation croisée (phase A)" }
                Legende { visible: !!e.val; couleur: Theme.memoire; point: true; texte: "autres vitesses" }
                Legende { visible: !!e.eva && !e.val; couleur: Theme.encre; point: true; texte: "évaluation (modèle calibré sur ces pièces)" }
                Legende { couleur: Theme.texte3; texte: "± " + Donnees.nombre(e.dl, 2) + " mm" ; pointille: true }
            }
            Graphique {
                width: Math.min(parent.width, 760)
                height: Math.min(parent.width, 760) * 0.62
                titreX: "épaisseur mesurée (mm)"
                titreY: "épaisseur prévue (mm)"
                xMin: 6; xMax: 16; yMin: 6; yMax: 16
                series: {
                    const l = [
                        { x: [6, 16], y: [6, 16], couleur: Theme.texte3, largeur: 1.2 },
                        { x: [6, 16], y: [6 + e.dl, 16 + e.dl], couleur: Theme.texte3, largeur: 1, pointille: true },
                        { x: [6, 16], y: [6 - e.dl, 16 - e.dl], couleur: Theme.texte3, largeur: 1, pointille: true }
                    ]
                    if (e.val) {
                        const lignes = [].concat(...(e.val.plis || []).map(p => p.lignes || []))
                        l.push(Object.assign(e.points(lignes), { couleur: Theme.chaleur, points: true }))
                        l.push(Object.assign(e.points(e.val.autresVitesses), { couleur: Theme.memoire, points: true }))
                    } else if (e.eva) {
                        l.push(Object.assign(e.points(e.eva.lignes), { couleur: Theme.encre, points: true }))
                    }
                    return l
                }
                lectureSurvol: false
            }
            TableauSyntheses {
                width: parent.width
                lots: {
                    const l = []
                    if (e.val) {
                        l.push({ nom: "phase A (croisée)", synthese: e.val.syntheseA })
                        l.push({ nom: "autres phases", synthese: e.val.syntheseAutresPhases })
                        l.push({ nom: "autres vitesses", synthese: e.val.syntheseAutresVitesses })
                        l.push({ nom: "plancher (réplicats)", synthese: e.val.plancher })
                    }
                    if (e.eva) l.push({ nom: "évaluation", synthese: e.eva.synthese })
                    return l
                }
            }
            Texte {
                visible: !!e.val && !!e.val.intervalles
                width: parent.width
                text: e.val && e.val.intervalles ? "Avec ces constantes : " + Object.keys(e.val.intervalles.couverture || {}).map(k => k.replace(/_/g, " ") + " " + e.pct(e.val.intervalles.couverture[k].dansPlage) + " dans la plage (" + e.val.intervalles.couverture[k].n + " pièces)").join(" · ") : ""
            }
        }
    }
}
