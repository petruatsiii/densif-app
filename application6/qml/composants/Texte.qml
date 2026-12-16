import QtQuick
import Densif

// Texte courant (HTML simple du contenu : <b>, <i>, <sup>, <sub>, liens cliquables).
Text {
    property bool secondaire: false
    property bool petit: false
    color: secondaire ? Theme.texte2 : Theme.texte
    linkColor: Theme.eau
    font.family: Theme.police
    font.pixelSize: petit ? Theme.taillePetit : Theme.tailleTexte
    wrapMode: Text.WordWrap
    textFormat: Text.RichText
    lineHeight: 1.3
    onLinkActivated: (lien) => Qt.openUrlExternally(lien)
    HoverHandler {
        enabled: parent.hoveredLink !== ""
        cursorShape: Qt.PointingHandCursor
    }
}
