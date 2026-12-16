import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Lancement d'un calcul long (Outils) : bouton, avancement, message, journal, annulation.
Column {
    id: p
    property string tache: ""
    property string libelle: ""
    property string description: ""
    property string duree: ""
    property var options: ({})
    readonly property bool actif: Outils.enCours && Outils.tache === tache
    readonly property var resultat: Outils.resultats[tache]
    spacing: 10
    RowLayout {
        width: p.width
        spacing: 12
        Column {
            Layout.fillWidth: true
            spacing: 3
            Text { text: p.libelle; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.px(15); font.weight: Font.DemiBold }
            Texte { width: parent.width; petit: true; secondaire: true; text: p.description + (p.duree ? " Durée : " + p.duree + "." : "") }
        }
        Bouton {
            visible: !p.actif
            genre: "plein"
            icone: "lecture"
            enabled: !Outils.enCours
            text: p.resultat ? "Relancer" : "Lancer"
            onClicked: Outils.lancer(p.tache, p.options)
        }
        Bouton { visible: p.actif; icone: "fermer"; text: "Annuler"; onClicked: Outils.annuler() }
    }
    Rectangle {
        visible: p.actif
        width: p.width; height: 6; radius: 3; color: Theme.bordure
        Rectangle { width: parent.width * Outils.avancement; height: 6; radius: 3; color: Theme.chaleur }
    }
    Text {
        visible: p.actif || (Outils.tache === p.tache && Outils.message !== "")
        width: p.width
        elide: Text.ElideRight
        text: Outils.message
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
    }
    Rectangle {
        visible: (p.actif || Outils.tache === p.tache) && Outils.journal.length > 0
        width: p.width
        height: Math.min(140, journal.contentHeight + 16)
        radius: 6
        color: Theme.surface2
        border.color: Theme.bordure
        ListView {
            id: journal
            anchors.fill: parent
            anchors.margins: 8
            clip: true
            model: Outils.journal
            onCountChanged: positionViewAtEnd()
            delegate: Text {
                required property string modelData
                width: journal.width
                text: modelData
                elide: Text.ElideRight
                color: Theme.texte2
                font.family: Theme.policeMono
                font.pixelSize: Theme.px(11)
            }
        }
    }
    Text {
        visible: !!p.resultat && !p.actif
        text: p.resultat ? "Dernier résultat : " + p.resultat.nPieces + " pièces, " + Donnees.nombre(p.resultat.duree, 1) + " s"
              + (p.resultat.nModifications ? ", avec " + p.resultat.nModifications + " constante(s) modifiée(s)" : ", constantes de référence") : ""
        color: Theme.texte3
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
    }
}
