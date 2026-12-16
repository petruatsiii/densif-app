import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Densif

// Une station du parcours (question, intuition, pièce active, lois, essai, précédente / suivante) ou une page
// transversale du document du modèle (le problème, hypothèses, constantes ajustées, limites, glossaire, sources).
Ecran {
    id: e
    readonly property string idSection: cle || "station0"
    readonly property var section: idSection === "hypotheses" ? pageHypotheses() : Donnees.section(idSection)
    readonly property bool estStation: section.station !== undefined && section.station !== null
    readonly property int n: estStation ? section.station : -1
    readonly property var blocs: section.blocs || []
    // (les objets venus du C++ sont des copies : on repère l'intro et la chaîne par leur indice)
    readonly property int iIntro: blocs.slice(0, 2).findIndex(b => b.type === "texte" && !b.titre && b.html)
    readonly property var intro: iIntro >= 0 ? blocs[iIntro] : null
    readonly property var chaine: blocs.find(b => b.type === "chaine") || null
    readonly property var reste: blocs.filter((b, i) => i !== iIntro && b.type !== "chaine" && !(b.type === "texte" && !b.html && !b.titre))
    readonly property var cfg: estStation ? Stations.config(n) : ({})

    chemin: estStation ? "" : "Parcours · page"
    question: estStation ? (section.question || "").charAt(0).toUpperCase() + (section.question || "").slice(1)
                         : (section.titre || "")
    introduction: intro && estStation ? intro.html : ""
    Component.onCompleted: if (estStation) Etat.marquerVue(n)

    function pageHypotheses() {
        const lignes = Donnees.sources.filter(s => s.statut === "PROP" || s.statut === "HYP")
        return {
            id: "hypotheses", titre: "Hypothèses du modèle", station: null,
            blocs: [
                { type: "texte", html: "Ce que le modèle suppose sans que la littérature le donne tel quel : les <b>propositions</b> (PROP) et les <b>hypothèses</b> (HYP) du tableau des sources (section 17 du document du modèle). Chacune est rattachée à la station où elle agit. Les mesures qui les trancheraient sont listées dans la page « Limites connues »." },
                { type: "tableau", entetes: ["Objet", "Station", "Source ou raison", "Statut"],
                  lignes: lignes.map(s => [s.objet, s.station, s.source, s.statut]) }
            ]
        }
    }

    // ---- Stations : progression -------------------------------------------------------------------------
    Row {
        visible: e.estStation
        spacing: 16
        ChaineStations {
            compacte: true
            active: e.n
            width: 420
            height: 52
            onChoisie: (i) => Etat.ouvrir("section", "station" + i)
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: "Parcours · station " + e.n + " sur 10 · " + (e.section.nom || "")
            color: Theme.texte2
            font.family: Theme.police
            font.pixelSize: Theme.tailleTexte
        }
    }

    // ---- Intuition et pièce active ------------------------------------------------------------------------
    Loader {
        width: parent.width
        active: e.estStation
        visible: active
        sourceComponent: IntuitionStation { station: e.n; cfg: e.cfg; chaine: e.chaine; largeur: e.largeurUtile }
    }

    // ---- Les lois et le détail ------------------------------------------------------------------------------
    Cadre {
        visible: e.reste.length > 0
        width: parent.width
        marge: 28
        Column {
            width: parent.width
            spacing: 16
            Item {
                visible: e.estStation
                width: parent.width
                height: sl.implicitHeight
                Surtitre { id: sl; text: Etat.niveau === 0 ? "Pour en savoir plus" : "Les lois et le détail" }
                Texte {
                    anchors.right: parent.right
                    secondaire: true
                    petit: true
                    width: implicitWidth
                    wrapMode: Text.NoWrap
                    text: Etat.niveau === 0 ? "niveau « Découvrir » : sans équation"
                        : e.reste.filter(b => b.type === "loi").length + " loi(s) · " + (Etat.niveau >= 2 ? "dépliées" : "repliées par défaut")
                }
            }
            Texte {
                visible: !e.estStation && e.intro
                width: Math.min(parent.width, 980)
                text: e.intro ? e.intro.html : ""
            }
            Repeater {
                model: e.reste.filter(b => !((e.idSection === "glossaire_des_symboles" || e.idSection === "sources") && b.type === "tableau")).filter(b => Etat.niveau > 0 || !e.estStation || (b.type !== "loi" && b.type !== "equation" && b.type !== "termes")).filter(b => !e.estStation || b.type !== "termes" || !!b.titre)
                BlocDocument {
                    required property var modelData
                    bloc: modelData
                    largeur: modelData.type === "loi" || modelData.type === "tableau" ? parent.width : Math.min(parent.width, 980)
                }
            }
        }
    }

    // ---- Essaie ---------------------------------------------------------------------------------------------
    Loader {
        width: parent.width
        active: e.estStation && e.cfg.essai !== undefined
        visible: active
        sourceComponent: EssaiStation { cfg: e.cfg; largeur: e.largeurUtile }
    }

    // ---- Glossaire, sources ---------------------------------------------------------------------------------
    Loader {
        width: parent.width
        active: e.idSection === "glossaire_des_symboles"
        visible: active
        sourceComponent: PageGlossaire { width: e.largeurUtile }
    }
    Loader {
        width: parent.width
        active: e.idSection === "sources"
        visible: active
        sourceComponent: PageSources { width: e.largeurUtile }
    }

    // ---- Précédente / suivante ------------------------------------------------------------------------------
    Item {
        visible: e.estStation
        width: parent.width
        height: 50
        Bouton {
            visible: e.n > 0
            icone: "fleche_gauche"
            text: (e.n - 1) + " · " + ((Donnees.stations[e.n - 1] || {}).nom || "")
            onClicked: Etat.ouvrir("section", "station" + (e.n - 1))
        }
        Bouton {
            anchors.right: parent.right
            visible: e.n < 9
            genre: "plein"
            icone: "fleche_droite"
            iconeApres: true
            text: (e.n + 1) + " · " + ((Donnees.stations[e.n + 1] || {}).nom || "")
            onClicked: Etat.ouvrir("section", "station" + (e.n + 1))
        }
    }
}
