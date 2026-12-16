import QtQuick
import Densif

// Surtitre en capitales espacées.
Text {
    color: Theme.texte2
    font.family: Theme.police
    font.pixelSize: Theme.tailleSurtitre
    font.weight: Font.DemiBold
    font.letterSpacing: 1.3
    font.capitalization: Font.AllUppercase
    wrapMode: Text.WordWrap
}
