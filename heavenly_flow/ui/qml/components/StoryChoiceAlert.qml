import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var decision: ({})
    signal choiceSelected(string decisionId, string choiceId)
    color: "#d9070d17"

    MouseArea { anchors.fill: parent }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 80, 820)
        height: Math.min(parent.height - 80, Math.max(470, content.implicitHeight + 56))
        radius: 18
        color: "#111d31"
        border.width: 2
        border.color: "#8b7444"

        ColumnLayout {
            id: content
            anchors.fill: parent
            anchors.margins: 24
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                Text { text: (root.decision.story || "STORY").toUpperCase(); color: "#d8bc72"; font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.4; Layout.fillWidth: true }
                Text { text: root.decision.scope || ""; color: "#71829e"; font.pixelSize: 9 }
            }
            Text {
                Layout.fillWidth: true
                text: root.decision.title || "A turning point"
                color: "#f1f3f8"; font.pixelSize: 23; font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
            }
            Text {
                Layout.fillWidth: true
                text: root.decision.text || ""
                color: "#b6c1d3"; font.pixelSize: 11; lineHeight: 1.35
                wrapMode: Text.WordWrap
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#34425d" }
            Text { text: gameBridge.language === "ru" ? "РЕШЕНИЕ ИЗМЕНИТ СОСТОЯНИЕ МИРА" : "THIS DECISION CHANGES PERSISTENT STATE"; color: "#63cba6"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.0 }

            Repeater {
                model: root.decision.choices || []
                delegate: Button {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: Math.max(68, choiceColumn.implicitHeight + 22)
                    background: Rectangle {
                        radius: 10
                        color: parent.hovered ? "#233754" : "#17263d"
                        border.color: parent.hovered ? "#7190b5" : "#354b6b"
                    }
                    contentItem: ColumnLayout {
                        id: choiceColumn
                        spacing: 4
                        Text { Layout.fillWidth: true; text: modelData.label; color: "#e7edf6"; font.pixelSize: 11; font.bold: true; wrapMode: Text.WordWrap }
                        Text { Layout.fillWidth: true; text: modelData.description; color: "#8798b2"; font.pixelSize: 9; wrapMode: Text.WordWrap }
                    }
                    onClicked: root.choiceSelected(root.decision.decisionId, modelData.id)
                }
            }
            Item { Layout.fillHeight: true }
        }
    }
}
