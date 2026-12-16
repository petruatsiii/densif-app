import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Découvrir : quatre réglages, une pièce qui s'écrase sous vos yeux, et la prévision face à la pièce mesurée
// la plus proche. Sans équation ; tous les chiffres viennent du moteur.
Ecran {
    id: e
    chemin: "Découvrir"
    question: "Écrasez une pièce de peuplier"
    introduction: "Réglez l'humidité du bois, la température des plateaux, la vitesse de la presse et la compression. Le moteur calcule la pièce couche par couche, puis on la compare à la pièce mesurée la plus proche."
    property real humidite: Etat.essai.M0 || 12
    property real temperature: Etat.essai.T || 130
    property real v: Etat.essai.v || 20
    property real taux: 0.6
    readonly property string proche: Donnees.plusProche(humidite, temperature, v, 5)
    readonly property var mesure: Donnees.essaiInfo(proche)
    readonly property var r: sim.resume
    property int indice: 0
    readonly property var inst: sim.pret ? sim.instantane(indice) : ({})
    readonly property real dl: Donnees.projet.demiLargeur || 0.25

    Simu {
        id: sim
        code: e.proche
        instantanes: true
        delai: 200
        conditions: ({ M0: e.humidite, T: e.temperature, v: e.v, taux: e.taux, tMaintien: 5, nom: "découverte" })
        onResultatChange: { e.indice = 0; film.restart() }
    }
    Timer {
        id: film
        interval: 30
        repeat: true
        onTriggered: {
            const pas = Math.max(1, Math.round(sim.nInstantanes / 200))
            if (e.indice + pas >= sim.nInstantanes - 1) { e.indice = sim.nInstantanes - 1; stop() }
            else e.indice += pas
        }
    }

    RowLayout {
        width: parent.width
        spacing: 22
        Cadre {
            Layout.preferredWidth: 400
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 22
                Surtitre { text: "Vos réglages" }
                Curseur {
                    width: parent.width
                    libelle: "Humidité du bois"; unite: "%"; domaine: "eau"; de: 2; a: 25; decimales: 1
                    valeur: e.humidite
                    legendeMilieu: "sec ← → humide"
                    onValide: (x) => e.humidite = x
                }
                Curseur {
                    width: parent.width
                    libelle: "Température des plateaux"; unite: "°C"; domaine: "chaleur"; de: 100; a: 200; decimales: 0; pas: 5
                    valeur: e.temperature
                    onValide: (x) => e.temperature = x
                }
                Curseur {
                    width: parent.width
                    libelle: "Vitesse de la presse"; unite: "mm/min"; domaine: "meca"; de: 2; a: 100; decimales: 0; log: true
                    valeur: e.v
                    onValide: (x) => e.v = x
                }
                Curseur {
                    width: parent.width
                    libelle: "Compression (part de l'épaisseur)"; unite: "%"; domaine: "bois"; de: 30; a: 70; decimales: 0; pas: 1
                    valeur: e.taux * 100
                    onValide: (x) => e.taux = x / 100
                }
                Texte {
                    width: parent.width
                    petit: true
                    secondaire: true
                    text: "La pièce part des dimensions et de la densité de la pièce mesurée la plus proche de vos réglages, " + (e.mesure.code || "") + ". Maintien sous presse : 5 min."
                }
            }
        }
        Cadre {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 18
                RowLayout {
                    width: parent.width
                    spacing: 30
                    Column {
                        spacing: 8
                        Coupe {
                            width: 190
                            height: 340
                            valeurs: e.inst.T || []
                            hauteurs: e.inst.h || []
                            e0: e.r.e0 || 20
                            palette: "chaleur"
                            vMin: e.mesure.Tinit || 20
                            vMax: e.temperature
                        }
                        Echelle { width: 190; palette: "chaleur"; vMin: e.mesure.Tinit || 20; vMax: e.temperature; unite: "°C" }
                        Text {
                            width: 190
                            horizontalAlignment: Text.AlignHCenter
                            text: sim.pret ? "t = " + Donnees.nombre(e.inst.t, 0) + " s · " + e.inst.nomSegment : sim.enCours ? "calcul…" : ""
                            color: Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                        }
                        Bouton { anchors.horizontalCenter: parent.horizontalCenter; icone: "lecture"; text: "Revoir"; enabled: sim.pret; onClicked: { e.indice = 0; film.restart() } }
                    }
                    Column {
                        Layout.fillWidth: true
                        spacing: 16
                        ChiffreCle {
                            width: parent.width
                            titre: "épaisseur à la sortie de la presse"
                            valeur: sim.pret && e.r.eApres !== null ? Donnees.nombre(e.r.eApres, 1) : "…"
                            unite: "mm ± " + Donnees.nombre(e.dl, 2)
                            detail: sim.pret ? "au lieu de " + Donnees.nombre(e.r.e0, 1) + " mm avant la presse" : ""
                        }
                        ChiffreCle {
                            width: parent.width
                            titre: "pièce mesurée la plus proche : " + (e.mesure.code || "")
                            valeur: e.mesure.eApres !== null && e.mesure.eApres !== undefined ? Donnees.nombre(e.mesure.eApres, 1) : "—"
                            unite: "mm"
                            detail: e.mesure.etiquette || ""
                        }
                        Texte {
                            width: parent.width
                            text: {
                                if (!sim.pret) return ""
                                const f = sim.valeursEn(sim.indiceFinCharge(), "T"), m = sim.valeursEn(sim.indiceFinCharge(), "M")
                                return "À la fin de l'écrasement, la face posée sur le plateau est à <b>" + Donnees.nombre(f.face, 0) + " °C</b> et le cœur à <b>"
                                    + Donnees.nombre(f.coeur, 0) + " °C</b> : la chaleur n'a pas eu le temps de traverser. Le cœur garde "
                                    + Donnees.nombre(m.coeur, 1) + " % d'humidité, la face n'en a plus que " + Donnees.nombre(m.face, 1) + " %. "
                                    + "La presse a dû pousser jusqu'à <b>" + Donnees.nombre(e.r.sigmaFinCharge, 1) + " MPa</b>."
                            }
                        }
                    }
                }
                Row {
                    spacing: 16
                    Legende { couleur: Theme.prevision; texte: "votre pièce (moteur)" }
                    Legende { couleur: Theme.mesure; texte: "pièce mesurée " + (e.mesure.code || "") }
                }
                Graphique {
                    width: parent.width
                    height: 230
                    titreX: "écrasement (part de l'épaisseur)"
                    titreY: "force par surface (MPa)"
                    series: {
                        const l = []
                        if (sim.chargeMesure.x) l.push(Object.assign({}, sim.chargeMesure, { couleur: Theme.mesure, largeur: 2 }))
                        if (sim.charge.x) l.push(Object.assign({}, sim.charge, { couleur: Theme.prevision, largeur: 2.4 }))
                        return l
                    }
                    curseurX: e.inst.typeSegment === 1 && e.r.e0 ? e.inst.u / e.r.e0 : NaN
                }
                Flow {
                    width: parent.width
                    spacing: 12
                    Bouton { genre: "plein"; icone: "parcours"; text: "Comprendre pourquoi : le parcours"; onClicked: Etat.ouvrir("parcours", null) }
                    Bouton { icone: "donnees"; text: "Voir la pièce " + (e.mesure.code || ""); onClicked: Etat.ouvrir("donnees", e.proche) }
                }
            }
        }
    }
}
