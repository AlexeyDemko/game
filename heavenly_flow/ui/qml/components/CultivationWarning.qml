import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property var warning: ({})
    signal responseSelected(string responseId)

    Rectangle { anchors.fill: parent; color: "#c909101c" }
    MouseArea { anchors.fill: parent }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 70, 760)
        height: 470
        radius: 16
        color: "#111c30"
        border.color: warning.riskTier === "severe" ? "#b44e62" : "#b5813b"
        border.width: 2
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 22; spacing: 12
            Text { text: "CULTIVATION LOAD WARNING"; color: "#e6b15d"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.8; Layout.alignment: Qt.AlignHCenter }
            Text { text: warning.actionName || "Cultivation session"; color: "#f0f3f8"; font.pixelSize: 21; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignHCenter }
            Text { text: (warning.hours || 0) + "h at " + (warning.placeName || "unknown place") + "  •  " + String(warning.riskTier || "high").toUpperCase() + " " + Number(warning.riskScore || 0).toFixed(0) + "/100"; color: "#d99a73"; font.pixelSize: 11; Layout.alignment: Qt.AlignHCenter }
            Text { text: "Expected progress " + Number(warning.gainMin || 0).toFixed(1) + "–" + Number(warning.gainMax || 0).toFixed(1) + ". The world remains paused until you accept, reduce or stop the load."; color: "#a9b5c8"; font.pixelSize: 10; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#35435a" }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 6
                Repeater {
                    model: warning.rules || []
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Text { text: modelData.impact === "risk" ? "▲" : "◆"; color: modelData.impact === "risk" ? "#d27686" : "#63cda5"; font.pixelSize: 10 }
                        Text { text: modelData.label; color: "#bec8d7"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                }
            }
            Item { Layout.fillHeight: true }
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Repeater {
                    model: warning.responses || []
                    delegate: Button {
                        required property var modelData
                        Layout.fillWidth: true; implicitHeight: 64
                        background: Rectangle { radius: 9; color: parent.hovered ? (modelData.id === "stop" ? "#6f3d4b" : "#2d6558") : (modelData.id === "stop" ? "#543440" : "#244f47"); border.color: modelData.id === "stop" ? "#985567" : "#4b8e79" }
                        contentItem: Column {
                            spacing: 3
                            Text { width: parent.width; text: modelData.label; color: "#eef4f7"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter }
                            Text { width: parent.width; text: modelData.description; color: "#9eacbd"; font.pixelSize: 8; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
                        }
                        onClicked: root.responseSelected(modelData.id)
                    }
                }
            }
        }
    }
}
