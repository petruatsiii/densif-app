import QtQuick
import QtTest
import Densif

// Chaque écran se crée sans erreur et montre quelque chose ; les stations aussi, une par une.
Item {
    id: racine
    width: 1440
    height: 900

    TestCase {
        name: "Ecrans"
        when: windowShown

        function initTestCase() {
            tryVerify(() => Etat.piece.pret, 60000, "la pièce active est calculée")
        }

        function init() {
            // une erreur JavaScript ou une liaison cassée dans un écran fait échouer le test
            failOnWarning(/ReferenceError|TypeError|Unable to assign|is not a type|Cannot read property/)
        }

        function ouvrir(fichier, cle) {
            const c = Qt.createComponent("qrc:/qt/qml/Densif/qml/ecrans/" + fichier)
            verify(c.status === Component.Ready, fichier + " : " + c.errorString())
            const o = c.createObject(racine, { width: racine.width, height: racine.height, cle: cle === undefined ? null : cle })
            verify(o !== null, fichier)
            wait(50)
            verify(o.contentHeight > 300, fichier + " : contenu de " + o.contentHeight + " px")
            o.destroy()
        }

        function test_ecrans_data() {
            return ["Accueil", "Decouvrir", "Parcours", "Simulateur", "Interieur", "Essais", "Constantes", "Validation",
                    "OutilsAvances", "SuiviCalcul", "Reglages"].map(n => ({ tag: n, fichier: n + ".qml" }))
        }
        function test_ecrans(d) { ouvrir(d.fichier) }

        function test_outil_ablation() {
            // la vue des résultats se remplit après un vrai calcul (29 briques et le modèle complet)
            verify(Outils.lancer("planchers", {}))   // un autre outil a déjà ses résultats : on passera de l'un à l'autre
            tryVerify(() => !Outils.enCours, 60000)
            verify(Outils.lancer("ablation", { selection: "A20" }))
            tryVerify(() => !Outils.enCours, 280000, "calcul terminé")
            const r = Outils.resultats.ablation
            verify(!!r && r.lignes.length === 29, Outils.message)
            const c = Qt.createComponent("qrc:/qt/qml/Densif/qml/ecrans/OutilsAvances.qml")
            const o = c.createObject(racine, { width: racine.width, height: racine.height })
            o.k = o.outils.findIndex(x => x.tache === "ablation")
            wait(100)
            verify(o.contentHeight > 1200, "tableau affiché : " + o.contentHeight + " px")
            o.destroy()
        }

        function test_stations_data() {
            const l = []
            for (let i = 0; i < 10; ++i) l.push({ tag: "station" + i, cle: "station" + i })
            for (const p of ["le_probleme", "le_parcours_en_dix_stations", "hypotheses", "hypotheses_propres_au_modele", "retirer_une_brique_ce_que_chacune_apporte", "references", "les_constantes_ajustees",
                             "limites_connues", "v5_et_v6_lequel_est_le_modele_physique", "glossaire_des_symboles", "sources"])
                l.push({ tag: p, cle: p })
            return l
        }
        function test_stations(d) { ouvrir("Section.qml", d.cle) }

        function test_stations_lecture() {
            // chaque phrase de lecture s'écrit avec les valeurs du moteur (aucun NaN, aucun « undefined »)
            for (let i = 0; i < 10; ++i) {
                const cfg = Stations.config(i)
                if (!cfg.lecture) continue
                const p = Etat.piece
                const s = p.instantane(p.indiceMiCharge())
                const v = (nom) => {
                    const x = s[nom] || []
                    return { face: x[0], coeur: x[Math.floor(x.length / 2)], haut: x[x.length - 1] }
                }
                const t = cfg.lecture(v, s, p.resume)
                verify(t.length > 40, "station " + i)
                verify(t.indexOf("NaN") < 0 && t.indexOf("undefined") < 0, "station " + i + " : " + t)
            }
        }
    }
}
