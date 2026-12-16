#include <QtTest>
class TestsApplication : public QObject {
  Q_OBJECT
 private slots:
  void vide() {}
};
QTEST_MAIN(TestsApplication)
#include "tests_application.moc"
