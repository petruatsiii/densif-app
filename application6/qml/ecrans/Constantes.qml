import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Densif

// Les constantes du modèle (config/), groupées par brique, avec leur statut et leur source. Les changer recalcule
// la pièce active ; la référence reste celle du fichier (modèle de référence) et se rétablit d'un clic.
Ecran {
    id: e
    chemin: "Tester le modèle"
    question: "Constantes et options"
    introduction: "Chaque constante avec sa valeur de référence, son statut (LIT, DER, CAL, PROP, HYP, MES) et sa source. Un changement s'applique à toutes les simulations de l'application, pas aux fichiers du modèle."
    property string filtre: ""
    property string groupe: ""
    readonly property var tout: Donnees.constantes
    readonly property var groupes: {
        const vus = [], l = []
        for (const c of tout) if (vus.indexOf(c.groupe) < 0) { vus.push(c.groupe); l.push({ id: c.groupe, nom: c.nomGroupe }) }
        return l
    }
    readonly property var liste: tout.filter(c => (!groupe || c.groupe === groupe)
        && (!filtre || Recherche.normaliser(c.nom + " " + c.chemin + " " + c.source).indexOf(Recherche.normaliser(filtre)) >= 0))
    Component.onCompleted: if (cle) { filtre = String(cle); champFiltre.text = String(cle) }

    entete: RowLayout {
        spacing: 12
        Text {
            text: Donnees.nModifications === 0 ? "Valeurs de référence" : Donnees.nModifications + " modification(s) en cours"
            color: Donnees.nModifications ? Theme.chaleur : Theme.texte2
            font.family: Theme.police
            font.pixelSize: Theme.tailleTexte
            font.weight: Font.DemiBold
        }
        Bouton {
            visible: Donnees.nModifications > 0
            icone: "retour"
            text: "Tout rétablir"
            onClicked: { Donnees.reinitialiserConstantes(); Donnees.reinitialiserOptions() }
        }
    }

    RowLayout {
        width: parent.width
        spacing: 22
        // ---- Groupes, jeux, options -----------------------------------------------------------------------------
        Column {
            Layout.preferredWidth: 300
            Layout.alignment: Qt.AlignTop
            spacing: 18
            Cadre {
                width: parent.width
                marge: 14
                Column {
                    width: parent.width
                    spacing: 2
                    Repeater {
                        model: [{ id: "", nom: "Toutes les briques" }].concat(e.groupes)
                        AbstractButton {
                            id: g
                            required property var modelData
                            readonly property int n: e.tout.filter(c => !modelData.id || c.groupe === modelData.id).length
                            readonly property int nm: e.tout.filter(c => (!modelData.id || c.groupe === modelData.id) && c.modifiee).length
                            width: parent.width
                            height: Theme.px(34)
                            onClicked: e.groupe = modelData.id
                            background: Rectangle { radius: 6; color: e.groupe === g.modelData.id ? Theme.survol : g.hovered ? Theme.surface2 : "transparent" }
                            contentItem: RowLayout {
                                Text {
                                    Layout.fillWidth: true
                                    leftPadding: 8
                                    text: g.modelData.nom
                                    color: Theme.texte
                                    font.family: Theme.police
                                    font.pixelSize: Theme.tailleTexte
                                    font.weight: e.groupe === g.modelData.id ? Font.DemiBold : Font.Normal
                                }
                                Text {
                                    rightPadding: 8
                                    text: (g.nm ? g.nm + " modif. · " : "") + g.n
                                    color: g.nm ? Theme.chaleur : Theme.texte3
                                    font.family: Theme.police
                                    font.pixelSize: Theme.taillePetit
                                }
                            }
                        }
                    }
                }
            }
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 10
                    Surtitre { text: "Jeux de constantes" }
                    Texte { width: parent.width; petit: true; secondaire: true; text: "Enregistrer les valeurs modifiées sous un nom, pour y revenir plus tard." }
                    RowLayout {
                        width: parent.width
                        TextField {
                            id: nomJeu
                            Layout.fillWidth: true
                            placeholderText: "nom du jeu"
                            font.family: Theme.police
                            font.pixelSize: Theme.taillePetit
                            color: Theme.texte
                            placeholderTextColor: Theme.texte3
                            background: Rectangle { radius: 6; color: Theme.surface; border.color: Theme.bordure }
                        }
                        Bouton { text: "Enregistrer"; enabled: nomJeu.text.trim() !== ""; onClicked: { Donnees.sauverJeu(nomJeu.text.trim()); nomJeu.text = "" } }
                    }
                    Repeater {
                        model: Donnees.jeux
                        RowLayout {
                            required property string modelData
                            width: parent.width
                            Text { Layout.fillWidth: true; text: modelData + (Donnees.versionJeu(modelData) !== Donnees.versionModele ? " (modèle " + Donnees.versionJeu(modelData) + ")" : ""); elide: Text.ElideRight; color: Theme.texte; font.family: Theme.police; font.pixelSize: Theme.tailleTexte }
                            Bouton { genre: "lien"; text: "Charger"; onClicked: Donnees.chargerJeu(modelData) }
                            Bouton { genre: "lien"; icone: "fermer"; aide: "Supprimer ce jeu"; onClicked: Donnees.supprimerJeu(modelData) }
                        }
                    }
                }
            }
            Cadre {
                width: parent.width
                Column {
                    width: parent.width
                    spacing: 10
                    Surtitre { text: "Options du modèle" }
                    Repeater {
                        model: Donnees.options
                        Column {
                            required property var modelData
                            width: parent.width
                            spacing: 2
                            Switch {
                                width: parent.width
                                text: modelData.nom.replace(/_/g, " ")
                                checked: modelData.valeur
                                font.family: Theme.police
                                font.pixelSize: Theme.tailleTexte
                                onToggled: Donnees.setOption(modelData.nom, checked)
                            }
                            Texte {
                                width: parent.width
                                visible: !!modelData.aide
                                petit: true
                                secondaire: true
                                text: (modelData.aide || "") + (modelData.valeur !== modelData.reference ? " <b>(modifiée)</b>" : "")
                            }
                        }
                    }
                }
            }
        }

        // ---- Constantes -----------------------------------------------------------------------------------------
        Column {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 12
            TextField {
                id: champFiltre
                width: Math.min(parent.width, 460)
                placeholderText: "Chercher une constante (nom, chemin, source)…"
                font.family: Theme.police
                font.pixelSize: Theme.tailleTexte
                color: Theme.texte
                placeholderTextColor: Theme.texte3
                background: Rectangle { radius: Theme.rayonPetit; color: Theme.surface; border.color: Theme.bordure }
                onTextChanged: e.filtre = text
            }
            Repeater {
                model: e.liste
                Cadre {
                    id: carte
                    required property var modelData
                    width: parent.width
                    marge: 20
                    border.color: modelData.modifiee ? Theme.chaleur : Theme.bordure
                    readonly property bool reglable: modelData.aPlage && !modelData.fige && modelData.plageMax > modelData.plageMin
                    readonly property bool logarithmique: reglable && modelData.plageMin > 0 && modelData.plageMax / modelData.plageMin > 50
                    readonly property int dec: {
                        const v = Math.abs(modelData.reference)
                        return v === 0 ? 3 : v >= 100 ? 0 : v >= 10 ? 1 : v >= 1 ? 3 : 4
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 22
                        Column {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 5
                            spacing: 6
                            Row {
                                spacing: 8
                                Text {
                                    text: carte.modelData.nom
                                    color: Theme.texte
                                    font.family: Theme.police
                                    font.pixelSize: Theme.px(15)
                                    font.weight: Font.DemiBold
                                }
                                Statut { statut: String(carte.modelData.statut).split(/[ ;,]/)[0] || "LIT" }
                                Text {
                                    visible: !!carte.modelData.inactive
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "sans effet par défaut"
                                    color: Theme.texte3
                                    font.family: Theme.police
                                    font.pixelSize: Theme.px(11)
                                }
                                Text {
                                    visible: carte.modelData.calibree
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: "ajustée par la calibration"
                                    color: Theme.texte3
                                    font.family: Theme.police
                                    font.pixelSize: Theme.px(11)
                                }
                            }
                            Text {
                                text: carte.modelData.chemin + (carte.modelData.station >= 0 ? " · station " + carte.modelData.station : "")
                                color: Theme.texte3
                                font.family: Theme.policeMono
                                font.pixelSize: Theme.px(11)
                            }
                            Texte {
                                width: parent.width
                                petit: true
                                secondaire: true
                                text: (carte.modelData.inactive ? "<b>Sans effet avec les options par défaut</b> : " + carte.modelData.inactive + ". " : "")
                                      + (carte.modelData.source ? "Source : " + carte.modelData.source : "Source à compléter")
                                      + (carte.modelData.raison ? " — " + carte.modelData.raison : "")
                                      + (carte.modelData.remarque ? " " + carte.modelData.remarque : "")
                            }
                        }
                        Column {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 4
                            spacing: 6
                            Curseur {
                                visible: carte.reglable
                                width: parent.width
                                libelle: "valeur"
                                unite: carte.modelData.unite === "-" ? "" : carte.modelData.unite
                                domaine: "meca"
                                de: carte.modelData.plageMin
                                a: carte.modelData.plageMax
                                log: carte.logarithmique
                                decimales: carte.dec
                                valeur: carte.modelData.valeur
                                bornesVisibles: true
                                legendeMilieu: "référence " + Donnees.nombreReglage(carte.modelData.reference, carte.dec)
                                onValide: (v) => Donnees.setConstante(carte.modelData.chemin, v)
                            }
                            RowLayout {
                                visible: !carte.reglable
                                width: parent.width
                                Text {
                                    text: "valeur"
                                    color: Theme.texte2
                                    font.family: Theme.police
                                    font.pixelSize: Theme.taillePetit
                                }
                                Item { Layout.fillWidth: true }
                                TextField {
                                    Layout.preferredWidth: 140
                                    enabled: !carte.modelData.fige
                                    text: String(carte.modelData.valeur)
                                    horizontalAlignment: Text.AlignRight
                                    validator: DoubleValidator { locale: "C" }
                                    font.family: Theme.police
                                    font.pixelSize: Theme.tailleTexte
                                    color: Theme.texte
                                    background: Rectangle { radius: 6; color: Theme.surface; border.color: Theme.bordure }
                                    onEditingFinished: if (acceptableInput && Number(text) !== carte.modelData.valeur) Donnees.setConstante(carte.modelData.chemin, Number(text))
                                }
                                Text {
                                    text: carte.modelData.unite === "-" ? "" : carte.modelData.unite
                                    color: Theme.texte2
                                    font.family: Theme.police
                                    font.pixelSize: Theme.taillePetit
                                }
                            }
                            Text {
                                visible: !carte.reglable
                                text: carte.modelData.fige ? "figée par le modèle" : "pas de plage de la littérature : saisie libre"
                                color: Theme.texte3
                                font.family: Theme.police
                                font.pixelSize: Theme.px(11)
                            }
                            Bouton {
                                visible: carte.modelData.modifiee
                                genre: "lien"
                                icone: "retour"
                                text: "Rétablir " + Donnees.nombreReglage(carte.modelData.reference, carte.dec)
                                onClicked: Donnees.reinitialiserConstante(carte.modelData.chemin)
                            }
                        }
                    }
                }
            }
        }
    }
}
