import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Densif

// L'intuition d'une station (coupe animée, profil dans l'épaisseur, phrase de lecture, curseur de temps) et
// « pour la pièce active » (ce que la station reçoit, calcule, transmet, avec les valeurs du moteur).
RowLayout {
    id: r
    property int station: 0
    property var cfg: ({})
    property var chaine: null
    property real largeur: 1200
    readonly property Simu piece: Etat.piece
    property int indice: 0
    property int couche: -1
    readonly property var inst: piece.pret ? piece.instantane(indice) : ({})
    readonly property var resume: piece.resume
    readonly property var grandeur: Donnees.grandeur(cfg.grandeur || "T")
    readonly property var champ: piece.pret ? piece.champ(cfg.grandeur || "T") : ({})
    width: largeur
    spacing: 22

    function v(nom) {
        const x = inst[nom] || []
        if (!x.length) return { face: NaN, coeur: NaN, haut: NaN }
        return { face: x[0], coeur: x[Math.floor(x.length / 2)], haut: x[x.length - 1], couche: r.couche >= 0 ? x[r.couche] : NaN }
    }
    function indiceInitial() {
        if (!piece.pret) return 0
        switch (cfg.instant) {
        case "debut": return 0
        case "mi": return piece.indiceMiCharge()
        case "fin": return piece.indiceFinCharge()
        case "derniere": return piece.nInstantanes - 1
        case "finMaintien": {
            const ph = piece.phases.filter(p => p.nom === "maintien")
            return ph.length ? piece.indiceTemps(ph[ph.length - 1].fin) : piece.nInstantanes - 1
        }
        }
        return 0
    }
    Component.onCompleted: indice = indiceInitial()
    Connections {
        target: r.piece
        function onResultatChange() { r.indice = Math.min(r.indiceInitial(), r.piece.nInstantanes - 1) }
    }
    readonly property real vMin: cfg.echelleFixe === "T" ? Math.min(Etat.essai.Tinit || 20, champ.min || 0) : (champ.min || 0)
    readonly property real vMax: cfg.echelleFixe === "T" ? Math.max(Etat.essai.T || 130, champ.max || 1) : (champ.max || 1)
    readonly property real tFinCharge: {
        const ph = piece.phases.filter(p => p.nom === "charge")
        return ph.length ? ph[ph.length - 1].fin : 0
    }

    // ---------------------------------------------------------------------------------------------------------
    Cadre {
        Layout.fillWidth: true
        Layout.preferredWidth: 3
        Layout.alignment: Qt.AlignTop
        marge: 26
        Column {
            width: parent.width
            spacing: 14
            Surtitre { text: "L'intuition" }
            Titre { niveau: 2; text: r.cfg.titre || ""; width: parent.width }
            Row {
                width: parent.width
                spacing: 18
                Column {
                    spacing: 6
                    Coupe {
                        width: 150
                        height: 300
                        valeurs: r.inst[r.cfg.grandeur] || []
                        hauteurs: r.inst.h || []
                        e0: r.resume.e0 || 20
                        palette: r.cfg.palette || "chaleur"
                        centre: !!r.cfg.centre
                        vMin: r.vMin
                        vMax: r.vMax
                        choisie: r.couche
                        onCoucheChoisie: (i) => r.couche = (r.couche === i ? -1 : i)
                    }
                    Text {
                        width: 150
                        horizontalAlignment: Text.AlignHCenter
                        text: (r.inst.h || []).length + " couches · " + Donnees.nombre(r.inst.epaisseur, 2) + " mm"
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                    }
                    Echelle {
                        width: 150
                        palette: r.cfg.palette || "chaleur"
                        centre: !!r.cfg.centre
                        vMin: r.vMin
                        vMax: r.vMax
                        decimales: (Stations.decimales[r.cfg.grandeur] || 0) > 1 ? 2 : 0
                        unite: r.grandeur.unite === "—" ? "" : r.grandeur.unite
                    }
                }
                Column {
                    width: parent.width - 168
                    spacing: 6
                    Text {
                        text: (r.cfg.profils || []).map(n => { const g = Donnees.grandeur(n); return g.titre + (g.unite && g.unite !== "—" ? " (" + g.unite + ")" : "") }).join(" · ")
                        textFormat: Text.StyledText
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                        font.weight: Font.Medium
                    }
                    Graphique {
                        width: parent.width
                        height: r.cfg.graphe ? 200 : 300
                        titreX: "position dans l'épaisseur initiale (mm), plateau du bas à gauche"
                        yLog: !!r.cfg.yLog
                        lectureSurvol: false
                        lignesH: r.cfg.zero ? [{ y: 0, couleur: Theme.texte3, texte: "↑ caoutchoutique · ↓ vitreux" }] : []
                        series: (r.cfg.profils || []).map((n, k) => ({
                            x: r.inst.z || [], y: r.inst[n] || [],
                            couleur: k === 0 ? Theme.domaine(Donnees.grandeur(n).domaine) : Theme.meca,
                            largeur: 2.2, pointille: k > 0, zone: k === 0 && !r.cfg.yLog
                        }))
                        marqueurs: {
                            const z = r.inst.z || [], y = r.inst[(r.cfg.profils || ["T"])[0]] || []
                            if (!z.length) return []
                            const m = [{ x: z[0], y: y[0], couleur: Theme.texte, texte: "face" },
                                       { x: z[Math.floor(z.length / 2)], y: y[Math.floor(z.length / 2)], couleur: Theme.chaleur, texte: "cœur", plein: true }]
                            if (r.couche >= 0) m.push({ x: z[r.couche], y: y[r.couche], couleur: Theme.eau, texte: "couche " + r.couche, plein: true })
                            return m
                        }
                    }
                    Loader {
                        width: parent.width
                        active: !!r.cfg.graphe
                        visible: active
                        sourceComponent: GrapheStation { station: r.station; type: r.cfg.graphe; inst: r.inst; tFinCharge: r.tFinCharge }
                    }
                    Loader {
                        active: !!r.cfg.alveoles
                        visible: active
                        sourceComponent: Alveoles { x_ecrasement: r.couche >= 0 ? r.v("x").couche : r.v("x").coeur; legende: r.couche >= 0 ? "couche " + r.couche : "cœur" }
                    }
                }
            }
            Rectangle {
                width: parent.width
                height: lecture.implicitHeight + 28
                radius: Theme.rayonPetit
                color: Theme.surface2
                border.color: Theme.bordure
                Texte {
                    id: lecture
                    x: 16; y: 14
                    width: parent.width - 32
                    text: r.piece.pret && r.cfg.lecture ? r.cfg.lecture(r.v, r.inst, r.resume) : ""
                }
            }
            CurseurTemps {
                width: parent.width
                piece: r.piece
                indice: r.indice
                onIndiceChoisi: (i) => r.indice = i
            }
        }
    }

    // ---------------------------------------------------------------------------------------------------------
    Cadre {
        Layout.fillWidth: true
        Layout.preferredWidth: 2
        Layout.alignment: Qt.AlignTop
        marge: 26
        Column {
            width: parent.width
            spacing: 14
            Surtitre { text: "Pour la pièce active" }
            Titre { niveau: 2; text: "Ce que la station reçoit, calcule, transmet"; width: parent.width }
            Repeater {
                model: r.chaine ? [["Reçoit", r.chaine.recoit], ["Calcule", r.chaine.calcule], ["Transmet", r.chaine.transmet]] : []
                Row {
                    required property var modelData
                    spacing: 12
                    Surtitre { width: 86; text: modelData[0]; topPadding: 3 }
                    Texte { width: r.width * 0.4 - 52 - 98; text: modelData[1] || "" }
                }
            }
            Item { width: 1; height: 4 }
            TableauValeurs {
                width: parent.width
                inst: r.inst
                noms: r.cfg.table || []
                couche: r.couche
            }
            Texte {
                width: parent.width
                secondaire: true
                petit: true
                text: "Valeurs du moteur, couche par couche (face = couche posée sur le plateau du bas). Glisser le temps ou cliquer une couche de la coupe."
            }
        }
    }
}
