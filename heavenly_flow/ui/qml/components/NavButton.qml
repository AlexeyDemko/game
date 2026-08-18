import QtQuick
import QtQuick.Controls

Button {
    id: root
    property bool selected: false
    property string glyph: "•"
    readonly property bool lightTheme: ApplicationWindow.window && ApplicationWindow.window.lightTheme
    implicitHeight: 48
    leftPadding: 16
    rightPadding: 12

    background: Rectangle {
        radius: 10
        color: root.selected ? (root.lightTheme ? "#c6d8d1" : "#263b63") : (root.hovered ? (root.lightTheme ? "#d7e3de" : "#1e2e4e") : "transparent")
        border.width: root.selected ? 1 : 0
        border.color: root.lightTheme ? "#799990" : "#49689b"
        Rectangle {
            visible: root.selected
            width: 3
            radius: 2
            color: "#dfb45d"
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.topMargin: 8
            anchors.bottomMargin: 8
        }
    }

    contentItem: Text {
        text: root.glyph + "   " + root.text
        color: root.lightTheme ? (root.selected ? "#1f4341" : "#506a68") : (root.selected ? "#f3f6ff" : "#9ba8c6")
        font.pixelSize: 14
        font.weight: root.selected ? Font.DemiBold : Font.Normal
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
