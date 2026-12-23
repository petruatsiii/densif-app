import QtQuick
import QtQuick.Controls.Basic
import Densif

// Un bloc du document du modèle (contenu6/parcours/document.json), mis en forme selon son type.
Loader {
    id: b
    property var bloc: ({})
    property real largeur: 600
    width: largeur
    sourceComponent: {
        switch (bloc.type) {
        case "texte": return cTexte
        case "chaine": return cChaine
        case "termes": return cTermes
        case "tableau": return cTableau
        case "equation": return cEquation
        case "liste": return cListe
        case "figure":
        case "schema": return cFigure
        case "loi": return cLoi
        }
        return null
    }

    Component {
        id: cTexte
        Column {
            width: b.largeur
            spacing: 6
            Text {
                visible: !!b.bloc.titre
                width: parent.width
                text: b.bloc.titre || ""
                textFormat: Text.RichText
                wrapMode: Text.WordWrap
                color: Theme.texte
                font.family: Theme.police
                font.pixelSize: Theme.px(15)
                font.weight: Font.DemiBold
            }
            Texte { visible: !!b.bloc.html; width: parent.width; text: Theme.liens(b.bloc.html) }
        }
    }
    Component {
        id: cChaine
        Column {
            width: b.largeur
            spacing: 6
            Repeater {
                model: [["reçoit", b.bloc.recoit], ["calcule", b.bloc.calcule], ["transmet", b.bloc.transmet]]
                Row {
                    required property var modelData
                    spacing: 12
                    Surtitre { width: 90; text: modelData[0]; topPadding: 3 }
                    Texte { width: b.largeur - 102; text: modelData[1] || "" }
                }
            }
        }
    }
    Component {
        id: cTermes
        Column {
            width: b.largeur
            Repeater {
                model: b.bloc.lignes || []
                Item {
                    id: ligne
                    required property var modelData
                    required property int index
                    width: b.largeur
                    height: Math.max(terme.implicitHeight, sens.implicitHeight) + 18
                    Rectangle { visible: ligne.index > 0; width: parent.width; height: 1; color: Theme.bordure }
                    Text {
                        id: terme
                        y: 9
                        width: 96
                        text: ligne.modelData.terme
                        textFormat: Text.RichText
                        wrapMode: Text.WordWrap
                        color: Theme.texte
                        font.family: Theme.police
                        font.pixelSize: Theme.tailleTexte
                        font.italic: true
                        font.weight: Font.Medium
                    }
                    Texte {
                        id: sens
                        y: 9
                        x: 106
                        width: parent.width - 106 - pastilles.width - 10
                        text: Theme.liens("<b>" + ligne.modelData.sens + "</b>" + (ligne.modelData.origine ? " — " + ligne.modelData.origine : ""))
                    }
                    Row {
                        id: pastilles
                        y: 9
                        anchors.right: parent.right
                        spacing: 4
                        Repeater { model: ligne.modelData.statuts || []; Statut { required property string modelData; statut: modelData } }
                    }
                }
            }
        }
    }
    Component {
        id: cTableau
        Tableau { width: b.largeur; entetes: b.bloc.entetes || []; lignes: b.bloc.lignes || [] }
    }
    Component {
        id: cEquation
        Rectangle {
            width: b.largeur
            height: img.height + 32
            radius: Theme.rayonPetit
            color: Theme.surface2
            border.color: Theme.bordure
            Image { id: naturelle; visible: false; source: img.source }
            Image {
                id: img
                anchors.centerIn: parent
                source: Donnees.urlEquation(b.bloc.id || "", Theme.sombre)
                width: Math.min(naturelle.implicitWidth * 1.5 * Theme.echelle, parent.width - 32)
                height: width * naturelle.implicitHeight / Math.max(naturelle.implicitWidth, 1)
                sourceSize.width: Math.round(width * 2)
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
        }
    }
    Component {
        id: cListe
        Column {
            width: b.largeur
            spacing: 6
            Repeater {
                model: b.bloc.elements || []
                Row {
                    required property string modelData
                    required property int index
                    spacing: 10
                    Text {
                        width: 22
                        horizontalAlignment: Text.AlignRight
                        text: b.bloc.ordonnee ? (index + 1) + "." : "•"
                        color: Theme.texte2
                        font.family: Theme.police
                        font.pixelSize: Theme.tailleTexte
                    }
                    Texte { width: b.largeur - 32; text: Theme.liens(modelData) }
                }
            }
        }
    }
    Component {
        id: cFigure
        Column {
            width: b.largeur
            spacing: 8
            Rectangle {
                width: parent.width
                height: fig.height + 24
                radius: Theme.rayonPetit
                color: "#ffffff"
                border.color: Theme.bordure
                Image {
                    id: fig
                    anchors.centerIn: parent
                    source: Donnees.urlFigure(b.bloc.image || "")
                    width: Math.min(parent.width - 24, 980)
                    height: width * sourceSize.height / Math.max(sourceSize.width, 1)
                    fillMode: Image.PreserveAspectFit
                    mipmap: true
                    smooth: true
                }
            }
            Texte { width: parent.width; secondaire: true; petit: true; text: b.bloc.legende || ""; visible: text !== "" }
        }
    }
    Component {
        id: cLoi
        Loi { width: b.largeur; loi: b.bloc }
    }
}
