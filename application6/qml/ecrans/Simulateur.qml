import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import Densif

// Simulateur : la pièce active telle quelle, ou des conditions et un protocole libres. Le moteur recalcule à
// chaque réglage ; les chiffres clés, σ(ε), la relaxation et la remontée se comparent à la mesure quand elle existe.
Ecran {
    id: e
    chemin: "Tester le modèle"
    question: "Simulateur"
    introduction: "Partez d'une pièce mesurée, changez ses conditions ou son protocole, et regardez ce que prévoit le moteur. Les constantes du modèle se règlent dans l'écran « Constantes »."
    readonly property Simu s: Etat.simulation
    readonly property var r: s.resume
    readonly property var ess: Etat.essai
    property bool protocoleLibre: Etat.libre.segments.length > 0
    property string message: ""

    function cond(cle, defaut) {
        const c = Etat.libre.conditions
        return c[cle] !== undefined ? c[cle] : defaut
    }
    function regler(cle, v) {
        const c = Object.assign({}, Etat.libre.conditions)
        if (Object.keys(c).length === 0)  // on part des conditions de la pièce active
            Object.assign(c, { M0: e.ess.M0, rho0: e.ess.rho0, e0: e.ess.e0, T: e.ess.T, Tinit: e.ess.Tinit, v: e.ess.v,
                               tMaintien: e.ess.tMaintien, taux: e.ess.taux || 0.6, L0: e.ess.L0, W0: e.ess.W0 })
        c[cle] = v
        c.nom = "libre"
        Etat.libre.conditions = c
        Etat.libreActif = true
    }
    function revenir() {
        Etat.libre.conditions = ({})
        Etat.libre.segments = []
        Etat.libreActif = false
    }
    function protocoleDepuisPiece() {
        return s.phases.map(p => {
            switch (p.type) {
            case 0: return { type: "pose", duree_s: p.duree }
            case 1: return { type: "charge", taux: p.taux, vitesse_mm_min: p.vitesse }
            case 2: return { type: "maintien", duree_s: p.duree }
            case 3: return { type: "remontee", vitesse_mm_min: p.vitesse, force_N: p.force }
            case 4: return { type: "force", force_N: p.force, duree_s: p.duree }
            default: return { type: "sortie", duree_s: p.duree }
            }
        })
    }

    entete: Segmente {
        options: ["Pièce active", "Conditions libres"]
        courant: Etat.libreActif ? 1 : 0
        onChoisi: (i) => { if (i === 0) e.revenir(); else e.regler("M0", e.cond("M0", e.ess.M0)) }
    }

    RowLayout {
        width: parent.width
        spacing: 22

        // ---- Réglages ----------------------------------------------------------------------------------------
        Cadre {
            Layout.preferredWidth: Math.min(420, e.largeurUtile * 0.32)
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 16
                Surtitre { text: Etat.libreActif ? "Conditions libres" : "Pièce active" }
                Text {
                    width: parent.width
                    text: Etat.libreActif ? "Partie de " + (e.ess.etiquette || "") : (e.ess.etiquette || "")
                    wrapMode: Text.WordWrap
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.px(15)
                    font.weight: Font.DemiBold
                }
                Repeater {
                    model: [
                        { cle: "M0", libelle: "Humidité initiale M0", unite: "%", de: 0, a: 30, d: 1, dom: "eau", ref: e.ess.M0 },
                        { cle: "T", libelle: "Température des plateaux", unite: "°C", de: 20, a: 220, d: 0, dom: "chaleur", ref: e.ess.T },
                        { cle: "Tinit", libelle: "Température initiale de la pièce", unite: "°C", de: 10, a: 150, d: 0, dom: "chaleur", ref: e.ess.Tinit },
                        { cle: "v", libelle: "Vitesse de charge", unite: "mm/min", de: 1, a: 200, d: 1, dom: "meca", ref: e.ess.v, log: true },
                        { cle: "taux", libelle: "Taux de compression visé", unite: "", de: 0.1, a: 0.75, d: 2, dom: "meca", ref: e.ess.taux || 0.6 },
                        { cle: "tMaintien", libelle: "Durée du maintien", unite: "min", de: 0, a: 60, d: 1, dom: "bois", ref: e.ess.tMaintien },
                        { cle: "rho0", libelle: "Masse volumique anhydre", unite: "kg/m³", de: 250, a: 550, d: 0, dom: "bois", ref: e.ess.rho0 },
                        { cle: "e0", libelle: "Épaisseur initiale e0", unite: "mm", de: 5, a: 40, d: 2, dom: "bois", ref: e.ess.e0 }
                    ]
                    Curseur {
                        required property var modelData
                        width: parent.width
                        libelle: modelData.libelle
                        unite: modelData.unite
                        domaine: modelData.dom
                        de: modelData.de
                        a: modelData.a
                        log: !!modelData.log
                        decimales: modelData.d
                        valeur: e.cond(modelData.cle, modelData.ref)
                        enabled: !(e.protocoleLibre && (modelData.cle === "v" || modelData.cle === "taux" || modelData.cle === "tMaintien"))
                        opacity: enabled ? 1 : 0.45
                        onValide: (v) => e.regler(modelData.cle, v)
                    }
                }
                Rectangle { width: parent.width; height: 1; color: Theme.bordure }
                RowLayout {
                    width: parent.width
                    Surtitre { text: "Protocole" }
                    Item { Layout.fillWidth: true }
                    Switch {
                        id: interrupteur
                        text: "libre"
                        checked: e.protocoleLibre
                        font.family: Theme.police
                        onToggled: {
                            if (checked) { Etat.libre.segments = e.protocoleDepuisPiece(); if (!Etat.libreActif) e.regler("M0", e.cond("M0", e.ess.M0)) }
                            else Etat.libre.segments = []
                        }
                    }
                }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: e.protocoleLibre ? "Le moteur exécute la liste ci-dessous telle quelle. La vitesse, le taux et le maintien se règlent dans les segments."
                                           : "Protocole standard de la presse : pose, charge, maintien, remontée, suivi sous force, sortie (config/projet.json)."
                }
                EditeurProtocole {
                    visible: e.protocoleLibre
                    width: parent.width
                    segments: Etat.libre.segments
                    onChange: (l) => { Etat.libre.segments = l }
                }
                Bouton {
                    visible: Etat.libreActif
                    genre: "contour"
                    icone: "retour"
                    text: "Revenir à la pièce active"
                    onClicked: e.revenir()
                }
            }
        }

        // ---- Résultats ---------------------------------------------------------------------------------------
        Column {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 18
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 12
                    RowLayout {
                        width: parent.width
                        Surtitre { text: "Protocole calculé" }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: e.s.enCours ? "calcul… " + Math.round(e.s.avancement * 100) + " %"
                                : e.s.erreur ? e.s.erreur
                                : e.s.pret ? e.r.nPas + " pas · " + Donnees.nombre(e.s.dureeCalcul, 2) + " s de calcul" : ""
                            color: e.s.erreur ? Theme.erreur : Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                        }
                    }
                    FriseProtocole { width: parent.width; phases: e.s.phases }
                }
            }
            Row {
                width: parent.width
                spacing: 18
                readonly property real l: (width - 36) / 3
                readonly property real hCle: Math.max(children[0].implicitHeight, children[1].implicitHeight, children[2].implicitHeight)
                ChiffreCle {
                    width: parent.l
                    height: parent.hCle
                    titre: "contrainte en fin de charge"
                    valeur: e.s.pret ? Donnees.nombre(e.r.sigmaFinCharge, 2) : "—"
                    unite: "MPa"
                    detail: e.r.sigmaFinChargeMesure !== undefined && e.r.sigmaFinChargeMesure !== null && e.r.mesureMemePiece
                            ? "mesure : " + Donnees.nombre(e.r.sigmaFinChargeMesure, 2) + " MPa" : "pas de mesure pour ces conditions"
                }
                ChiffreCle {
                    width: parent.l
                    height: parent.hCle
                    titre: "épaisseur après ouverture"
                    valeur: e.s.pret && e.r.eApres !== null ? Donnees.nombre(e.r.eApres, 2) : "—"
                    unite: "mm"
                    detail: e.r.eApresMesure !== undefined && e.r.eApresMesure !== null && e.r.mesureMemePiece
                            ? "mesure : " + Donnees.nombre(e.r.eApresMesure, 2) + " mm (pied à coulisse)" : "e0 = " + Donnees.nombre(e.r.e0, 2) + " mm"
                }
                ChiffreCle {
                    width: parent.l
                    height: parent.hCle
                    titre: "reste écrasé"
                    valeur: e.s.pret && e.r.resteEcrase !== null ? Donnees.nombre(e.r.resteEcrase, 1) : "—"
                    unite: "%"
                    detail: e.r.resteEcraseMesure !== undefined && e.r.resteEcraseMesure !== null && e.r.mesureMemePiece
                            ? "mesure : " + Donnees.nombre(e.r.resteEcraseMesure, 1) + " %" : "de l'épaisseur initiale, après ouverture"
                }
            }
            Row {
                width: parent.width
                spacing: 18
                Cadre {
                    width: (parent.width - 18) / 2
                    Column {
                        width: parent.width
                        spacing: 8
                        Surtitre { text: "Charge : contrainte et écrasement" }
                        Row {
                            spacing: 16
                            Legende { couleur: Theme.prevision; texte: "prévision" }
                            Legende { visible: !!e.s.chargeMesure.x; couleur: Theme.mesure; texte: "mesure " + (e.r.mesureCode || "") + (e.r.mesureMemePiece ? "" : " (la plus proche)") }
                        }
                        Graphique {
                            width: parent.width
                            height: 260
                            titreX: "écrasement ε"
                            titreY: "σ (MPa)"
                            series: {
                                const l = []
                                if (e.s.chargeMesure.x) l.push(Object.assign({}, e.s.chargeMesure, { couleur: Theme.mesure, largeur: 2 }))
                                if (e.s.charge.x) l.push(Object.assign({}, e.s.charge, { couleur: Theme.prevision, largeur: 2.4 }))
                                return l
                            }
                            formatLecture: (x) => "ε = " + Donnees.nombre(x, 3) + " · σ = " + Donnees.nombre(courbe.valeurSerie(series.length - 1, x), 2) + " MPa"
                        }
                    }
                }
                Cadre {
                    width: (parent.width - 18) / 2
                    Column {
                        width: parent.width
                        spacing: 8
                        Surtitre { text: "Maintien : relaxation" }
                        Row {
                            spacing: 16
                            Legende { couleur: Theme.prevision; texte: "prévision" }
                            Legende { visible: !!e.s.relaxationMesure.x; couleur: Theme.mesure; texte: "mesure" }
                        }
                        Graphique {
                            width: parent.width
                            height: 260
                            titreX: "temps de maintien (s)"
                            titreY: "σ / σ fin de charge"
                            yMin: 0
                            series: {
                                const l = []
                                if (e.s.relaxationMesure.x) l.push(Object.assign({}, e.s.relaxationMesure, { couleur: Theme.mesure, largeur: 2 }))
                                if (e.s.relaxation.x) l.push(Object.assign({}, e.s.relaxation, { couleur: Theme.prevision, largeur: 2.4 }))
                                return l
                            }
                            formatLecture: (x) => "t = " + Donnees.nombre(x, 0) + " s · σ/σ₀ = " + Donnees.nombre(courbe.valeurSerie(series.length - 1, x), 3)
                        }
                    }
                }
            }
            Cadre {
                width: parent.width
                visible: !!e.s.suivi.x
                Column {
                    width: parent.width
                    spacing: 8
                    Surtitre { text: "Ouverture : remontée de la pièce sous " + Donnees.nombre(Donnees.projet.forceSuivi || 0, 0) + " N" }
                    Row {
                        spacing: 16
                        Legende { couleur: Theme.prevision; texte: "prévision" }
                        Legende { visible: !!e.s.suiviMesure.x; couleur: Theme.mesure; texte: "mesure" }
                    }
                    Graphique {
                        width: parent.width
                        height: 200
                        titreX: "temps après ouverture (s)"
                        titreY: "remontée (mm)"
                        series: {
                            const l = []
                            if (e.s.suiviMesure.x) l.push(Object.assign({}, e.s.suiviMesure, { couleur: Theme.mesure, largeur: 2 }))
                            if (e.s.suivi.x) l.push(Object.assign({}, e.s.suivi, { couleur: Theme.prevision, largeur: 2.4 }))
                            return l
                        }
                    }
                }
            }
            Flow {
                width: parent.width
                spacing: 12
                Bouton { genre: "plein"; icone: "interieur"; text: "Voir l'intérieur"; onClicked: Etat.ouvrir("interieur", null) }
                Bouton { icone: "suivi"; text: "Suivre le calcul pas à pas"; onClicked: Etat.ouvrir("suivi", null) }
                Bouton { icone: "telecharger"; text: "Exporter en CSV"; enabled: e.s.pret; onClicked: { dialogue.pdf = false; dialogue.open() } }
                Bouton { icone: "telecharger"; text: "Exporter en PDF"; enabled: e.s.pret; onClicked: { dialogue.pdf = true; dialogue.open() } }
                Text {
                    height: 36
                    verticalAlignment: Text.AlignVCenter
                    text: e.message
                    color: Theme.texte2
                    font.family: Theme.police
                    font.pixelSize: Theme.taillePetit
                }
            }
        }
    }

    FileDialog {
        id: dialogue
        property bool pdf: false
        fileMode: FileDialog.SaveFile
        currentFolder: Exports.dossierDocuments()
        nameFilters: pdf ? ["PDF (*.pdf)"] : ["CSV (*.csv)"]
        defaultSuffix: pdf ? "pdf" : "csv"
        selectedFile: Exports.dossierDocuments() + "/densif_" + (Etat.libreActif ? "libre" : Etat.code) + (pdf ? ".pdf" : ".csv")
        onAccepted: {
            const err = pdf ? Exports.pdfSimulation(e.s, selectedFile) : Exports.csvSimulation(e.s, selectedFile)
            e.message = err ? err : "Enregistré : " + Exports.cheminLocal(selectedFile)
        }
    }
}
