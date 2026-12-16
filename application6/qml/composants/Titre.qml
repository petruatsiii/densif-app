import QtQuick
import Densif

// Titre d'un écran : la question, en une phrase.
Text {
    property int niveau: 1        // 1 écran, 2 carte, 3 sous-partie
    color: Theme.texte
    font.family: niveau === 1 ? Theme.policeTitre : Theme.police
    font.pixelSize: niveau === 1 ? Theme.tailleTitre : niveau === 2 ? Theme.tailleSousTitre : Theme.px(15)
    font.weight: niveau === 1 ? Font.DemiBold : Font.DemiBold
    font.letterSpacing: niveau === 1 ? -0.4 : 0
    wrapMode: Text.WordWrap
    textFormat: Text.StyledText
    lineHeight: niveau === 1 ? 1.1 : 1.15
}
