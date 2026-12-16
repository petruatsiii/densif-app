import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import Densif

// Réglages : apparence, lecture, mises à jour (application et contenu du modèle), à propos et licences.
Ecran {
    id: e
    question: "Réglages"
    property string message: ""
    readonly property var pq: MiseAJour.paquet

    component Ligne: RowLayout {
        property alias titre: t.text
        property alias aide: a.text
        default property alias droite: zone.data
        width: parent ? parent.width : 400
        spacing: 20
        Column {
            Layout.fillWidth: true
            spacing: 3
            Text { id: t; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.px(15); font.weight: Font.DemiBold }
            Texte { id: a; width: parent.width; petit: true; secondaire: true; visible: text !== "" }
        }
        Row { id: zone; spacing: 10 }
    }

    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 22
            Surtitre { text: "Apparence et lecture" }
            Ligne {
                titre: "Thème"
                aide: "Le thème sombre garde les mêmes couleurs par domaine (chaleur, eau, bois, mécanique, mémoire), éclaircies."
                Segmente { options: ["Clair", "Sombre"]; courant: Theme.sombre ? 1 : 0; onChoisi: (i) => Etat.setSombre(i === 1) }
            }
            Ligne {
                titre: "Taille du texte"
                aide: "Agrandit tout l'affichage (raccourcis : Ctrl + et Ctrl −, Ctrl 0 pour revenir à 100 %)."
                Bouton { text: "−"; onClicked: Etat.setEchelle(Theme.echelle - 0.05) }
                Text { width: 60; height: 36; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: Math.round(Theme.echelle * 100) + " %"; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte }
                Bouton { text: "+"; onClicked: Etat.setEchelle(Theme.echelle + 0.05) }
            }
            Ligne {
                titre: "Niveau de lecture"
                aide: "Découvrir : sans équation. Comprendre : les lois repliées. Approfondir : les lois dépliées, avec leurs termes."
                Segmente { options: ["Découvrir", "Comprendre", "Approfondir"]; courant: Etat.niveau; onChoisi: (i) => Etat.setNiveau(i) }
            }
            Ligne {
                titre: "Progression dans le parcours"
                aide: Etat.vues.length + " station(s) vue(s) sur 10."
                Bouton { text: "Effacer"; onClicked: Etat.oublierProgression() }
            }
        }
    }

    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 22
            Surtitre { text: "Mises à jour" }
            Ligne {
                titre: "Application"
                aide: "Version installée : " + Donnees.versionApplication + ". " + (MiseAJour.etatApplication && MiseAJour.etatApplication !== "pas encore vérifié" ? MiseAJour.etatApplication : "La vérification interroge la page « Releases » du dépôt GitHub ; rien n'est téléchargé sans votre accord.")
                Bouton { text: "Vérifier maintenant"; onClicked: MiseAJour.verifierApplication() }
                Bouton { visible: MiseAJour.nouvelleVersion; genre: "plein"; icone: "telecharger"; text: "Télécharger " + MiseAJour.derniereVersion; onClicked: Qt.openUrlExternally(MiseAJour.urlInstallateur || MiseAJour.urlPage) }
            }
            Ligne {
                titre: "Vérifier au démarrage"
                aide: "Une requête à GitHub à chaque ouverture de l'application."
                Switch { checked: Etat.verifierMisesAJour; onToggled: Etat.setVerifier(checked) }
            }
            Rectangle { width: parent.width; height: 1; color: Theme.bordure }
            Ligne {
                titre: "Contenu du modèle"
                aide: "Contenu " + Donnees.versionContenu + " · modèle " + Donnees.versionModele + (MiseAJour.contenuUtilisateur ? " · installé par un paquet de mise à jour" : " · livré avec l'application")
                      + ". Un paquet de contenu (.zip) met à jour le modèle (constantes, essais, parcours) sans réinstaller l'application ; il est vérifié (empreintes, non-régression) avant d'être appliqué. Les données mesurées ne sont jamais modifiées par un paquet."
                Bouton { icone: "telecharger"; text: "Choisir un paquet…"; onClicked: choixPaquet.open() }
            }
            Rectangle {
                visible: !!e.pq.fichier
                width: parent.width
                height: colPaquet.implicitHeight + 28
                radius: Theme.rayonPetit
                color: Theme.surface2
                border.color: e.pq.applicable ? Theme.succes : Theme.bordure
                Column {
                    id: colPaquet
                    x: 14; y: 14
                    width: parent.width - 28
                    spacing: 6
                    Text { text: e.pq.fichier || ""; color: Theme.texte; font.family: Theme.policeMono; font.pixelSize: Theme.px(12); elide: Text.ElideMiddle; width: parent.width }
                    Texte { width: parent.width; visible: !!e.pq.erreur; text: "<font color='" + Theme.erreur + "'>" + (e.pq.erreur || "") + "</font>" }
                    Texte {
                        width: parent.width
                        visible: !e.pq.erreur
                        text: "Contenu " + (e.pq.de || "?") + " → <b>" + (e.pq.vers || "?") + "</b> (installé : " + (e.pq.actuel || "?") + ") · modèle " + (e.pq.modele || "?") + "<br>" + (e.pq.description || "")
                              + "<br>" + ((e.pq.fichiers || []).length) + " fichier(s)"
                    }
                    Repeater {
                        model: e.pq.problemes || []
                        Texte { required property var modelData; width: parent.width; petit: true; text: "<font color='" + Theme.erreur + "'>• " + modelData + "</font>" }
                    }
                    Row {
                        spacing: 10
                        Bouton { genre: "plein"; enabled: !!e.pq.applicable; text: "Appliquer le paquet"; onClicked: { const m = MiseAJour.appliquerPaquet(e.pq.fichier); e.message = m ? m : "Paquet appliqué : redémarrez l'application." } }
                    }
                }
            }
            Ligne {
                visible: MiseAJour.retourPossible || MiseAJour.contenuUtilisateur
                titre: "Revenir en arrière"
                aide: "Rétablit le contenu précédent (gardé à l'application du dernier paquet), ou celui livré avec l'application."
                Bouton { visible: MiseAJour.retourPossible; text: "Contenu précédent"; onClicked: { const m = MiseAJour.retourArriere(); e.message = m ? m : "Contenu précédent rétabli : redémarrez l'application." } }
                Bouton { visible: MiseAJour.contenuUtilisateur; text: "Contenu livré"; onClicked: { const m = MiseAJour.revenirAuContenuLivre(); e.message = m ? m : "Contenu livré rétabli : redémarrez l'application." } }
            }
            Row {
                visible: e.message !== "" || MiseAJour.redemarrageNecessaire
                spacing: 12
                Texte { text: e.message; anchors.verticalCenter: parent.verticalCenter }
                Bouton { visible: MiseAJour.redemarrageNecessaire; genre: "plein"; text: "Redémarrer"; onClicked: MiseAJour.redemarrer() }
            }
        }
    }

    Cadre {
        width: parent.width
        Column {
            width: parent.width
            spacing: 12
            Surtitre { text: "À propos" }
            Texte {
                width: Math.min(parent.width, 980)
                text: "<b>densif " + Donnees.versionApplication + "</b> — modèle 1D de densification thermo-hydro-mécanique du peuplier (travail de fin d'études, UCLouvain). "
                      + "Moteur de calcul en C++ (modèle " + Donnees.versionModele + "), interface Qt Quick. Le moteur reproduit le modèle Python de référence à 6·10⁻⁸ près sur les 72 pièces (vérification : <i>densif --non-regression</i>)."
            }
            Texte {
                width: Math.min(parent.width, 980)
                petit: true
                secondaire: true
                text: "Bibliothèques et polices : Qt " + "6.8 (LGPL v3, liée dynamiquement ; sources sur qt.io), Inter et JetBrains Mono (SIL Open Font License 1.1, textes des licences joints à l'application). "
                      + "Contenu : " + Donnees.dossierContenu
            }
            Bouton { genre: "lien"; icone: "lien"; text: "Dépôt du projet sur GitHub"; onClicked: Qt.openUrlExternally("https://github.com/petruatsiii/densif-app") }
        }
    }

    FileDialog {
        id: choixPaquet
        fileMode: FileDialog.OpenFile
        nameFilters: ["Paquet de contenu (*.zip)"]
        currentFolder: Exports.dossierDocuments()
        onAccepted: { e.message = ""; MiseAJour.examinerPaquet(selectedFile) }
    }
}
