import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// L'intérieur de la pièce : une grandeur, couche par couche, à chaque instant de l'essai (carte temps × épaisseur),
// puis la coupe écrasée et le profil à l'instant choisi. Tout vient des instantanés du moteur.
Ecran {
    id: e
    chemin: "Tester le modèle"
    question: "L'intérieur de la pièce"
    introduction: "Chaque colonne de la carte est un instant de l'essai, chaque ligne une couche (plateau du bas en bas). Cliquez la carte pour choisir un instant : la coupe montre alors la pièce écrasée, couche par couche."
    readonly property Simu s: Etat.simulation
    readonly property var choix: [
        { nom: "T", palette: "chaleur" }, { nom: "M", palette: "eau" }, { nom: "Mmoy", palette: "eau" }, { nom: "aw", palette: "eau" },
        { nom: "TsL", palette: "divergent", centre: true }, { nom: "TsH", palette: "divergent", centre: true },
        { nom: "logTau", palette: "meca" }, { nom: "Ew", palette: "bois" }, { nom: "sys", palette: "bois" },
        { nom: "s_c", palette: "bois" }, { nom: "x", palette: "bois" }, { nom: "eps", palette: "meca" },
        { nom: "rho", palette: "bois" }, { nom: "retrait", palette: "eau" },
        { nom: "memoire", palette: "memoire" }, { nom: "memoire_stockee", palette: "memoire" }, { nom: "logTauFix", palette: "memoire" }
    ]
    property int k: 0
    readonly property var cfg: choix[k]
    readonly property var g: Donnees.grandeur(cfg.nom)
    readonly property var champ: s.pret ? s.champ(cfg.nom) : ({})
    property int indice: 0
    property int couche: -1
    readonly property var inst: s.pret ? s.instantane(indice) : ({})
    readonly property int dec: Stations.decimales[cfg.nom] !== undefined ? Stations.decimales[cfg.nom] : 2
    Connections {
        target: e.s
        function onResultatChange() { e.indice = e.s.indiceFinCharge() }
    }
    Component.onCompleted: if (s.pret) indice = s.indiceFinCharge()

    entete: Text {
        text: Etat.libreActif ? "Simulation libre du simulateur" : "Pièce active : " + (Etat.essai.etiquette || "")
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.tailleTexte
    }

    Flow {
        width: parent.width
        spacing: 6
        Repeater {
            model: e.choix
            AbstractButton {
                id: puce
                required property var modelData
                required property int index
                readonly property var gg: Donnees.grandeur(modelData.nom)
                height: Theme.px(32)
                width: lib.implicitWidth + 26
                focusPolicy: Qt.StrongFocus
                Accessible.name: gg.titre
                onClicked: e.k = index
                background: Rectangle {
                    radius: height / 2
                    color: puce.index === e.k ? Theme.encre : puce.hovered ? Theme.survol : Theme.surface
                    border.color: puce.visualFocus ? Theme.eau : Theme.bordure
                }
                contentItem: Text {
                    id: lib
                    text: puce.gg.titre
                    textFormat: Text.StyledText
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: puce.index === e.k ? Theme.inverse : Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.taillePetit
                }
            }
        }
    }

    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 10
            RowLayout {
                width: parent.width
                Text {
                    text: e.g.titre + (e.g.unite && e.g.unite !== "—" ? " (" + e.g.unite + ")" : "")
                    textFormat: Text.StyledText
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.px(16)
                    font.weight: Font.DemiBold
                }
                Item { Layout.fillWidth: true }
                Echelle {
                    Layout.preferredWidth: 260
                    palette: e.cfg.palette
                    centre: !!e.cfg.centre
                    vMin: carte.vMinEffectif
                    vMax: carte.vMaxEffectif
                    decimales: e.dec > 1 ? 2 : e.dec
                    unite: e.g.unite === "—" ? "" : e.g.unite
                }
            }
            Item {
                width: parent.width
                height: 30
                Repeater {   // phases au-dessus de la carte
                    model: e.s.pret ? e.s.phases : []
                    Item {
                        required property var modelData
                        readonly property real x0: carte.x + carte.pixelT(modelData.debut)
                        readonly property real x1: carte.x + carte.pixelT(modelData.fin)
                        x: x0
                        width: Math.max(1, x1 - x0)
                        height: 30
                        Rectangle { width: 1; height: 30; color: Theme.bordureForte }
                        Text {
                            x: 5; y: 6
                            visible: implicitWidth + 8 < parent.width
                            text: modelData.nom
                            color: Theme.texte2
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                        }
                    }
                }
            }
            Row {
                width: parent.width
                spacing: 8
                Column {
                    width: 70
                    height: carte.height
                    Text { text: "plateau\ndu haut"; color: Theme.texte3; font.family: Theme.police; font.pixelSize: Theme.px(11) }
                    Item { width: 1; height: carte.height - 56 }
                    Text { text: "plateau\ndu bas"; color: Theme.texte3; font.family: Theme.police; font.pixelSize: Theme.px(11) }
                }
                Carte {
                    id: carte
                    width: parent.width - 78
                    height: 300
                    champ: e.champ
                    palette: e.cfg.palette
                    centre: !!e.cfg.centre
                    sombre: Theme.sombre
                    vMin: NaN
                    vMax: NaN
                    Rectangle {
                        x: e.s.pret ? carte.pixelT(e.inst.t || 0) - 1 : 0
                        width: 2
                        height: parent.height
                        color: Theme.encre
                        border.color: Theme.surface
                    }
                    MouseArea {
                        anchors.fill: parent
                        onPressed: (m) => e.indice = e.s.indiceTemps(carte.tempsPixel(m.x))
                        onPositionChanged: (m) => { if (pressed) e.indice = e.s.indiceTemps(carte.tempsPixel(Math.max(0, Math.min(width - 1, m.x)))) }
                    }
                }
            }
            Texte {
                width: parent.width
                petit: true
                secondaire: true
                text: "Axe horizontal : les instants enregistrés (" + e.s.nInstantanes + "), dans l'ordre ; les pas sont plus serrés pendant la charge que pendant le maintien. Les traits marquent le début de chaque phase."
            }
        }
    }

    RowLayout {
        width: parent.width
        spacing: 22
        Cadre {
            Layout.preferredWidth: 300
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 10
                Surtitre { text: "La coupe à cet instant" }
                Coupe {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 170
                    height: 320
                    valeurs: e.inst[e.cfg.nom] || []
                    hauteurs: e.inst.h || []
                    e0: e.s.resume.e0 || 20
                    palette: e.cfg.palette
                    centre: !!e.cfg.centre
                    vMin: carte.vMinEffectif
                    vMax: carte.vMaxEffectif
                    choisie: e.couche
                    onCoucheChoisie: (i) => e.couche = (e.couche === i ? -1 : i)
                }
                Text {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    text: "épaisseur " + Donnees.nombre(e.inst.epaisseur, 2) + " mm sur " + Donnees.nombre(e.s.resume.e0, 2) + " mm"
                    color: Theme.texte2
                    font.family: Theme.police
                    font.pixelSize: Theme.taillePetit
                }
            }
        }
        Cadre {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: "Profil dans l'épaisseur" }
                Graphique {
                    width: parent.width
                    height: 260
                    titreX: "position dans l'épaisseur initiale (mm), plateau du bas à gauche"
                    titreY: e.g.titre + (e.g.unite && e.g.unite !== "—" ? " (" + e.g.unite + ")" : "")
                    lectureSurvol: false
                    series: [{ x: e.inst.z || [], y: e.inst[e.cfg.nom] || [], couleur: Theme.domaine(e.g.domaine), largeur: 2.2, zone: true }]
                    marqueurs: e.couche >= 0 && e.inst.z ? [{ x: e.inst.z[e.couche], y: (e.inst[e.cfg.nom] || [])[e.couche], couleur: Theme.eau, texte: "couche " + e.couche, plein: true }] : []
                }
                CurseurTemps {
                    width: parent.width
                    piece: e.s
                    indice: e.indice
                    onIndiceChoisi: (i) => e.indice = i
                }
                TableauValeurs {
                    width: parent.width
                    inst: e.inst
                    noms: [e.cfg.nom, "T", "M", "eps", "rho"].filter((n, i, a) => a.indexOf(n) === i)
                    couche: e.couche
                }
            }
        }
    }
}
