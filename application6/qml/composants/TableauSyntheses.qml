import QtQuick
import QtQuick.Layouts
import Densif

// Synthèses d'évaluation côte à côte (une colonne par lot) : écarts quadratiques moyens prévision − mesure.
Column {
    id: t
    property var lots: []      // [{ nom, synthese }]
    spacing: 0
    readonly property var lignes: [
        ["n", "pièces", 0, ""],
        ["courbe", "courbe de charge (rms de log σ)", 3, ""],
        ["courbeBiais", "biais de la courbe (log σ)", 3, ""],
        ["maintien", "relaxation (rms de σ/σ₀)", 3, ""],
        ["eApres", "épaisseur après ouverture (rms)", 2, "mm"],
        ["eApresBiais", "biais de l'épaisseur", 2, "mm"],
        ["instantane", "retour instantané (rms)", 2, "mm"],
        ["differe", "retour différé (rms)", 2, "mm"],
        ["suivi", "remontée sous force (rms)", 2, "mm"],
        ["eau", "eau perdue contre pesées (rms)", 1, "pts"],
        ["eauBiais", "biais de l'eau perdue", 1, "pts"]
    ]
    RowLayout {
        width: t.width
        Text { Layout.fillWidth: true; Layout.preferredWidth: 3; text: ""; font.pixelSize: Theme.taillePetit }
        Repeater {
            model: t.lots
            Text {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1.4
                horizontalAlignment: Text.AlignRight
                text: modelData.nom
                wrapMode: Text.WordWrap
                color: Theme.texte2
                font.family: Theme.police
                font.pixelSize: Theme.taillePetit
                font.weight: Font.DemiBold
            }
        }
    }
    Repeater {
        model: t.lignes
        Rectangle {
            id: l
            required property var modelData
            required property int index
            width: t.width
            height: Theme.px(32)
            color: index % 2 ? "transparent" : Theme.surface2
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 6
                anchors.rightMargin: 6
                Text {
                    Layout.fillWidth: true; Layout.preferredWidth: 3
                    text: l.modelData[1] + (l.modelData[3] ? " (" + l.modelData[3] + ")" : "")
                    color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit
                }
                Repeater {
                    model: t.lots
                    Text {
                        required property var modelData
                        readonly property var v: (modelData.synthese || {})[l.modelData[0]]
                        Layout.fillWidth: true; Layout.preferredWidth: 1.4
                        horizontalAlignment: Text.AlignRight
                        text: v === undefined || v === null ? "—" : Donnees.nombre(v, l.modelData[2])
                        color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.features: { "tnum": 1 }
                    }
                }
            }
        }
    }
}
