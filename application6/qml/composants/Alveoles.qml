import QtQuick
import QtQuick.Shapes
import Densif

// Nid d'abeilles schématique d'une couche : chaque rangée de cellules s'aplatit selon l'écrasement x du moteur
// (x = 0 : cellules intactes ; x = 1 : parois en contact). Les rangées s'écrasent l'une après l'autre.
Column {
    id: a
    property real x_ecrasement: 0
    property string legende: ""
    spacing: 6
    readonly property int rangs: 4
    readonly property int colonnes: 7
    readonly property real largeurCellule: 34
    readonly property real hauteurCellule: 30
    function xRang(k) { return Math.max(0, Math.min(1, x_ecrasement * rangs - (rangs - 1 - k))) }
    function hRang(k) { return hauteurCellule * (1 - 0.82 * xRang(k)) }
    Text {
        text: "Cellules de la couche (" + a.legende + ") · écrasement x = " + Donnees.nombre(a.x_ecrasement, 2)
        color: Theme.texte2
        font.family: Theme.police
        font.pixelSize: Theme.taillePetit
    }
    Item {
        width: a.colonnes * a.largeurCellule + a.largeurCellule / 2
        height: a.rangs * a.hauteurCellule + 4
        Repeater {
            model: a.rangs
            Item {
                id: rang
                required property int index
                // les rangées flambent l'une après l'autre : la rangée k s'écrase entre x = k/n et (k+1)/n
                readonly property real xr: a.xRang(index)
                readonly property real h: a.hRang(index)
                y: {
                    let s = parent.height
                    for (let k = a.rangs - 1; k >= index; --k) s -= a.hRang(k)
                    return s
                }
                width: parent.width
                height: h
                Repeater {
                    model: a.colonnes
                    Shape {
                        id: cellule
                        required property int index
                        readonly property real w: a.largeurCellule - 4
                        readonly property real hh: rang.h - 2
                        x: index * a.largeurCellule + (rang.index % 2) * a.largeurCellule / 2
                        width: a.largeurCellule
                        height: rang.h
                        ShapePath {
                            strokeColor: Theme.bois
                            strokeWidth: 1.6
                            fillColor: Qt.rgba(Theme.bois.r, Theme.bois.g, Theme.bois.b, 0.08 + 0.3 * rang.xr)
                            startX: 2 + cellule.w / 2; startY: 1
                            PathLine { x: 2 + cellule.w; y: 1 + cellule.hh * 0.28 }
                            PathLine { x: 2 + cellule.w; y: 1 + cellule.hh * 0.72 }
                            PathLine { x: 2 + cellule.w / 2; y: 1 + cellule.hh }
                            PathLine { x: 2; y: 1 + cellule.hh * 0.72 }
                            PathLine { x: 2; y: 1 + cellule.hh * 0.28 }
                            PathLine { x: 2 + cellule.w / 2; y: 1 }
                        }
                    }
                }
            }
        }
    }
}
