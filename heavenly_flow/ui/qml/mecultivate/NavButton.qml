import QtQuick
import QtQuick.Controls

Button {
    id: control
    implicitWidth: Math.max(78, implicitContentWidth + 28)
    implicitHeight: 34
    hoverEnabled: true
    background: Rectangle {
        radius: 5
        color: control.down ? "#cedbd0" : control.checked ? "#dce6db"
               : control.hovered ? "#e5dcc9" : "transparent"
        border.width: control.checked ? 1 : 0
        border.color: "#8b9e89"
        Behavior on color { ColorAnimation { duration: 90 } }
    }
    contentItem: Label {
        text: control.text
        color: control.enabled ? "#304f46" : "#a29987"
        font.pixelSize: 13
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
}
