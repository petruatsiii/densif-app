// Tests de l'application (Qt Test) : chargement du contenu, simulation identique au moteur et à la référence
// Python, recherche, lecteur de paquets, outils longs, contrastes du thème.
#include <QtTest>

#include <QColor>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QCryptographicHash>
#include <QDir>

#include <cmath>

#include "chemins.h"
#include "densif6/evaluation.hpp"
#include "donnees.h"
#include "miseajour.h"
#include "outils.h"
#include "recherche.h"
#include "simu.h"

namespace {

// Contraste WCAG 2.1 entre deux couleurs
double luminance(const QColor& c) {
  auto lin = [](double v) { return v <= 0.04045 ? v / 12.92 : std::pow((v + 0.055) / 1.055, 2.4); };
  return 0.2126 * lin(c.redF()) + 0.7152 * lin(c.greenF()) + 0.0722 * lin(c.blueF());
}
double contraste(const QColor& a, const QColor& b) {
  const double la = luminance(a), lb = luminance(b);
  return (std::max(la, lb) + 0.05) / (std::min(la, lb) + 0.05);
}

// Couleurs de Theme.qml (« clair » puis « sombre ») lues dans le fichier lui-même
QMap<QString, QPair<QColor, QColor>> couleursTheme() {
  QMap<QString, QPair<QColor, QColor>> m;
  QFile f(QStringLiteral(DENSIF_SOURCE_QML "/Theme.qml"));
  if (!f.open(QIODevice::ReadOnly)) return m;
  const QString t = QString::fromUtf8(f.readAll());
  static const QRegularExpression re(
      QStringLiteral(R"re(readonly property color (\w+): sombre \? "(#[0-9a-fA-F]{6})" : "(#[0-9a-fA-F]{6})")re"));
  for (auto it = re.globalMatch(t); it.hasNext();) {
    const auto x = it.next();
    m[x.captured(1)] = {QColor(x.captured(3)), QColor(x.captured(2))};
  }
  return m;
}

// Zip « stocké » (sans compression) minimal, comme celui de outils/maj/construire_maj_contenu.py
QByteArray zipStocke(const QMap<QString, QByteArray>& fichiers) {
  QByteArray z, central;
  auto u16 = [](QByteArray& b, quint16 v) { b.append(char(v & 0xff)); b.append(char(v >> 8)); };
  auto u32 = [&](QByteArray& b, quint32 v) { u16(b, v & 0xffff); u16(b, v >> 16); };
  int n = 0;
  for (auto it = fichiers.begin(); it != fichiers.end(); ++it, ++n) {
    const QByteArray nom = it.key().toUtf8();
    const QByteArray& d = it.value();
    // CRC-32 (polynôme 0xEDB88320)
    quint32 crc = 0xffffffffu;
    for (unsigned char c : d) {
      crc ^= c;
      for (int k = 0; k < 8; ++k) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
    }
    crc ^= 0xffffffffu;
    const quint32 decalage = static_cast<quint32>(z.size());
    u32(z, 0x04034b50); u16(z, 20); u16(z, 0x0800); u16(z, 0); u16(z, 0); u16(z, 0x21);
    u32(z, crc); u32(z, d.size()); u32(z, d.size()); u16(z, nom.size()); u16(z, 0);
    z += nom; z += d;
    u32(central, 0x02014b50); u16(central, 20); u16(central, 20); u16(central, 0x0800); u16(central, 0); u16(central, 0);
    u16(central, 0x21); u32(central, crc); u32(central, d.size()); u32(central, d.size()); u16(central, nom.size());
    u16(central, 0); u16(central, 0); u16(central, 0); u16(central, 0); u32(central, 0); u32(central, decalage);
    central += nom;
  }
  const quint32 debut = static_cast<quint32>(z.size());
  z += central;
  u32(z, 0x06054b50); u16(z, 0); u16(z, 0); u16(z, n); u16(z, n); u32(z, central.size()); u32(z, debut); u16(z, 0);
  return z;
}

}  // namespace

class TestsApplication : public QObject {
  Q_OBJECT
 private slots:
  void initTestCase() {
    QStandardPaths::setTestModeEnabled(true);
    Chemins::forcerContenu(QStringLiteral(DENSIF_CONTENU_SOURCE));
    QVERIFY2(Donnees::instance()->charge(), qPrintable(Donnees::instance()->erreur()));
  }

  void contenu() {
    Donnees* d = Donnees::instance();
    QCOMPARE(d->essais().size(), 72);
    QCOMPARE(d->stations().size(), 10);
    QVERIFY(d->glossaire().size() > 10);
    QVERIFY(d->sources().size() > 30);
    QCOMPARE(d->versionModele(), QStringLiteral("6.7.0"));
    QVERIFY(d->constantes().size() > 50);
    // chaque constante a un nom français et un statut
    for (const QVariant& v : d->constantes()) {
      const QVariantMap c = v.toMap();
      QVERIFY2(!c.value("nom").toString().isEmpty(), qPrintable(c.value("chemin").toString()));
      QVERIFY2(!c.value("statut").toString().isEmpty(), qPrintable(c.value("chemin").toString()));
    }
    QVERIFY(d->intervallesEnregistres().contains("couverture"));
    const densif6::Essai* d8 = d->base().trouver("D8a.2");
    QCOMPARE(d->plusProche(*d8->M0_pct, 130, 20, 5), QStringLiteral("D8a.2"));
  }

  // La pièce calculée par l'interface (Simu) est celle du moteur, et celle de la référence Python.
  void simulationIdentique() {
    Donnees* d = Donnees::instance();
    Simu s;
    QSignalSpy fini(&s, &Simu::resultatChange);
    s.setCode(QStringLiteral("D8a.2"));
    QVERIFY(fini.wait(60000));
    QVERIFY2(s.erreur().isEmpty(), qPrintable(s.erreur()));
    const densif6::Essai* e = d->base().trouver("D8a.2");
    QVERIFY(e);
    const densif6::LigneEvaluation l = densif6::evaluer_piece(*d->modele(), *e);
    QCOMPARE(s.resume().value("eApres").toDouble(), l.e_apres_prevu_mm);

    QFile f(QStringLiteral(DENSIF_CONTENU_SOURCE "/references/references.json"));
    QVERIFY(f.open(QIODevice::ReadOnly));
    const QJsonArray pieces = QJsonDocument::fromJson(f.readAll()).object().value("pieces").toArray();
    bool trouve = false;
    for (const QJsonValue& p : pieces) {
      if (p.toObject().value("code").toString() != QLatin1String("D8a.2")) continue;
      trouve = true;
      QVERIFY(std::abs(p.toObject().value("e_apres_mm").toDouble() - s.resume().value("eApres").toDouble()) <= 1e-3);
    }
    QVERIFY(trouve);
  }

  void simulationLibre() {
    Simu s;
    QSignalSpy fini(&s, &Simu::resultatChange);
    s.setConditions({{"M0", 10.0}, {"T", 150.0}, {"v", 10.0}, {"tMaintien", 2.0}, {"taux", 0.5}, {"e0", 20.0}});
    QVERIFY(fini.wait(60000));
    QVERIFY2(s.erreur().isEmpty(), qPrintable(s.erreur()));
    const double ea = s.resume().value("eApres").toDouble();
    QVERIFY(ea > 5 && ea < 20);
    // protocole libre : pose, charge, maintien, sortie
    Simu p;
    QSignalSpy fini2(&p, &Simu::resultatChange);
    p.setSegments(QVariantList{QVariantMap{{"type", "pose"}, {"duree_s", 20.0}},
                               QVariantMap{{"type", "charge"}, {"taux", 0.4}, {"vitesse_mm_min", 30.0}},
                               QVariantMap{{"type", "maintien"}, {"duree_s", 60.0}},
                               QVariantMap{{"type", "sortie"}, {"duree_s", 5.0}}});
    p.setCode(QStringLiteral("C1a.2"));
    QVERIFY(fini2.wait(60000));
    QVERIFY2(p.erreur().isEmpty(), qPrintable(p.erreur()));
    QCOMPARE(p.phases().size(), 4);
  }

  void constantesModifiees() {
    Donnees* d = Donnees::instance();
    const QString ch = QStringLiteral("transition_vitreuse.facteur_eau_en_place");
    const double ref = d->valeur(ch);
    d->setConstante(ch, ref * 1.2);
    QCOMPARE(d->nModifications(), 1);
    QCOMPARE(d->valeur(ch), ref * 1.2);
    d->reinitialiserConstantes();
    QCOMPARE(d->nModifications(), 0);
    QCOMPARE(d->valeur(ch), ref);
  }

  // v6.6 : cinq constantes calibrées, les anciennes signalées sans effet ; la famille de lois des cellules se bascule.
  void modele66() {
    Donnees* d = Donnees::instance();
    int calibrees = 0, inactives = 0;
    for (const QVariant& v : d->constantes()) {
      const QVariantMap c = v.toMap();
      const bool inactive = !c.value("inactive").toString().isEmpty();
      if (c.value("calibree").toBool()) {
        ++calibrees;
        QVERIFY2(!inactive, qPrintable(c.value("chemin").toString()));
      }
      inactives += inactive;
      QVERIFY2(c.value("station").toInt() >= 0, qPrintable(c.value("chemin").toString()));
    }
    QCOMPARE(calibrees, 5);
    QVERIFY(inactives > 10);
    const QString op = QStringLiteral("effondrement_cellules_ouvertes");
    bool vue = false;
    for (const QVariant& v : d->options())
      if (v.toMap().value("nom").toString() == op) vue = v.toMap().value("reference").toBool();
    QVERIFY(vue);
    const densif6::Essai* e = d->base().trouver("C1a.2");
    const double ouvertes = densif6::evaluer_piece(*d->modele(), *e).rms_log;
    d->setOption(op, false);
    QCOMPARE(d->nModifications(), 1);
    QVERIFY(densif6::evaluer_piece(*d->modele(), *e).rms_log != ouvertes);
    d->reinitialiserOptions();
    QCOMPARE(densif6::evaluer_piece(*d->modele(), *e).rms_log, ouvertes);
  }

  void nombresDesReglages() {
    Donnees* d = Donnees::instance();
    QCOMPARE(d->nombreReglage(1e-11, 3), QStringLiteral("1.0·10⁻¹¹"));
    QCOMPARE(d->nombreReglage(0.6918, 3), QStringLiteral("0.692"));
    QCOMPARE(d->nombreReglage(0.0, 3), QStringLiteral("0.000"));
  }

  void recherche() {
    Recherche* r = Recherche::create(nullptr, nullptr);
    QCOMPARE(r->normaliser(QStringLiteral("Écraser la Pièce")), QStringLiteral("ecraser la piece"));
    QVERIFY(!r->chercher(QStringLiteral("Tg")).isEmpty());
    QVERIFY(!r->chercher(QStringLiteral("humidite")).isEmpty());
    QVERIFY(!r->chercher(QStringLiteral("D8a.2")).isEmpty());
  }

  void lecteurZip() {
    QTemporaryDir dir;
    const QMap<QString, QByteArray> entree{{"MANIFESTE_CONTENU.json", "{\"vers\": \"x\"}"}, {"config/a.json", "{}"}};
    QFile f(dir.filePath("p.zip"));
    QVERIFY(f.open(QIODevice::WriteOnly));
    f.write(zipStocke(entree));
    f.close();
    QMap<QString, QByteArray> sortie;
    QString erreur;
    QVERIFY2(MiseAJour::lireZip(f.fileName(), sortie, erreur), qPrintable(erreur));
    QCOMPARE(sortie, entree);
    // un paquet qui touche aux données mesurées est refusé
    const QByteArray contenu = "x";
    QJsonObject man{{"de", "6.7.0-1"}, {"vers", "6.7.0-2"}, {"modele", "6.7.0"}, {"description", "essai"}};
    QJsonObject fichiers;
    fichiers["donnees/essais.json"] = QString::fromLatin1(QCryptographicHash::hash(contenu, QCryptographicHash::Sha256).toHex());
    man["fichiers"] = fichiers;
    QFile g(dir.filePath("q.zip"));
    QVERIFY(g.open(QIODevice::WriteOnly));
    g.write(zipStocke({{"MANIFESTE_CONTENU.json", QJsonDocument(man).toJson()}, {"donnees/essais.json", contenu}}));
    g.close();
    const QVariantMap ex = MiseAJour::create(nullptr, nullptr)->examinerPaquet(QUrl::fromLocalFile(g.fileName()).toString());
    QVERIFY(!ex.value("applicable").toBool());
  }

  // Paquet de contenu de bout en bout : construit, examiné, appliqué (avec non-régression), puis retour arrière.
  void paquetDeContenu() {
    qputenv("DENSIF_EXECUTABLE", QByteArray(DENSIF_EXECUTABLE));
    MiseAJour* m = MiseAJour::create(nullptr, nullptr);
    QFile g(QStringLiteral(DENSIF_CONTENU_SOURCE "/parcours/glossaire.json"));
    QVERIFY(g.open(QIODevice::ReadOnly));
    QByteArray glossaire = g.readAll();
    glossaire.replace("déformation nominale", "déformation nominale (paquet d'essai)");
    const QString de = Donnees::instance()->versionContenu();
    QJsonObject man{{"de", de}, {"vers", de + ".1"}, {"modele", Donnees::instance()->versionModele()}, {"description", "essai"}};
    man["fichiers"] = QJsonObject{{"parcours/glossaire.json",
        QString::fromLatin1(QCryptographicHash::hash(glossaire, QCryptographicHash::Sha256).toHex())}};
    QTemporaryDir dir;
    QFile z(dir.filePath("paquet.zip"));
    QVERIFY(z.open(QIODevice::WriteOnly));
    z.write(zipStocke({{"MANIFESTE_CONTENU.json", QJsonDocument(man).toJson()}, {"contenu6/parcours/glossaire.json", glossaire}}));
    z.close();
    const QString url = QUrl::fromLocalFile(z.fileName()).toString();
    const QVariantMap ex = m->examinerPaquet(url);
    QVERIFY2(ex.value("applicable").toBool(), qPrintable(ex.value("problemes").toStringList().join(" ; ")));
    const QString err = m->appliquerPaquet(url);
    QVERIFY2(err.isEmpty(), qPrintable(err));
    QVERIFY(m->redemarrageNecessaire());
    QFile v(QDir(Chemins::contenuUtilisateur()).filePath("version.json"));
    QVERIFY(v.open(QIODevice::ReadOnly));
    QCOMPARE(QJsonDocument::fromJson(v.readAll()).object().value("contenu").toString(), de + ".1");
    QFile n(QDir(Chemins::contenuUtilisateur()).filePath("parcours/glossaire.json"));
    QVERIFY(n.open(QIODevice::ReadOnly));
    QCOMPARE(n.readAll(), glossaire);
    v.close();   // Windows refuse de supprimer un fichier ouvert
    n.close();
    QVERIFY(m->retourPossible());
    QVERIFY2(m->revenirAuContenuLivre().isEmpty(), "retour au contenu livré");
    QVERIFY(!QFile::exists(QDir(Chemins::contenuUtilisateur()).filePath("version.json")));
  }

  void outils() {
    Outils* o = Outils::instance();
    const QVariantMap p = o->executer(QStringLiteral("planchers"), {});
    QVERIFY(p.value("planchers").toMap().value("eApres").toDouble() > 0);
    const QVariantMap b = o->executer(QStringLiteral("bilan_eau"), {{"selection", "tout"}});
    QVERIFY(b.value("n").toInt() > 10);
    QVERIFY(std::isfinite(b.value("ecartMoyen").toDouble()));
    const QVariantMap ev = o->executer(QStringLiteral("evaluation"), {{"selection", "A20"}});
    QVERIFY(ev.value("nPieces").toInt() >= 40);
    QVERIFY(ev.value("synthese").toMap().value("eApres").toDouble() > 0);
  }

  // v6.7 : une ligne par brique, modèle complet en référence, conclusion de l'étude complète
  void ablation() {
    const QVariantMap r = Outils::instance()->executer(QStringLiteral("ablation"), {{"selection", "A20"}});
    const QVariantList l = r.value("lignes").toList();
    QCOMPARE(l.size(), 29);
    QCOMPARE(qRound(1000 * r.value("reference").toMap().value("courbe").toDouble()), 68);
    int indispensables = 0;
    for (const QVariant& v : l) {
      const QVariantMap x = v.toMap();
      QVERIFY2(x.value("erreur").toString().isEmpty(), qPrintable(x.value("cle").toString()));
      QVERIFY2(!x.value("conclusion").toString().isEmpty(), qPrintable(x.value("cle").toString()));
      QVERIFY(x.value("courbe").toDouble() > 0);
      indispensables += x.value("conclusion").toString() == "indispensable";
    }
    QCOMPARE(indispensables, 17);
  }

  // Contrastes (WCAG 2.1) : texte ≥ 4.5:1 sur le fond et sur les cartes, couleurs des courbes ≥ 3:1, clair et sombre.
  void contrastes() {
    const auto c = couleursTheme();
    QVERIFY(c.contains("fond") && c.contains("surface") && c.contains("texte"));
    for (int sombre = 0; sombre < 2; ++sombre) {
      auto col = [&](const char* n) { return sombre ? c.value(n).second : c.value(n).first; };
      for (const char* fondNom : {"fond", "surface"}) {
        for (const char* t : {"texte", "texte2", "texte3"})
          QVERIFY2(contraste(col(t), col(fondNom)) >= 4.5,
                   qPrintable(QStringLiteral("%1 sur %2 (%3) : %4").arg(t, fondNom, sombre ? "sombre" : "clair").arg(contraste(col(t), col(fondNom)))));
        for (const char* t : {"chaleur", "eau", "bois", "meca", "memoire"})
          QVERIFY2(contraste(col(t), col(fondNom)) >= 3.0,
                   qPrintable(QStringLiteral("%1 sur %2 (%3) : %4").arg(t, fondNom, sombre ? "sombre" : "clair").arg(contraste(col(t), col(fondNom)))));
      }
    }
  }
};

QTEST_MAIN(TestsApplication)
#include "tests_application.moc"
