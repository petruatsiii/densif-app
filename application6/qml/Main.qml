import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Densif

ApplicationWindow {
    id: fenetre
    property var demarrage: ({})
    width: demarrage.largeur || 1440
    height: demarrage.hauteur || 900
    minimumWidth: 1100
    minimumHeight: 700
    visible: true
    title: "densif " + Donnees.versionApplication + " · modèle " + Donnees.versionModele
    color: Theme.fond
    font.family: Theme.police
    font.pixelSize: Theme.tailleTexte

    property string ecran: "accueil"
    readonly property var ecrans: ({
        "accueil": "ecrans/Accueil.qml",
        "decouvrir": "ecrans/Decouvrir.qml",
        "parcours": "ecrans/Parcours.qml",
        "section": "ecrans/Section.qml",
        "simulateur": "ecrans/Simulateur.qml",
        "interieur": "ecrans/Interieur.qml",
        "donnees": "ecrans/Essais.qml",
        "constantes": "ecrans/Constantes.qml",
        "validation": "ecrans/Validation.qml",
        "outils": "ecrans/OutilsAvances.qml",
        "suivi": "ecrans/SuiviCalcul.qml",
        "reglages": "ecrans/Reglages.qml"
    })
    // les écrans de la barre latérale (les autres s'empilent par-dessus)
    readonly property var racines: ["accueil", "decouvrir", "parcours", "simulateur", "interieur", "donnees",
                                    "constantes", "validation", "outils", "suivi", "reglages"]

    function ouvrir(nom, cle) {
        // cibles de la recherche
        if (nom === "constante") { nom = "constantes" }
        else if (nom === "glossaire") { nom = "section"; cle = "glossaire_des_symboles" }
        else if (nom === "sources") { nom = "section"; cle = "sources" }
        else if (nom === "essai") { nom = "donnees" }
        if (!ecrans[nom]) return
        const props = { "cle": cle === undefined ? null : cle }
        if (racines.indexOf(nom) >= 0) {
            ecran = nom
            pile.replace(null, ecrans[nom], props)
        } else if (nom === "section" && pile.currentItem && pile.currentItem.idSection !== undefined) {
            pile.replace(pile.currentItem, ecrans[nom], props)
        } else {
            pile.push(ecrans[nom], props)
        }
    }
    function retour() { if (pile.depth > 1) pile.pop() }

    Connections {
        target: Etat
        function onOuvrir(e, c) { fenetre.ouvrir(e, c) }
    }

    Shortcut { sequences: ["Ctrl+K", StandardKey.Find]; onActivated: recherche.ouvrir() }
    Shortcut { sequence: "Alt+Left"; onActivated: fenetre.retour() }
    Shortcut { sequences: ["Ctrl+=", "Ctrl++", StandardKey.ZoomIn]; onActivated: Etat.setEchelle(Theme.echelle + 0.05) }
    Shortcut { sequences: ["Ctrl+-", StandardKey.ZoomOut]; onActivated: Etat.setEchelle(Theme.echelle - 0.05) }
    Shortcut { sequence: "Ctrl+0"; onActivated: Etat.setEchelle(1.0) }

    Rectangle {
        id: racine
        anchors.fill: parent
        color: Theme.fond
    RowLayout {
        anchors.fill: parent
        spacing: 0
        BarreLaterale {
            id: barre
            Layout.fillHeight: true
            Layout.preferredWidth: 84
            courant: pile.currentItem && pile.currentItem.idSection !== undefined ? "parcours" : fenetre.ecran
            onChoisi: (nom) => fenetre.ouvrir(nom)
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            BarreHaute {
                Layout.fillWidth: true
                z: 1   // sans carte graphique, Qt ne rogne pas les dessins vectoriels qui défilent dessous
                onRechercher: recherche.ouvrir()
                retourPossible: pile.depth > 1
                onRetour: fenetre.retour()
            }
            StackView {
                id: pile
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                pushEnter: Transition {
                    ParallelAnimation {
                        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.duree; easing.type: Easing.OutCubic }
                        NumberAnimation { property: "y"; from: 14; to: 0; duration: Theme.duree; easing.type: Easing.OutCubic }
                    }
                }
                pushExit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } }
                popEnter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.duree } }
                popExit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } }
                replaceEnter: pushEnter
                replaceExit: pushExit
            }
        }
    }

    }

    FenetreRecherche { id: recherche; anchors.fill: parent }

    // Écran d'attente : la pièce active est calculée avant d'ouvrir le premier écran
    Rectangle {
        id: attente
        anchors.fill: parent
        color: Theme.fond
        visible: opacity > 0
        opacity: (Etat.piece.pret || !Donnees.charge) && pile.depth > 0 ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: 250 } }
        Column {
            anchors.centerIn: parent
            spacing: 18
            width: 420
            Rectangle {
                width: 56; height: 56; radius: 14; color: Theme.marque
                anchors.horizontalCenter: parent.horizontalCenter
                Text { anchors.centerIn: parent; text: "d6"; color: "white"; font.family: Theme.policeTitre; font.pixelSize: 24; font.weight: Font.Bold }
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: Donnees.charge ? "Calcul de la pièce active…" : Donnees.erreur
                color: Theme.texte
                font.family: Theme.police
                font.pixelSize: Theme.tailleSousTitre
                wrapMode: Text.WordWrap
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                visible: Donnees.charge
                text: Etat.essai.etiquette ? Etat.essai.etiquette + " (" + Etat.code + ")" : ""
                color: Theme.texte2
                font.family: Theme.police
                font.pixelSize: Theme.tailleTexte
            }
            Rectangle {
                visible: Donnees.charge
                width: parent.width; height: 4; radius: 2; color: Theme.bordure
                Rectangle { width: parent.width * Etat.piece.avancement; height: 4; radius: 2; color: Theme.chaleur }
            }
        }
    }

    Component.onCompleted: {
        // --capture ecran[=cle][@défilement]:fichier.png
        const cap = String(demarrage.capture || "")
        const nomCap = cap.split("@")[0].split("=")[0]
        const cleCap = cap.split("@")[0].split("=")[1]
        ouvrir(ecrans[nomCap] ? nomCap : "accueil", cleCap)
        if (demarrage.capture) {
            Etat.setSombre(!!demarrage.sombre)
            capteur.start()
        }
        if (Etat.verifierMisesAJour) MiseAJour.verifierApplication()
    }
    // Capture d'écran (--capture ecran:fichier.png) : attend que la pièce soit calculée puis enregistre la fenêtre
    Timer {
        id: capteur
        interval: 500
        repeat: true
        property int essais: 0
        onTriggered: {
            essais++
            if ((Etat.piece.pret && !Etat.piece.enCours && essais > 4) || essais > 120) {
                stop()
                const d = parseInt(String(fenetre.demarrage.capture).split("@")[1] || "0")
                if (d > 0 && pile.currentItem && pile.currentItem.contentY !== undefined)
                    pile.currentItem.contentY = Math.min(d, Math.max(0, pile.currentItem.contentHeight - pile.currentItem.height))
                racine.grabToImage(function (r) {
                    r.saveToFile(fenetre.demarrage.fichier)
                    Qt.quit()
                })
            }
        }
    }
}
