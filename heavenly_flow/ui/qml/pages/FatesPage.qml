import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root

    RowLayout {
        anchors.fill: parent
        spacing: 14

        GlassPanel {
            Layout.preferredWidth: 390
            Layout.minimumWidth: 330
            Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 8

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "People You Have Met"; Layout.fillWidth: true }
                    Text { text: gameBridge.knownNpcs.length; color: "#66dcb0"; font.bold: true }
                }
                Text {
                    text: gameBridge.knownNpcs.length === 0 ? "Their stories appear only after your paths cross." : "Tracked fates remain at the top. Death does not erase a chronicle."
                    color: "#6f7c97"
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
                ListView {
                    id: npcList
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 6
                    model: gameBridge.knownNpcs
                    ScrollBar.vertical: ScrollBar { }
                    delegate: Rectangle {
                        required property var modelData
                        width: npcList.width
                        height: 76
                        radius: 10
                        color: mouse.containsMouse ? "#203554" : "#122039"
                        border.color: modelData.tracked ? "#d6af59" : "#263b5e"
                        border.width: modelData.tracked ? 1 : 0

                        Column {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 4
                            Row {
                                spacing: 7
                                Text { text: modelData.tracked ? "★" : (modelData.alive ? "●" : "†"); color: modelData.tracked ? "#e1bd64" : (modelData.alive ? "#64d7ac" : "#8a5260"); font.bold: true }
                                Text { text: modelData.name; color: "#e1e7f3"; font.pixelSize: 13; font.bold: true }
                            }
                            Text { text: modelData.realm + " Lv " + modelData.level + "  •  " + modelData.region; color: "#8897b3"; font.pixelSize: 10; elide: Text.ElideRight; width: parent.width }
                            Text { text: "Talent " + modelData.talent + "  •  Luck " + modelData.luck + (modelData.fated ? "  •  unusual fate" : ""); color: modelData.fated ? "#b99be9" : "#62728f"; font.pixelSize: 9 }
                        }
                        MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: gameBridge.selectNpc(modelData.id) }
                    }
                }
            }
        }

        GlassPanel {
            Layout.fillWidth: true
            Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text { text: gameBridge.selectedNpc.name || "Select a fate"; color: gameBridge.selectedNpc.alive === false ? "#a76878" : "#67deb0"; font.pixelSize: 22; font.weight: Font.DemiBold }
                        Text {
                            text: gameBridge.selectedNpc.name ? ((gameBridge.selectedNpc.alive ? "Alive" : "Dead") + "  •  " + gameBridge.selectedNpc.realm + " Lv " + gameBridge.selectedNpc.level + "  •  " + gameBridge.selectedNpc.region) : "Choose someone from the left to read the life the world generated for them."
                            color: "#8593ad"
                            font.pixelSize: 11
                        }
                    }
                    Button {
                        visible: !!gameBridge.selectedNpc.name
                        text: gameBridge.selectedNpc.tracked ? "Stop Tracking" : "Track Fate"
                        implicitWidth: 130
                        implicitHeight: 36
                        background: Rectangle { radius: 8; color: parent.hovered ? "#355073" : "#293e60"; border.color: gameBridge.selectedNpc.tracked ? "#d5ae58" : "#3f587e" }
                        contentItem: Text { text: parent.text; color: "#e4eaf4"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 11; font.bold: true }
                        onClicked: gameBridge.toggleSelectedNpcTracking()
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#293a5b" }

                GridLayout {
                    visible: !!gameBridge.selectedNpc.name
                    columns: 4
                    columnSpacing: 18
                    rowSpacing: 6
                    Text { text: "Sect"; color: "#71809b"; font.pixelSize: 10 }
                    Text { text: gameBridge.selectedNpc.sect || "—"; color: "#d4dceb"; font.pixelSize: 10 }
                    Text { text: "Current action"; color: "#71809b"; font.pixelSize: 10 }
                    Text { text: gameBridge.selectedNpc.action || "—"; color: "#d4dceb"; font.pixelSize: 10 }
                    Text { text: "Talent / Luck"; color: "#71809b"; font.pixelSize: 10 }
                    Text { text: (gameBridge.selectedNpc.talent || 0) + " / " + (gameBridge.selectedNpc.luck || 0); color: "#d4dceb"; font.pixelSize: 10 }
                    Text { text: "Progress"; color: "#71809b"; font.pixelSize: 10 }
                    Text { text: Number(gameBridge.selectedNpc.progress || 0).toFixed(1) + "%"; color: "#d4dceb"; font.pixelSize: 10 }
                }
                Text { visible: !!gameBridge.selectedNpc.name; text: "Traits: " + (gameBridge.selectedNpc.traits || "Unknown"); color: "#8f9db5"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: !!gameBridge.selectedNpc.name; text: "Goals: " + (gameBridge.selectedNpc.goals || "Unknown"); color: "#8f9db5"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "Fate Chronicle"; Layout.fillWidth: true }
                    Text { text: "meaningful moments • newest first"; color: "#62738f"; font.pixelSize: 9 }
                }

                ListView {
                    id: fateLog
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 8
                    model: gameBridge.selectedNpcEvents
                    reuseItems: true
                    ScrollBar.vertical: ScrollBar { }

                    delegate: Rectangle {
                        required property var modelData
                        width: fateLog.width
                        height: Math.max(72, fateMessage.implicitHeight + 28)
                        radius: 10
                        color: "#111d34"
                        border.color: modelData.type === "death" || modelData.type === "npc_death" ? "#6a3a4a" : "#263a59"

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 12

                            ColumnLayout {
                                Layout.preferredWidth: 72
                                Layout.alignment: Qt.AlignTop
                                spacing: 2
                                Text { text: "D" + (modelData.day || 1); color: "#62d6ae"; font.family: "Consolas"; font.pixelSize: 9; font.bold: true }
                                Text { text: "H" + (modelData.hour || 0); color: "#6d7e99"; font.family: "Consolas"; font.pixelSize: 8 }
                                Text { text: "T" + modelData.tick; color: "#52647f"; font.family: "Consolas"; font.pixelSize: 8 }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                Text {
                                    text: modelData.title || "Event"
                                    color: modelData.type === "death" || modelData.type === "npc_death" ? "#e28a9a" : "#dfe6f3"
                                    font.pixelSize: 11
                                    font.bold: true
                                }
                                Text {
                                    id: fateMessage
                                    text: modelData.message
                                    color: "#c2ccdc"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                            }
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: fateLog.count === 0
                        text: gameBridge.selectedNpc.name ? "No recorded turning points yet." : "Select a fate to read its chronicle."
                        color: "#667792"
                        font.pixelSize: 11
                    }
                }
            }
        }
    }
}
