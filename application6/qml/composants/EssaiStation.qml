import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// « Essaie » : un curseur sur une condition de l'essai ou une constante du modèle ; le moteur recalcule la pièce
// active avec cette seule valeur changée, et la courbe modifiée se pose sur celle de référence.
Cadre {
    id: s
    property var cfg: ({})
    property real largeur: 900
    readonly property var es: cfg.essai || ({})
    readonly property bool estCondition: es.condition !== undefined
    readonly property var cst: estCondition ? null : Donnees.constante(es.chemin)
    readonly property real reference: estCondition ? (Etat.piece.resume[es.condition] || 0) : (cst ? cst.valeur : 0)
    readonly property real facteur: es.facteur || (es.log ? 0.2 : 0.5)
    readonly property real borneBas: es.de !== undefined ? es.de
        : (cst && cst.aPlage ? cst.plageMin : reference * facteur)
    readonly property real borneHaut: es.a !== undefined ? es.a
        : (cst && cst.aPlage ? cst.plageMax : reference / facteur)
    property real valeur: reference
    property bool touche: false
    width: largeur

    onReferenceChanged: if (!touche) valeur = reference

    Simu {
        id: modifiee
        code: Etat.code
        actif: s.touche
        delai: 150
        conditions: s.estCondition && s.touche ? ({ [s.es.condition]: s.valeur }) : ({})
        surcharges: s.estCondition ? ({}) : ({ [s.es.chemin]: s.valeur })
    }

    ColumnLayout {
        id: col
        width: parent.width
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            Surtitre { text: "Essaie"; color: Theme.domaine(s.es.domaine || "meca") }
            Item { Layout.fillWidth: true }
            Bouton {
                visible: s.touche
                genre: "lien"
                text: "Revenir à la référence"
                onClicked: { s.touche = false; s.valeur = s.reference }
            }
        }
        Texte { Layout.fillWidth: true; text: s.es.texte || "" }
        RowLayout {
            Layout.fillWidth: true
            spacing: 28
            Curseur {
                Layout.preferredWidth: Math.min(420, s.largeur * 0.45)
                libelle: s.es.libelle || ""
                unite: s.estCondition ? (s.es.unite || "") : (s.cst && s.cst.unite !== "-" && s.cst.unite !== "—" ? s.cst.unite : "")
                domaine: s.es.domaine || "meca"
                statut: s.cst ? s.cst.statut : ""
                de: s.borneBas
                a: s.borneHaut
                log: !!s.es.log && s.borneBas > 0
                decimales: s.es.decimales !== undefined ? s.es.decimales : 3
                valeur: s.valeur
                bornesVisibles: true
                legendeMilieu: "référence " + Donnees.nombreReglage(s.reference, s.es.decimales !== undefined ? s.es.decimales : 3)
                onModifie: (v) => { s.valeur = v; s.touche = true }
            }
            ChiffreCle {
                titre: s.es.effet === "epaisseur" ? "épaisseur après ouverture" : "contrainte en fin de charge"
                valeur: !s.touche ? "—" : !modifiee.pret ? "…"
                    : s.es.effet === "epaisseur" ? Donnees.nombre(modifiee.resume.eApres, 2) + " mm"
                    : Donnees.nombre(modifiee.resume.sigmaFinCharge, 2) + " MPa"
                detail: "référence : " + (s.es.effet === "epaisseur" ? Donnees.nombre(Etat.piece.resume.eApres, 2) + " mm"
                                                                    : Donnees.nombre(Etat.piece.resume.sigmaFinCharge, 2) + " MPa")
            }
            ChiffreCle {
                visible: s.es.effet === "epaisseur"
                titre: "reste écrasé"
                valeur: s.touche && modifiee.pret ? Donnees.nombre(modifiee.resume.resteEcrase, 1) + " %" : "—"
                detail: "référence : " + Donnees.nombre(Etat.piece.resume.resteEcrase, 1) + " %"
            }
            Item { Layout.fillWidth: true }
        }
        Row {
            spacing: 18
            Legende { couleur: Theme.texte3; texte: "référence" }
            Legende { couleur: Theme.domaine(s.es.domaine || "meca"); texte: "valeur essayée"; visible: s.touche }
        }
        Graphique {
            Layout.fillWidth: true
            Layout.preferredHeight: 230
            titreX: s.es.effet === "epaisseur" ? "temps de maintien (s)" : "écrasement ε"
            titreY: s.es.effet === "epaisseur" ? "σ / σ fin de charge" : "σ (MPa)"
            series: {
                const ref = s.es.effet === "epaisseur" ? Etat.piece.relaxation : Etat.piece.charge
                const l = [Object.assign({}, ref, { couleur: Theme.texte3, largeur: 2, pointille: s.touche })]
                if (s.touche && modifiee.pret) {
                    const m = s.es.effet === "epaisseur" ? modifiee.relaxation : modifiee.charge
                    l.push(Object.assign({}, m, { couleur: Theme.domaine(s.es.domaine || "meca"), largeur: 2.4 }))
                }
                return l
            }
        }
        Texte {
            Layout.fillWidth: true
            petit: true
            secondaire: true
            text: modifiee.enCours ? "Le moteur recalcule la pièce…"
                : s.touche ? "Calcul en " + Donnees.nombre(modifiee.dureeCalcul, 2) + " s. Seule cette valeur change ; le reste du modèle et la pièce sont ceux de la référence."
                : "Faites glisser le curseur : le moteur recalcule la pièce active avec cette seule valeur changée."
        }
    }
}
