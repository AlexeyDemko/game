import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property var incident: ({})
    signal choiceSelected(string choiceId)
    readonly property bool lightTheme: ApplicationWindow.window && ApplicationWindow.window.lightTheme
    readonly property var threat: incident.threat || ({})

    Rectangle {
        anchors.fill: parent
        color: root.lightTheme ? "#8aaeb3ad" : "#b309101d"
        MouseArea { anchors.fill: parent }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(700, root.width - 70)
        height: Math.min(570, root.height - 60)
        radius: 18
        color: root.lightTheme ? "#f0f4ef" : "#101d32"
        border.width: 2
        border.color: "#b98a43"

        ScrollView {
            anchors.fill: parent
            anchors.margins: 22
            clip: true

            ColumnLayout {
                width: parent.width
                spacing: 12

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Text { text: "COMBAT DECISION · TIME HELD"; color: "#c99442"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.5 }
                        Text {
                            Layout.fillWidth: true
                            text: root.incident.title || "Hostile intersection"
                            color: root.lightTheme ? "#1f3939" : "#edf2fa"
                            font.pixelSize: 22; font.weight: Font.DemiBold; wrapMode: Text.WordWrap
                        }
                    }
                    Rectangle {
                        width: 132; height: 38; radius: 8
                        color: root.threat.band === "overwhelming" ? "#733342" : (root.threat.band === "dangerous" ? "#755128" : (root.threat.band === "favorable" ? "#28634f" : "#36455d"))
                        Text { anchors.centerIn: parent; text: String(root.threat.band || "unknown").toUpperCase(); color: "#fff4e6"; font.pixelSize: 10; font.bold: true }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: (root.incident.opponentName || "Unknown opponent") + " at " + (root.incident.placeName || "unknown place")
                    color: root.lightTheme ? "#3f5b58" : "#b7c4d7"; font.pixelSize: 12; font.bold: true; wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    text: root.incident.cause || "Unknown cause"
                    color: root.lightTheme ? "#526a66" : "#9cabc1"; font.pixelSize: 10; wrapMode: Text.WordWrap
                }

                Rectangle {
                    Layout.fillWidth: true; Layout.preferredHeight: forecastGrid.implicitHeight + 22
                    radius: 10; color: root.lightTheme ? "#e1eae4" : "#0b1729"; border.color: root.lightTheme ? "#b9c9c2" : "#293c59"
                    GridLayout {
                        id: forecastGrid
                        anchors.fill: parent; anchors.margins: 11; columns: 4; columnSpacing: 14; rowSpacing: 6
                        Text { text: "YOUR POWER"; color: "#71837f"; font.pixelSize: 8; font.bold: true }
                        Text { text: Number(root.threat.own ? root.threat.own.preparedBudget : 0).toFixed(0); color: "#62d7ac"; font.family: "Consolas"; font.pixelSize: 13; font.bold: true }
                        Text { text: "KNOWN ENEMY"; color: "#71837f"; font.pixelSize: 8; font.bold: true }
                        Text { text: Number(root.threat.enemy ? root.threat.enemy.preparedBudget : 0).toFixed(0); color: "#df7b85"; font.family: "Consolas"; font.pixelSize: 13; font.bold: true }
                        Text { text: "WIN RANGE"; color: "#71837f"; font.pixelSize: 8; font.bold: true }
                        Text { text: (root.threat.winChanceMin || 0) + "–" + (root.threat.winChanceMax || 0) + "%"; color: root.lightTheme ? "#304e4b" : "#d3ddeb"; font.pixelSize: 11; font.bold: true }
                        Text { text: "ESCAPE"; color: "#71837f"; font.pixelSize: 8; font.bold: true }
                        Text { text: (root.incident.escapeChance || 0) + "%"; color: root.lightTheme ? "#304e4b" : "#d3ddeb"; font.pixelSize: 11; font.bold: true }
                    }
                }

                GridLayout {
                    Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 5
                    Text { text: "OBJECTIVE"; color: "#758681"; font.pixelSize: 8; font.bold: true }
                    Text { Layout.fillWidth: true; text: String(root.incident.objective || "unknown").replace(/_/g, " "); color: root.lightTheme ? "#31524e" : "#c5d0df"; font.pixelSize: 10 }
                    Text { text: "LAW / SECURITY"; color: "#758681"; font.pixelSize: 8; font.bold: true }
                    Text { Layout.fillWidth: true; text: (root.incident.lawLevel || 0) + "/10 · " + (root.incident.security || 0) + "/10"; color: root.lightTheme ? "#31524e" : "#c5d0df"; font.pixelSize: 10 }
                    Text { text: "WITNESSES"; color: "#758681"; font.pixelSize: 8; font.bold: true }
                    Text { Layout.fillWidth: true; text: root.incident.witnessCount || 0; color: root.lightTheme ? "#31524e" : "#c5d0df"; font.pixelSize: 10 }
                    Text { text: "INTELLIGENCE"; color: "#758681"; font.pixelSize: 8; font.bold: true }
                    Text { Layout.fillWidth: true; text: root.threat.uncertain ? "Estimate contains unknowns" : "High confidence"; color: root.threat.uncertain ? "#d5aa62" : "#60cfa8"; font.pixelSize: 10 }
                }

                Text { text: "TOP OUTCOME FACTORS"; color: root.lightTheme ? "#607571" : "#7587a4"; font.pixelSize: 9; font.bold: true }
                Repeater {
                    model: root.threat.topFactors || []
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true; spacing: 8
                        Rectangle { width: 7; height: 7; radius: 4; color: modelData.impact === "player" ? "#61d4a9" : (modelData.impact === "enemy" ? "#df7884" : "#d3ae65") }
                        Text { Layout.fillWidth: true; text: modelData.label || "Unknown factor"; color: root.lightTheme ? "#3e5a56" : "#aebbd0"; font.pixelSize: 10 }
                    }
                }

                Text { text: "YOUR RESPONSE"; color: root.lightTheme ? "#607571" : "#7587a4"; font.pixelSize: 9; font.bold: true; Layout.topMargin: 3 }
                GridLayout {
                    id: choiceGrid
                    Layout.fillWidth: true; columns: 2; columnSpacing: 10; rowSpacing: 9
                    uniformCellWidths: true
                    Repeater {
                        model: root.incident.choices || []
                        delegate: Button {
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: 54
                            enabled: modelData.eligible !== false
                            background: Rectangle {
                                radius: 9
                                color: !parent.enabled ? (root.lightTheme ? "#d6ddda" : "#202b3d") : (parent.hovered ? "#365c57" : "#243e43")
                                border.color: !parent.enabled ? "#4b5564" : "#4f8a7a"
                            }
                            contentItem: Column {
                                leftPadding: 12; rightPadding: 12; spacing: 2
                                Text { width: parent.width - 24; text: modelData.label || "Respond"; color: parent.parent.enabled ? "#eff8f5" : "#7e8999"; font.pixelSize: 10; font.bold: true }
                                Text { width: parent.width - 24; text: modelData.eligible === false ? modelData.reason : modelData.description; color: parent.parent.enabled ? "#afc4bf" : "#687485"; font.pixelSize: 8; elide: Text.ElideRight }
                            }
                            onClicked: root.choiceSelected(modelData.id)
                            ToolTip.visible: hovered && modelData.eligible === false
                            ToolTip.text: modelData.reason || "Unavailable"
                        }
                    }
                }
            }
        }
    }
}
