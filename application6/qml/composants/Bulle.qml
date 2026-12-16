import QtQuick
import QtQuick.Controls.Basic
import Densif

// Infobulle aux couleurs du thème.
ToolTip {
    id: b
    delay: 350
    contentItem: Text {
        text: b.text
        color: Theme.inverse
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
        wrapMode: Text.WordWrap
        textFormat: Text.RichText
    }
    background: Rectangle { color: Theme.encre; radius: 6 }
}
