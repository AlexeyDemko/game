import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    readonly property bool lightTheme: ApplicationWindow.window && ApplicationWindow.window.lightTheme
    color: lightTheme ? "#40566a" : "#17233d"
    border.color: lightTheme ? "#708794" : "#2b3b61"
    border.width: 1
    radius: 14
}
