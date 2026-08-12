import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            SectionTitle { text: "Sects of the Current Era"; Layout.fillWidth: true }
            Text { text: "Living factions  •  territory and wars update with the world"; color: "#65738e"; font.pixelSize: 10 }
        }

        GridView {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            cellWidth: Math.max(330, width / Math.max(1, Math.floor(width / 360)))
            cellHeight: 238
            model: gameBridge.sects
            clip: true
            ScrollBar.vertical: ScrollBar { }

            delegate: Item {
                required property var modelData
                width: grid.cellWidth
                height: grid.cellHeight
                GlassPanel {
                    anchors.fill: parent
                    anchors.margins: 6
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 8
                        Text { text: modelData.name; color: "#eef2f9"; font.pixelSize: 17; font.bold: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                        Text { text: modelData.character + "  •  " + modelData.philosophy; color: modelData.character === "Demonic" ? "#dc7180" : "#69d9ad"; font.pixelSize: 11 }
                        Rectangle { Layout.fillWidth: true; height: 1; color: "#293a59" }
                        Text { text: "Seat: " + modelData.region; color: "#929fb7"; font.pixelSize: 10 }
                        Text { text: "Master: " + (modelData.leader || "Vacant"); color: "#d8c078"; font.pixelSize: 10; font.bold: true }
                        Text { text: "Speciality: " + modelData.speciality; color: "#929fb7"; font.pixelSize: 10 }
                        Text { text: "Members: " + modelData.members + "    Reputation: " + modelData.reputation; color: "#929fb7"; font.pixelSize: 10 }
                        Text { text: "Spirit stones: " + modelData.resources; color: "#c1aa66"; font.pixelSize: 10 }
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: "Territories: " + modelData.territories; color: "#77b6d7"; font.pixelSize: 10; Layout.fillWidth: true }
                            Text { text: modelData.wars > 0 ? ("🔥 AT WAR ×" + modelData.wars) : "At peace"; color: modelData.wars > 0 ? "#df7581" : "#69c69f"; font.pixelSize: 10; font.bold: modelData.wars > 0 }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }
    }
}
