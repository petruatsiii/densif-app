import QtQuick
import QtQuick.Controls.Basic
import Densif

// Réglage : libellé (pastille du domaine), valeur affichée, curseur (linéaire ou logarithmique), bornes.
Item {
    id: c
    property string libelle: ""
    property string unite: ""
    property string domaine: "meca"
    property real de: 0
    property real a: 1
    property real pas: 0
    property bool log: false
    property real valeur: 0
    property int decimales: 1
    property string statut: ""
    property string legendeMilieu: ""
    property bool bornesVisibles: false
    signal modifie(real v)          // pendant le glissement
    signal valide(real v)           // au relâchement
    implicitWidth: 300
    implicitHeight: colonne.implicitHeight
    Accessible.name: libelle

    function versCurseur(v) { return log ? Math.log(Math.max(v, 1e-300)) : v }
    function depuisCurseur(x) {
        let v = log ? Math.exp(x) : x
        if (pas > 0) v = Math.round(v / pas) * pas
        return v
    }
    function texteValeur(v) {
        return Donnees.nombreReglage(v, c.decimales) + (c.unite ? (c.unite === "%" ? " %" : " " + c.unite) : "")
    }

    Column {
        id: colonne
        width: parent.width
        spacing: 6
        Item {
            width: parent.width
            height: Math.max(nom.implicitHeight, boite.height)
            Row {
                spacing: 8
                anchors.verticalCenter: parent.verticalCenter
                Rectangle {
                    width: 8; height: 8; radius: 4
                    color: Theme.domaine(c.domaine)
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    id: nom
                    text: c.libelle
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.tailleTexte
                    font.weight: Font.Medium
                    textFormat: Text.StyledText
                    anchors.verticalCenter: parent.verticalCenter
                }
                Statut { visible: c.statut !== ""; statut: c.statut || "LIT"; anchors.verticalCenter: parent.verticalCenter }
            }
            Rectangle {
                id: boite
                anchors.right: parent.right
                width: v.implicitWidth + 20
                height: Theme.px(30)
                radius: 6
                color: Theme.surface2
                border.color: Theme.bordure
                Text {
                    id: v
                    anchors.centerIn: parent
                    text: c.texteValeur(glisse.pressed ? c.depuisCurseur(glisse.value) : c.valeur)
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.tailleTexte
                    font.weight: Font.DemiBold
                    font.features: { "tnum": 1 }
                }
            }
        }
        Slider {
            id: glisse
            width: parent.width
            from: c.versCurseur(c.de)
            to: c.versCurseur(c.a)
            value: c.versCurseur(c.valeur)
            live: true
            focusPolicy: Qt.StrongFocus
            stepSize: c.log ? 0 : c.pas
            Accessible.name: c.libelle
            onMoved: c.modifie(c.depuisCurseur(value))
            onPressedChanged: if (!pressed) c.valide(c.depuisCurseur(value))
            Keys.onReleased: (e) => { if (e.key === Qt.Key_Left || e.key === Qt.Key_Right) c.valide(c.depuisCurseur(value)) }
            background: Rectangle {
                x: glisse.leftPadding
                y: glisse.topPadding + glisse.availableHeight / 2 - height / 2
                width: glisse.availableWidth
                height: 4
                radius: 2
                color: Theme.bordure
                Rectangle {
                    width: glisse.visualPosition * parent.width
                    height: parent.height
                    radius: 2
                    color: Theme.encre
                }
            }
            handle: Rectangle {
                x: glisse.leftPadding + glisse.visualPosition * (glisse.availableWidth - width)
                y: glisse.topPadding + glisse.availableHeight / 2 - height / 2
                width: Theme.px(20)
                height: width
                radius: width / 2
                color: Theme.surface
                border.color: glisse.visualFocus ? Theme.eau : Theme.encre
                border.width: glisse.visualFocus ? 3 : 2
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
        Item {
            visible: c.bornesVisibles
            width: parent.width
            height: visible ? bm.implicitHeight : 0
            Text { text: Donnees.nombreReglage(c.de, c.decimales); color: Theme.texte3; font.pixelSize: Theme.taillePetit; font.family: Theme.police }
            Text { id: bm; anchors.horizontalCenter: parent.horizontalCenter; text: c.legendeMilieu; color: Theme.texte3; font.pixelSize: Theme.taillePetit; font.family: Theme.police }
            Text { anchors.right: parent.right; text: Donnees.nombreReglage(c.a, c.decimales); color: Theme.texte3; font.pixelSize: Theme.taillePetit; font.family: Theme.police }
        }
    }
}
