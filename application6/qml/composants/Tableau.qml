import QtQuick
import QtQuick.Controls.Basic
import Densif

// Tableau simple (au plus 8 colonnes visibles ; au-delà, il défile horizontalement).
Flickable {
    id: t
    property var entetes: []
    property var lignes: []
    property var largeurs: []      // facultatif : largeur relative de chaque colonne
    property bool texteRiche: true
    readonly property int nCol: entetes.length
    readonly property real largeurTable: Math.max(width, nCol * 130 * (nCol > 8 ? 1 : 0))
    function largeurCol(i) {
        if (largeurs.length === nCol) {
            let s = 0
            for (let k = 0; k < nCol; ++k) s += largeurs[k]
            return largeurTable * largeurs[i] / s
        }
        return largeurTable / Math.max(nCol, 1)
    }
    height: contenu.height
    contentWidth: largeurTable
    contentHeight: contenu.height
    clip: true
    flickableDirection: Flickable.HorizontalFlick
    boundsBehavior: Flickable.StopAtBounds
    interactive: largeurTable > width
    ScrollBar.horizontal: ScrollBar { policy: t.largeurTable > t.width ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
    Column {
        id: contenu
        width: t.largeurTable
        Row {
            Repeater {
                model: t.entetes
                Text {
                    required property string modelData
                    required property int index
                    width: t.largeurCol(index)
                    padding: 8
                    text: modelData
                    textFormat: Text.RichText
                    wrapMode: Text.WordWrap
                    color: Theme.texte2
                    font.family: Theme.police
                    font.pixelSize: Theme.taillePetit
                    font.weight: Font.DemiBold
                }
            }
        }
        Rectangle { width: parent.width; height: 1; color: Theme.bordureForte }
        Repeater {
            model: t.lignes
            Column {
                id: ligne
                required property var modelData
                width: contenu.width
                Row {
                    Repeater {
                        model: ligne.modelData
                        Text {
                            required property var modelData
                            required property int index
                            width: t.largeurCol(index)
                            padding: 8
                            text: t.texteRiche ? Theme.liens(modelData) : String(modelData === undefined || modelData === null ? "" : modelData)
                            textFormat: t.texteRiche ? Text.RichText : Text.PlainText
                            wrapMode: Text.WordWrap
                            color: Theme.texte
                            linkColor: Theme.eau
                            font.family: Theme.police
                            font.pixelSize: Theme.tailleTexte
                            onLinkActivated: (u) => Qt.openUrlExternally(u)
                        }
                    }
                }
                Rectangle { width: parent.width; height: 1; color: Theme.bordure }
            }
        }
    }
}
