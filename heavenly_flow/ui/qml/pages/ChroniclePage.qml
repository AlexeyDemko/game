import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    signal battleRequested(int battleId)

    GlassPanel {
        anchors.fill: parent

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10

            RowLayout {
                Layout.fillWidth: true
                SectionTitle { text: "Player & World Chronicle"; Layout.fillWidth: true }
                Text {
                    text: "Major moments only  •  newest first"
                    color: "#66748f"
                    font.pixelSize: 9
                }
            }

            Text {
                text: "Routine NPC activity remains in Fates. The Chronicle keeps breakthroughs, encounters, conflicts, rare treasures and causal chains readable as a life story."
                color: "#73829d"
                font.pixelSize: 10
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }

            Rectangle {
                visible: gameBridge.pastIncarnations.length > 0
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? 112 : 0
                radius: 10
                color: "#101a2d"
                border.color: "#3a3651"

                RowLayout {
                    anchors.fill: parent; anchors.margins: 10; spacing: 10
                    Text { text: "PAST
LIVES"; color: "#a58bbf"; font.pixelSize: 9; font.bold: true; horizontalAlignment: Text.AlignHCenter; Layout.preferredWidth: 52 }
                    ListView {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        orientation: ListView.Horizontal
                        spacing: 8; clip: true
                        model: gameBridge.pastIncarnations
                        delegate: Rectangle {
                            required property var modelData
                            width: 230; height: 88; radius: 8
                            color: "#151e34"; border.color: "#4a4260"
                            Column {
                                anchors.fill: parent; anchors.margins: 9; spacing: 3
                                Text { width: parent.width; text: modelData.name || "Previous incarnation"; color: "#e1d8ea"; font.pixelSize: 11; font.bold: true; elide: Text.ElideRight }
                                Text { width: parent.width; text: (modelData.realm || "Unknown realm") + "  •  age " + Number(modelData.age || 0).toFixed(1); color: "#8f82a4"; font.pixelSize: 9; elide: Text.ElideRight }
                                Text { width: parent.width; text: "☠ " + (modelData.cause || "unknown fate"); color: "#c27b8b"; font.pixelSize: 9; elide: Text.ElideRight }
                                Text { width: parent.width; text: "+" + (modelData.dao_earned || 0) + " Dao  •  " + ((modelData.techniques || []).join(", ") || "no remembered art"); color: "#6f9f91"; font.pixelSize: 8; elide: Text.ElideRight }
                            }
                        }
                        ScrollBar.horizontal: ScrollBar { }
                    }
                }
            }

            ListView {
                id: log
                Layout.fillWidth: true
                Layout.fillHeight: true
                model: gameBridge.chronicleEvents
                clip: true
                spacing: 10
                reuseItems: true
                ScrollBar.vertical: ScrollBar { }

                delegate: Rectangle {
                    id: card
                    required property var modelData
                    width: log.width
                    height: Math.max(112, cardContent.implicitHeight + 28)
                    radius: 12
                    color: "#101d33"
                    border.color: modelData.hasCombat ? "#67404c" : (modelData.type === "breakthrough" ? "#315d55" : "#273a59")
                    border.width: modelData.hasCombat || modelData.type === "breakthrough" ? 2 : 1

                    RowLayout {
                        id: cardContent
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 14

                        ColumnLayout {
                            Layout.preferredWidth: 92
                            Layout.alignment: Qt.AlignTop
                            spacing: 3

                            Text {
                                text: "DAY " + (modelData.day || 1)
                                color: "#5fd6ae"
                                font.family: "Consolas"
                                font.pixelSize: 10
                                font.bold: true
                            }
                            Text {
                                text: "HOUR " + (modelData.hour || 0)
                                color: "#73839f"
                                font.family: "Consolas"
                                font.pixelSize: 9
                            }
                            Text {
                                text: "T" + (modelData.tick || 0)
                                color: "#53647f"
                                font.family: "Consolas"
                                font.pixelSize: 8
                            }

                            Rectangle {
                                width: 38
                                height: 4
                                radius: 2
                                color: modelData.type === "breakthrough" ? "#61dcb0" : (modelData.hasCombat ? "#db677a" : (modelData.type === "gacha" ? "#d8b15a" : "#63799d"))
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 6

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: modelData.title || modelData.type || "Event"
                                    color: modelData.hasCombat ? "#ef9baa" : "#e6edf8"
                                    font.pixelSize: 14
                                    font.weight: Font.DemiBold
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                }
                                Button {
                                    visible: (modelData.battleId || 0) > 0
                                    implicitWidth: 92; implicitHeight: 28
                                    text: "View Battle"
                                    background: Rectangle { radius: 7; color: parent.hovered ? "#613f4c" : "#4a313c"; border.color: "#76505e" }
                                    contentItem: Text { text: parent.text; color: "#e9cbd2"; font.pixelSize: 9; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    onClicked: root.battleRequested(modelData.battleId)
                                }
                                Text {
                                    text: (modelData.type || "event").toUpperCase()
                                    color: "#6e809d"
                                    font.pixelSize: 8
                                    font.letterSpacing: 0.8
                                }
                            }

                            Text {
                                text: modelData.message || ""
                                color: "#c3cddd"
                                font.pixelSize: 11
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }

                            Text {
                                visible: !!modelData.cause
                                text: "Cause  •  " + modelData.cause
                                color: "#7889a6"
                                font.pixelSize: 9
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }

                            Text {
                                visible: !!modelData.target
                                text: "Target  •  " + modelData.target
                                color: "#8b79ab"
                                font.pixelSize: 9
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }

                            Rectangle {
                                visible: !!modelData.consequences
                                Layout.fillWidth: true
                                Layout.preferredHeight: consequenceText.implicitHeight + 14
                                radius: 7
                                color: "#0d1729"
                                border.color: "#243753"
                                Text {
                                    id: consequenceText
                                    anchors.fill: parent
                                    anchors.margins: 7
                                    text: "Consequences  •  " + (modelData.consequences || "")
                                    color: "#91a0ba"
                                    font.pixelSize: 9
                                    wrapMode: Text.WordWrap
                                }
                            }

                            Rectangle {
                                visible: modelData.hasCombat === true && !!modelData.combatPreview
                                Layout.fillWidth: true
                                Layout.preferredHeight: combatText.implicitHeight + 16
                                radius: 8
                                color: "#171522"
                                border.color: "#563c4a"
                                Text {
                                    id: combatText
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    text: modelData.combatPreview || ""
                                    color: "#d1b7bd"
                                    font.family: "Consolas"
                                    font.pixelSize: 9
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }
                }

                Text {
                    anchors.centerIn: parent
                    visible: log.count === 0
                    text: "No major fate has been written yet."
                    color: "#667792"
                    font.pixelSize: 12
                }
            }
        }
    }
}
