import QtQuick
import QtQuick.Layouts
import Densif

// Accueil : le modèle en une minute, la chaîne des dix stations, trois portes.
Ecran {
    id: e
    readonly property Simu piece: Etat.piece
    readonly property int iMi: piece.pret ? piece.indiceMiCharge() : -1
    readonly property var etatMi: piece.pret ? piece.instantane(iMi) : ({})
    readonly property var tMi: piece.pret ? piece.valeursEn(iMi, "T") : ({})
    readonly property var stationReprise: Donnees.stations[Etat.derniereStation] || {}

    Item {
        width: parent.width
        height: Math.max(phrase.implicitHeight, reprise.implicitHeight) + 12
        Column {
            id: phrase
            width: parent.width - reprise.width - 40
            spacing: 18
            Surtitre { text: "Le modèle en une minute" }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                textFormat: Text.StyledText
                color: Theme.texte
                font.family: Theme.policeTitre
                font.pixelSize: Theme.tailleGrand
                font.weight: Font.DemiBold
                font.letterSpacing: -0.8
                lineHeight: 1.12
                text: "Le bois <font color='" + Theme.chaleur + "'>chauffe de l'extérieur</font>, se <font color='" + Theme.bois
                      + "'>ramollit</font> là où il est chaud et <font color='" + Theme.eau + "'>humide</font>, les cellules s'y <font color='"
                      + Theme.meca + "'>écrasent</font>, puis le maintien fige une partie de la forme."
            }
        }
        Cadre {
            id: reprise
            anchors.right: parent.right
            width: 420
            marge: 26
            Column {
                width: parent.width
                spacing: 12
                Surtitre { text: Etat.vues.length ? "Reprendre le parcours" : "Commencer le parcours" }
                Text {
                    text: "Station " + Etat.derniereStation + " · " + (e.stationReprise.nom || "")
                    color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleSousTitre; font.weight: Font.DemiBold
                }
                Rectangle {
                    width: parent.width; height: 5; radius: 2.5; color: Theme.bordure
                    Rectangle { width: parent.width * Etat.vues.length / 10; height: 5; radius: 2.5; color: Theme.encre }
                }
                Texte { width: parent.width; secondaire: true; text: Etat.vues.length + " station" + (Etat.vues.length > 1 ? "s" : "") + " vue" + (Etat.vues.length > 1 ? "s" : "") + " sur 10 · aucun ordre imposé" }
                Bouton { genre: "lien"; text: "Ouvrir la station " + Etat.derniereStation; icone: "fleche_droite"; iconeApres: true; onClicked: Etat.ouvrir("section", "station" + Etat.derniereStation) }
            }
        }
    }

    Cadre {
        width: parent.width
        marge: 32
        implicitHeight: 420
        RowLayout {
            anchors.fill: parent
            spacing: 40
            Column {
                Layout.preferredWidth: 260
                Layout.fillHeight: true
                spacing: 14
                Surtitre { text: "La pièce active, à mi-charge" }
                Coupe {
                    width: 230
                    height: 270
                    valeurs: e.etatMi.T || []
                    hauteurs: e.etatMi.h || []
                    e0: Etat.essai.e0 || 20
                    palette: "chaleur"
                    vMin: Etat.essai.Tinit || 20
                    vMax: Etat.essai.T || 130
                }
                Texte {
                    width: 230
                    horizontalAlignment: Text.AlignHCenter
                    secondaire: true
                    text: e.tMi.face !== undefined ? "face " + Donnees.nombre(e.tMi.face, 0) + " °C · cœur " + Donnees.nombre(e.tMi.coeur, 0) + " °C · t = " + Donnees.nombre(e.etatMi.t, 0) + " s" : ""
                }
            }
            Column {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 6
                Item {
                    width: parent.width
                    height: tc.implicitHeight
                    Titre { id: tc; niveau: 2; text: "Dix stations, une chaîne" }
                    Texte { anchors.right: parent.right; width: parent.width - tc.implicitWidth - 24; horizontalAlignment: Text.AlignRight; secondaire: true; text: "Chaque station reçoit, calcule, transmet. Cliquer une station pour l'ouvrir." }
                }
                ChaineStations {
                    width: parent.width
                    height: 300
                    onChoisie: (i) => Etat.ouvrir("section", "station" + i)
                }
                Texte {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    secondaire: true
                    text: e.piece.pret ? "≈ " + e.piece.resume.nPasCharge + " pas pendant la charge, " + e.piece.resume.nPas + " pour tout l'essai" : ""
                }
                Row {
                    spacing: 22
                    topPadding: 8
                    Legende { couleur: Theme.chaleur; texte: "chaleur"; point: true }
                    Legende { couleur: Theme.eau; texte: "eau"; point: true }
                    Legende { couleur: Theme.bois; texte: "bois, paroi, cellules"; point: true }
                    Legende { couleur: Theme.meca; texte: "mécanique"; point: true }
                }
            }
        }
    }

    Row {
        width: parent.width
        spacing: 24
        Repeater {
            model: [
                { icone: "decouvrir", couleur: Theme.chaleur, titre: "Découvrir", texte: "Quatre réglages, une pièce qui s'écrase sous vos yeux, et la prévision face à la mesure la plus proche. Sans équation.", action: "Écraser une pièce", ecran: "decouvrir", cle: null },
                { icone: "parcours", couleur: Theme.encre, titre: "Suivre le parcours", texte: "Station par station : l'intuition, les vraies valeurs de la pièce active, puis les lois avec leur source et leur statut.", action: "Continuer à la station " + Etat.derniereStation, ecran: "section", cle: "station" + Etat.derniereStation },
                { icone: "simulateur", couleur: Theme.meca, titre: "Tester le modèle", texte: "Simulateur libre, constantes et briques, validation croisée, outils avancés. Pour aller au bout des chiffres.", action: "Ouvrir le simulateur", ecran: "simulateur", cle: null }
            ]
            Cadre {
                id: porte
                required property var modelData
                required property int index
                width: (parent.width - 48) / 3
                marge: 28
                border.color: index === 1 ? Theme.encre : Theme.bordure
                border.width: index === 1 ? 1.5 : 1
                Column {
                    width: parent.width
                    spacing: 12
                    Rectangle {
                        width: 46; height: 46; radius: 10
                        color: porte.modelData.couleur
                        Icone { anchors.centerIn: parent; nom: porte.modelData.icone; taille: 24; couleur: Theme.inverse }
                    }
                    Titre { niveau: 2; text: porte.modelData.titre; topPadding: 8 }
                    Texte { width: parent.width; secondaire: true; text: porte.modelData.texte; height: Theme.px(64) }
                    Bouton { genre: "lien"; text: porte.modelData.action; icone: "fleche_droite"; iconeApres: true; onClicked: Etat.ouvrir(porte.modelData.ecran, porte.modelData.cle) }
                }
            }
        }
    }
}
