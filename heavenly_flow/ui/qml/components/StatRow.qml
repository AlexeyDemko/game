import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string label: "Stat"
    property string value: "0"
    property string detail: ""
    implicitHeight: 54
    radius: 9
    color: "#13203a"
    border.color: "#24375b"

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        spacing: 12

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: root.label
                color: "#d5dced"
                font.pixelSize: 13
                font.weight: Font.DemiBold
            }
            Text {
                text: root.detail
                color: "#6f7f9f"
                font.pixelSize: 10
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
        Text {
            text: root.value
            color: "#67e0b1"
            font.family: "Consolas"
            font.pixelSize: 14
            font.weight: Font.Bold
        }
    }
}
