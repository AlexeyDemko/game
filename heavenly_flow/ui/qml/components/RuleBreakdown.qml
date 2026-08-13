import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property var rows: []
    implicitHeight: breakdownColumn.implicitHeight

    ColumnLayout {
        id: breakdownColumn
        width: parent.width
        spacing: 5

        Repeater {
            model: root.rows || []
            delegate: RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    width: 7; height: 7; radius: 4
                    color: modelData.ok === false ? "#d66d7e" : "#64d9af"
                }
                Text {
                    text: modelData.label || "Rule"
                    color: ApplicationWindow.window && ApplicationWindow.window.lightTheme ? "#526865" : "#8998b1"
                    font.pixelSize: 9
                    Layout.preferredWidth: 96
                    elide: Text.ElideRight
                }
                Text {
                    text: modelData.value || ""
                    color: modelData.ok === false ? "#d98a97" : (ApplicationWindow.window && ApplicationWindow.window.lightTheme ? "#294745" : "#c8d2e2")
                    font.family: "Consolas"
                    font.pixelSize: 9
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    elide: Text.ElideRight
                }
            }
        }
    }
}
