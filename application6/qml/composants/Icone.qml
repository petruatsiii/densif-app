import QtQuick
import QtQuick.Controls.impl

// Icône monochrome (ressources/icones/<nom>.svg), teintée par « couleur ».
IconImage {
    property string nom: "info"
    property color couleur: "black"
    property int taille: 20
    source: "qrc:/qt/qml/Densif/ressources/icones/" + nom + ".svg"
    color: couleur
    sourceSize: Qt.size(taille, taille)
    width: taille
    height: taille
}
