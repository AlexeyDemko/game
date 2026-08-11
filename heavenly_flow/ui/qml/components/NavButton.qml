import QtQuick
import QtQuick.Controls

Button {
    id: root
    property bool selected: false
    property string glyph: "•"
    implicitHeight: 48
    leftPadding: 16
    rightPadding: 12

    background: Rectangle {
        radius: 10
        color: root.selected ? "#263b63" : (root.hovered ? "#1e2e4e" : "transparent")
        border.width: root.selected ? 1 : 0
        border.color: "#49689b"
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
        color: root.selected ? "#f3f6ff" : "#9ba8c6"
        font.pixelSize: 14
        font.weight: root.selected ? Font.DemiBold : Font.Normal
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
