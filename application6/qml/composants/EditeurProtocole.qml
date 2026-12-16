import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Protocole libre : une liste de segments (pose, charge, maintien, remontée, force, sortie) et leurs paramètres.
// Le moteur exécute la liste telle quelle ; rien n'est calculé ici.
Column {
    id: ed
    property var segments: []
    signal change(var segments)
    spacing: 8
    readonly property var types: ["pose", "charge", "maintien", "remontee", "force", "sortie"]
    readonly property var noms: ["pose", "charge", "maintien", "remontée", "force", "sortie"]
    readonly property var champs: ({
        "pose": [["duree_s", "durée (s)"]],
        "charge": [["taux", "taux visé (course / e0)"], ["vitesse_mm_min", "vitesse (mm/min)"]],
        "maintien": [["duree_s", "durée (s)"]],
        "remontee": [["vitesse_mm_min", "vitesse (mm/min)"], ["force_N", "force d'arrêt (N)"]],
        "force": [["force_N", "force (N)"], ["duree_s", "durée (s)"]],
        "sortie": [["duree_s", "durée (s)"]]
    })
    readonly property var defauts: ({
        "pose": { type: "pose", duree_s: 35 }, "charge": { type: "charge", taux: 0.6, vitesse_mm_min: 20 },
        "maintien": { type: "maintien", duree_s: 300 }, "remontee": { type: "remontee", vitesse_mm_min: 20, force_N: 200 },
        "force": { type: "force", force_N: 200, duree_s: 60 }, "sortie": { type: "sortie", duree_s: 10 }
    })
    function modifier(i, cle, v) {
        const s = JSON.parse(JSON.stringify(segments))
        s[i][cle] = v
        change(s)
    }
    function retirer(i) { const s = JSON.parse(JSON.stringify(segments)); s.splice(i, 1); change(s) }
    function ajouter(t) { const s = JSON.parse(JSON.stringify(segments)); s.push(JSON.parse(JSON.stringify(defauts[t]))); change(s) }
    function monter(i) {
        if (i <= 0) return
        const s = JSON.parse(JSON.stringify(segments)); const a = s[i]; s[i] = s[i - 1]; s[i - 1] = a; change(s)
    }

    Repeater {
        model: ed.segments
        Rectangle {
            id: ligne
            required property var modelData
            required property int index
            width: ed.width
            height: rl.implicitHeight + 14
            radius: Theme.rayonPetit
            color: Theme.survol
            RowLayout {
                id: rl
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 8 }
                spacing: 8
                Text {
                    Layout.preferredWidth: 70
                    text: (ligne.index + 1) + ". " + ed.noms[Math.max(0, ed.types.indexOf(ligne.modelData.type))]
                    color: Theme.texte
                    font.family: Theme.police
                    font.pixelSize: Theme.taillePetit
                    font.weight: Font.DemiBold
                }
                Repeater {
                    model: ed.champs[ligne.modelData.type] || []
                    TextField {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.minimumWidth: 60
                        text: String(ligne.modelData[modelData[0]])
                        validator: DoubleValidator { bottom: 0; locale: "C" }
                        font.family: Theme.police
                        font.pixelSize: Theme.taillePetit
                        color: Theme.texte
                        ToolTip.visible: hovered
                        ToolTip.text: modelData[1]
                        placeholderText: modelData[1]
                        background: Rectangle { radius: 6; color: Theme.surface; border.color: Theme.bordure }
                        onEditingFinished: if (acceptableInput) ed.modifier(ligne.index, modelData[0], Number(text))
                    }
                }
                Bouton { genre: "lien"; icone: "chevron_droite"; aide: "Monter"; visible: ligne.index > 0; rotation: -90; onClicked: ed.monter(ligne.index) }
                Bouton { genre: "lien"; icone: "fermer"; aide: "Retirer ce segment"; onClicked: ed.retirer(ligne.index) }
            }
        }
    }
    Flow {
        width: ed.width
        spacing: 6
        Text { text: "Ajouter :"; color: Theme.texte2; font.family: Theme.police; font.pixelSize: Theme.taillePetit; height: 28; verticalAlignment: Text.AlignVCenter }
        Repeater {
            model: ed.types
            Bouton { required property int index; required property var modelData; text: ed.noms[index]; onClicked: ed.ajouter(modelData) }
        }
    }
}
