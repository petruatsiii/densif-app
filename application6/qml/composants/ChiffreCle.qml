import QtQuick
import Densif

// Chiffre clé : surtitre, grand nombre, unité, ligne de comparaison.
Cadre {
    id: k
    property string titre: ""
    property string valeur: "—"
    property string unite: ""
    property string detail: ""
    marge: 24
    implicitHeight: col.implicitHeight + 2 * marge
    Column {
        id: col
        width: parent.width
        spacing: 8
        Surtitre { text: k.titre; width: parent.width }
        Row {
            spacing: 6
            Text {
                text: k.valeur
                color: Theme.texte
                font.family: Theme.policeTitre
                font.pixelSize: Theme.px(36)
                font.weight: Font.DemiBold
                font.letterSpacing: -0.6
                font.features: { "tnum": 1 }
            }
            Text {
                text: k.unite
                color: Theme.texte2
                font.family: Theme.police
                font.pixelSize: Theme.px(17)
                anchors.baseline: parent.children[0].baseline
            }
        }
        Texte { text: k.detail; width: parent.width; secondaire: true; visible: text !== "" }
    }
}
