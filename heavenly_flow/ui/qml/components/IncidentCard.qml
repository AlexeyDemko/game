import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var situation: ({})
    property bool expanded: false
    signal dismissed(string situationId)

    readonly property bool lightTheme: ApplicationWindow.window && ApplicationWindow.window.lightTheme
    implicitWidth: 440
    implicitHeight: content.implicitHeight + 28
    radius: 14
    color: lightTheme ? "#f0f4ef" : "#121f35"
    border.color: situation.importance >= 4 ? "#b58a47" : (lightTheme ? "#9fb5ad" : "#345071")
    border.width: situation.importance >= 4 ? 2 : 1

    ColumnLayout {
        id: content
        anchors.fill: parent
        anchors.margins: 14
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            Text {
                text: "SITUATED INCIDENT"
                color: root.lightTheme ? "#8a662a" : "#dfbd70"
                font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.2
                Layout.fillWidth: true
            }
            Text {
                text: (root.situation.status || "resolved").toUpperCase()
                color: root.lightTheme ? "#667b76" : "#6f819e"
                font.family: "Consolas"; font.pixelSize: 8
            }
        }

        Text {
            Layout.fillWidth: true
            text: root.situation.title || "Incident"
            color: root.lightTheme ? "#203c3d" : "#eef2f8"
            font.pixelSize: 16; font.weight: Font.DemiBold
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            text: root.situation.what || ""
            color: root.lightTheme ? "#47605e" : "#bdc8d8"
            font.pixelSize: 10
            wrapMode: Text.WordWrap
            maximumLineCount: root.expanded ? 8 : 3
            elide: Text.ElideRight
        }

        GridLayout {
            Layout.fillWidth: true
            columns: 2
            columnSpacing: 10; rowSpacing: 4
            Text { text: "WHY HERE"; color: root.lightTheme ? "#70827d" : "#697b98"; font.pixelSize: 8; font.bold: true }
            Text { Layout.fillWidth: true; text: root.situation.whyHere || "Unknown"; color: root.lightTheme ? "#365653" : "#9fb0c8"; font.pixelSize: 9; elide: Text.ElideRight }
            Text { text: "SOURCE"; color: root.lightTheme ? "#70827d" : "#697b98"; font.pixelSize: 8; font.bold: true }
            Text { Layout.fillWidth: true; text: root.situation.source || "Unknown"; color: root.lightTheme ? "#365653" : "#9fb0c8"; font.pixelSize: 9; elide: Text.ElideRight }
            Text { text: "STAKES"; color: root.lightTheme ? "#70827d" : "#697b98"; font.pixelSize: 8; font.bold: true }
            Text { Layout.fillWidth: true; text: root.situation.stakes || "Unknown"; color: root.lightTheme ? "#76562f" : "#d0b57d"; font.pixelSize: 9; wrapMode: Text.WordWrap }
        }

        Rectangle {
            visible: root.expanded
            Layout.fillWidth: true
            Layout.preferredHeight: breakdown.implicitHeight + 18
            radius: 8
            color: root.lightTheme ? "#e2ebe5" : "#0d1729"
            border.color: root.lightTheme ? "#bdccc5" : "#293a55"
            RuleBreakdown {
                id: breakdown
                anchors.fill: parent
                anchors.margins: 9
                rows: root.situation.ruleBreakdown || []
            }
        }

        Text {
            visible: root.expanded
            Layout.fillWidth: true
            text: "Cause " + ((root.situation.causeIds || []).join(", ") || "—")
                + "\nResult " + (root.situation.result || "—")
                + "\nConsequences " + ((root.situation.consequenceIds || []).join(", ") || "—")
            color: root.lightTheme ? "#667974" : "#71839f"
            font.family: "Consolas"; font.pixelSize: 8
            wrapMode: Text.WrapAnywhere
        }

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            Button {
                implicitWidth: 94; implicitHeight: 30
                text: root.expanded ? "Less" : "Why?"
                background: Rectangle { radius: 7; color: parent.hovered ? "#304762" : "#23374f"; border.color: "#45617e" }
                contentItem: Text { text: parent.text; color: "#d6e0ed"; font.pixelSize: 9; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                onClicked: root.expanded = !root.expanded
            }
            Button {
                implicitWidth: 94; implicitHeight: 30
                text: "Archive"
                background: Rectangle { radius: 7; color: parent.hovered ? "#4a3c42" : "#342d35"; border.color: "#69505b" }
                contentItem: Text { text: parent.text; color: "#dac9cf"; font.pixelSize: 9; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                onClicked: root.dismissed(root.situation.situationId || "")
            }
        }
    }
}
