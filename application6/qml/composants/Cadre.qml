import QtQuick
import Densif

// Carte blanche aux coins de 14 px (fond crème autour).
Rectangle {
    id: c
    default property alias contenu: interieur.data
    property int marge: 28
    property alias interieur: interieur
    color: Theme.surface
    radius: Theme.rayon
    border.color: Theme.bordure
    border.width: 1
    implicitHeight: interieur.childrenRect.height + 2 * marge
    Item {
        id: interieur
        x: c.marge
        y: c.marge
        width: c.width - 2 * c.marge
        height: c.height - 2 * c.marge
    }
}
