import QtQuick
import Densif

// Valeurs d'un instantané : une ligne par grandeur, colonnes face (plateau du bas), cœur, haut, couche choisie.
Column {
    id: t
    property var inst: ({})
    property var noms: []
    property int couche: -1
    readonly property var colonnes: couche >= 0 ? ["face", "cœur", "haut", "couche " + couche] : ["face (plateau)", "cœur", "haut"]
    function valeurs(nom) {
        const x = inst[nom] || []
        if (!x.length) return []
        const v = [x[0], x[Math.floor(x.length / 2)], x[x.length - 1]]
        if (couche >= 0) v.push(x[couche])
        return v
    }
    Row {
        width: t.width
        Text { width: t.width * 0.42; text: "à t = " + Donnees.nombre(t.inst.t, 1) + " s"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.DemiBold; bottomPadding: 6 }
        Repeater {
            model: t.colonnes
            Text { required property string modelData; width: t.width * 0.58 / t.colonnes.length; horizontalAlignment: Text.AlignRight; text: modelData; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; font.weight: Font.DemiBold }
        }
    }
    Rectangle { width: t.width; height: 1; color: Theme.bordureForte }
    Repeater {
        model: t.noms
        Column {
            id: ligne
            required property string modelData
            readonly property var g: Donnees.grandeur(modelData)
            readonly property int dec: Stations.decimales[modelData] !== undefined ? Stations.decimales[modelData] : 2
            width: t.width
            Row {
                width: t.width
                height: Math.max(nom.implicitHeight, 22) + 16
                Text {
                    id: nom
                    width: t.width * 0.42
                    anchors.verticalCenter: parent.verticalCenter
                    text: ligne.g.titre + (ligne.g.unite && ligne.g.unite !== "—" ? " <font color='" + Theme.texte3 + "'>(" + ligne.g.unite + ")</font>" : "")
                    textFormat: Text.StyledText
                    wrapMode: Text.WordWrap
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.tailleTexte
                }
                Repeater {
                    model: t.valeurs(ligne.modelData)
                    Text {
                        required property real modelData
                        width: t.width * 0.58 / t.colonnes.length
                        anchors.verticalCenter: parent.verticalCenter
                        horizontalAlignment: Text.AlignRight
                        text: Donnees.nombre(modelData, ligne.dec)
                        color: ligne.modelData === "TsL" || ligne.modelData === "TsH" ? (modelData > 0 ? Theme.chaleur : Theme.eau) : Theme.texte
                        font.family: Theme.police
                        font.pixelSize: Theme.tailleTexte
                        font.weight: Font.Medium
                        font.features: { "tnum": 1 }
                    }
                }
            }
            Rectangle { width: t.width; height: 1; color: Theme.bordure }
        }
    }
}
