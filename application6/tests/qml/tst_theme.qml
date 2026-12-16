import QtQuick
import QtTest
import Densif

TestCase {
    name: "Theme"
    function test_existe() { verify(Theme.fond !== undefined) }
}
