import QtQuick
import Densif

// Le graphe lié au temps d'une station : σ(ε) de la charge, relaxation du maintien, durée des pas, ou
// prévision face à la mesure. Le curseur suit l'instant choisi.
Column {
    id: g
    property int station: 0
    property string type: "charge"
    property var inst: ({})
    property real tFinCharge: 0
    readonly property Simu piece: Etat.piece
    readonly property var resume: piece.resume
    spacing: 6
    width: parent ? parent.width : 400
    Row {
        spacing: 18
        Legende { couleur: Theme.prevision; texte: "prévision" }
        Legende { visible: g.type === "comparaison" || g.type === "relaxation"; couleur: Theme.mesure; texte: "mesure (" + (g.resume.mesureCode || "") + ")" }
    }
    Graphique {
        width: g.width
        height: 200
        visible: g.type === "charge" || g.type === "comparaison"
        titreX: "écrasement ε"
        titreY: "σ (MPa)"
        series: {
            const s = [Object.assign({}, g.piece.charge, { couleur: Theme.prevision, largeur: 2.2 })]
            if (g.type === "comparaison" && g.piece.chargeMesure.x) s.unshift(Object.assign({}, g.piece.chargeMesure, { couleur: Theme.mesure, largeur: 2 }))
            return s
        }
        curseurX: g.type === "charge" && g.inst.typeSegment === 1 ? g.inst.u / Math.max(g.resume.e0, 1e-9) : NaN
        formatLecture: (x) => "ε = " + Donnees.nombre(x, 3) + " · σ = " + Donnees.nombre(courbe.valeurSerie(g.type === "comparaison" && g.piece.chargeMesure.x ? 1 : 0, x), 2) + " MPa"
    }
    Graphique {
        width: g.width
        height: 200
        visible: g.type === "relaxation" || g.type === "comparaison"
        titreX: "temps de maintien (s)"
        titreY: "σ / σ fin de charge"
        series: {
            const s = []
            if (g.piece.relaxationMesure.x) s.push(Object.assign({}, g.piece.relaxationMesure, { couleur: Theme.mesure, largeur: 2 }))
            if (g.piece.relaxation.x) s.push(Object.assign({}, g.piece.relaxation, { couleur: Theme.prevision, largeur: 2.2 }))
            return s
        }
        yMin: 0
        curseurX: g.type === "relaxation" && g.inst.typeSegment === 2 ? g.inst.t - g.tFinCharge : NaN
    }
    Graphique {
        width: g.width
        height: 200
        visible: g.type === "dt"
        titreX: "temps (s)"
        titreY: "durée du pas (s)"
        yLog: true
        series: [Object.assign({}, g.piece.serieInstantanes("dt"), { couleur: Theme.meca, largeur: 1.8 })]
        curseurX: g.inst.t !== undefined ? g.inst.t : NaN
    }
}
