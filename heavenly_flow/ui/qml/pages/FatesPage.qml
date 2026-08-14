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
            Layout.preferredWidth: 430
            Layout.minimumWidth: 360
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 8

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "Fates You Have Touched"; Layout.fillWidth: true }
                    Text { text: gameBridge.knownNpcs.length; color: "#66dcb0"; font.bold: true }
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: gameBridge.fateCategories
                        delegate: Button {
                            required property string modelData
                            text: modelData
                            implicitHeight: 29
                            implicitWidth: Math.max(68, label.implicitWidth + 20)
                            checked: gameBridge.fateCategory === modelData
                            background: Rectangle {
                                radius: 7
                                color: parent.checked ? "#29466f" : (parent.hovered ? "#1e304d" : "#14223a")
                                border.color: parent.checked ? "#6686bb" : "#2b3d5d"
                            }
                            contentItem: Text {
                                id: label
                                text: parent.text
                                color: parent.checked ? "#eef4ff" : "#8493ad"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                font.pixelSize: 9
                                font.bold: parent.checked
                            }
                            onClicked: gameBridge.setFateCategory(modelData)
                        }
                    }
                }

                Text {
                    text: "Exceptional destinies are rare. Dead cultivators remain readable; archive ordinary threads you no longer want in the foreground."
                    color: "#6f7c97"
                    font.pixelSize: 9
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                ListView {
                    id: npcList
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 7
                    model: gameBridge.knownNpcs
                    ScrollBar.vertical: ScrollBar { }

                    delegate: Rectangle {
                        required property var modelData
                        width: npcList.width
                        height: 108
                        radius: 10
                        color: mouse.containsMouse ? "#203554" : "#122039"
                        border.color: modelData.tracked ? "#d6af59" : (modelData.fateColor || "#263b5e")
                        border.width: modelData.tracked || modelData.fateRank >= 2 ? 1 : 0
                        opacity: modelData.archived ? 0.62 : 1.0

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 10

                            Rectangle {
                                Layout.preferredWidth: 5
                                Layout.fillHeight: true
                                radius: 3
                                color: modelData.fateColor || "#7b879d"
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: modelData.tracked ? "★" : (modelData.alive ? "●" : "†"); color: modelData.tracked ? "#e1bd64" : (modelData.alive ? "#64d7ac" : "#a56676"); font.bold: true }
                                    Text { text: modelData.name; color: "#e1e7f3"; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: modelData.fateGrade || "Ordinary"; color: modelData.fateColor || "#7b879d"; font.pixelSize: 9; font.bold: true }
                                }
                                Text { text: modelData.realm + " Lv " + modelData.level + "  •  " + modelData.region; color: "#8897b3"; font.pixelSize: 9; elide: Text.ElideRight; Layout.fillWidth: true }
                                Text { text: "Age " + Number(modelData.age || 0).toFixed(1) + " / " + Number(modelData.lifespan || 0).toFixed(0) + "  •  Talent " + modelData.talent + "  •  Luck " + modelData.luck; color: "#62728f"; font.pixelSize: 8 }
                                Text { text: (modelData.relationship || "neutral") + "  " + (modelData.relationshipValue >= 0 ? "+" : "") + modelData.relationshipValue; color: modelData.relationshipValue < -20 ? "#db7888" : (modelData.relationshipValue > 25 ? "#68cba8" : "#6d7d99"); font.pixelSize: 8 }
                                Text {
                                    text: (modelData.travelling ? "➜ " : "• ") + (modelData.intent || "No observed intent") + (modelData.travelling ? "  ·  ETA " + modelData.eta + "h" : "")
                                    color: modelData.travelling ? "#d8b968" : "#7f91ad"; font.pixelSize: 8
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                            }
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
                        RowLayout {
                            Text { text: gameBridge.selectedNpc.name || "Select a fate"; color: gameBridge.selectedNpc.alive === false ? "#b26f80" : "#67deb0"; font.pixelSize: 21; font.weight: Font.DemiBold }
                            Rectangle {
                                visible: !!gameBridge.selectedNpc.name
                                width: fateLabel.implicitWidth + 18; height: 24; radius: 7
                                color: "#172238"; border.color: gameBridge.selectedNpc.fateColor || "#4d5d78"
                                Text { id: fateLabel; anchors.centerIn: parent; text: gameBridge.selectedNpc.fateGrade || "Ordinary"; color: gameBridge.selectedNpc.fateColor || "#9aa7bd"; font.pixelSize: 9; font.bold: true }
                            }
                        }
                        Text {
                            text: gameBridge.selectedNpc.name ? ((gameBridge.selectedNpc.alive ? "Alive" : "Dead") + "  •  " + gameBridge.selectedNpc.realm + " Lv " + gameBridge.selectedNpc.level + "  •  " + gameBridge.selectedNpc.region) : "Choose someone from the left to read the life the world generated for them."
                            color: "#8593ad"
                            font.pixelSize: 10
                        }
                    }
                    Button {
                        visible: !!gameBridge.selectedNpc.name
                        text: gameBridge.selectedNpc.tracked ? "Stop Tracking" : "Track Fate"
                        implicitWidth: 124; implicitHeight: 35
                        background: Rectangle { radius: 8; color: parent.hovered ? "#355073" : "#293e60"; border.color: gameBridge.selectedNpc.tracked ? "#d5ae58" : "#3f587e" }
                        contentItem: Text { text: parent.text; color: "#e4eaf4"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10; font.bold: true }
                        onClicked: gameBridge.toggleSelectedNpcTracking()
                    }
                    Button {
                        visible: !!gameBridge.selectedNpc.name
                        text: gameBridge.selectedNpc.archived ? "Restore" : "Archive"
                        implicitWidth: 92; implicitHeight: 35
                        background: Rectangle { radius: 8; color: parent.hovered ? "#463b52" : "#302b3e"; border.color: "#554867" }
                        contentItem: Text { text: parent.text; color: "#c7b9d4"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10 }
                        onClicked: gameBridge.toggleSelectedNpcArchived()
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#293a5b" }

                GridLayout {
                    visible: !!gameBridge.selectedNpc.name
                    columns: 4
                    columnSpacing: 18
                    rowSpacing: 6
                    Text { text: "Sect"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: (gameBridge.selectedNpc.sect || "—") + "  •  " + (gameBridge.selectedNpc.sectRank || "Unaffiliated"); color: "#d4dceb"; font.pixelSize: 9 }
                    Text { text: "Current action"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: gameBridge.selectedNpc.action || "—"; color: "#d4dceb"; font.pixelSize: 9 }
                    Text { text: "Age / lifespan"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: Number(gameBridge.selectedNpc.age || 0).toFixed(1) + " / " + Number(gameBridge.selectedNpc.lifespan || 0).toFixed(0); color: "#d4dceb"; font.pixelSize: 9 }
                    Text { text: "Talent / Luck"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: (gameBridge.selectedNpc.talent || 0) + " / " + (gameBridge.selectedNpc.luck || 0); color: "#d4dceb"; font.pixelSize: 9 }
                    Text { text: "Destiny escapes"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: gameBridge.selectedNpc.destinySaves || 0; color: "#d4dceb"; font.pixelSize: 9 }
                    Text { text: "Relationship"; color: "#71809b"; font.pixelSize: 9 }
                    Text { text: (gameBridge.selectedNpc.relationship || "neutral") + " " + (gameBridge.selectedNpc.relationshipValue || 0); color: "#d4dceb"; font.pixelSize: 9 }
                }

                Text { visible: !!gameBridge.selectedNpc.destinyNote; text: "✦ " + gameBridge.selectedNpc.destinyNote; color: gameBridge.selectedNpc.fateColor || "#9e8bbb"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: !!gameBridge.selectedNpc.name; text: "Traits: " + (gameBridge.selectedNpc.traits || "Unknown"); color: "#8f9db5"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: !!gameBridge.selectedNpc.name; text: "Goals: " + (gameBridge.selectedNpc.goals || "Unknown"); color: "#8f9db5"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: !!gameBridge.selectedNpc.memories && gameBridge.selectedNpc.memories !== "None yet"; text: "Memories with this incarnation: " + gameBridge.selectedNpc.memories; color: "#b18d9e"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: gameBridge.selectedNpc.alive === false && !!gameBridge.selectedNpc.deathCause; text: "☠ End: " + gameBridge.selectedNpc.deathCause; color: "#d48191"; font.pixelSize: 10; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Rectangle {
                    visible: !!gameBridge.selectedNpc.name && gameBridge.selectedNpc.alive !== false
                    Layout.fillWidth: true; Layout.preferredHeight: gameBridge.selectedNpc.travelling ? 138 : 118
                    radius: 10; color: "#101f34"; border.color: gameBridge.selectedNpc.travelling ? "#79653e" : "#2c4565"
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 11; spacing: 4
                        RowLayout { Layout.fillWidth: true
                            Text { text: "CURRENT INTENT"; color: "#62cfaa"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.0 }
                            Text { text: gameBridge.selectedNpc.lod || "known"; color: "#71839e"; font.pixelSize: 8 }
                            Item { Layout.fillWidth: true }
                            Text { text: Math.round(Number(gameBridge.selectedNpc.intentConfidence || 0) * 100) + "% · " + (gameBridge.selectedNpc.intentSource || "unknown source"); color: "#a39370"; font.pixelSize: 8 }
                        }
                        Text { text: gameBridge.selectedNpc.intent || "No current plan"; color: "#e0e7f1"; font.pixelSize: 11; font.bold: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                        Text { text: gameBridge.selectedNpc.intentWhy || ""; color: "#8393ac"; font.pixelSize: 8; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                        RowLayout {
                            visible: gameBridge.selectedNpc.travelling === true; Layout.fillWidth: true
                            Text { text: ((gameBridge.selectedNpc.journey || ({})).origin || "?") + "  →  " + ((gameBridge.selectedNpc.journey || ({})).destination || "?"); color: "#d5bd78"; font.pixelSize: 9; Layout.fillWidth: true; elide: Text.ElideRight }
                            Text { text: Number((gameBridge.selectedNpc.journey || ({})).progress || 0).toFixed(0) + "% · ETA " + ((gameBridge.selectedNpc.journey || ({})).eta || 0) + "h"; color: "#d5bd78"; font.family: "Consolas"; font.pixelSize: 9 }
                        }
                        RowLayout { Layout.fillWidth: true; spacing: 12
                            Text { text: "Trust " + ((gameBridge.selectedNpc.relationshipAxes || ({})).trust || 0); color: "#71bca8"; font.pixelSize: 8 }
                            Text { text: "Affection " + ((gameBridge.selectedNpc.relationshipAxes || ({})).affection || 0); color: "#bd8fa0"; font.pixelSize: 8 }
                            Text { text: "Respect " + ((gameBridge.selectedNpc.relationshipAxes || ({})).respect || 0); color: "#86aace"; font.pixelSize: 8 }
                            Text { text: "Fear " + ((gameBridge.selectedNpc.relationshipAxes || ({})).fear || 0); color: "#c17888"; font.pixelSize: 8 }
                            Text { text: "Obligation " + ((gameBridge.selectedNpc.relationshipAxes || ({})).obligation || 0); color: "#d1b267"; font.pixelSize: 8 }
                            Item { Layout.fillWidth: true }
                        }
                        Text {
                            text: "Primary scripture: " + ((gameBridge.selectedNpc.scripture || ({})).name || "unknown") + " · " + ((gameBridge.selectedNpc.scripture || ({})).grade || "unknown") + " · ceiling " + ((gameBridge.selectedNpc.scripture || ({})).realmCeiling || "unknown")
                            color: "#867fa6"; font.pixelSize: 8; Layout.fillWidth: true; elide: Text.ElideRight
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "Fate Chronicle"; Layout.fillWidth: true }
                    Text { text: "turning points • newest first"; color: "#62738f"; font.pixelSize: 9 }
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
                        height: Math.max(74, fateMessage.implicitHeight + 30)
                        radius: 10
                        color: "#111d34"
                        border.color: modelData.type === "death" || modelData.type === "npc_death" ? "#6a3a4a" : (modelData.type === "destiny_escape" ? "#644b7c" : "#263a59")

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 12
                            ColumnLayout {
                                Layout.preferredWidth: 72; Layout.alignment: Qt.AlignTop; spacing: 2
                                Text { text: "D" + (modelData.day || 1); color: "#62d6ae"; font.family: "Consolas"; font.pixelSize: 9; font.bold: true }
                                Text { text: "H" + (modelData.hour || 0); color: "#6d7e99"; font.family: "Consolas"; font.pixelSize: 8 }
                                Text { text: "T" + modelData.tick; color: "#52647f"; font.family: "Consolas"; font.pixelSize: 8 }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 4
                                Text { text: modelData.title || "Event"; color: modelData.type === "death" ? "#e28a9a" : "#dfe6f3"; font.pixelSize: 11; font.bold: true }
                                Text { id: fateMessage; text: modelData.message; color: "#c2ccdc"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            }
                        }
                    }

                    Text { anchors.centerIn: parent; visible: fateLog.count === 0; text: gameBridge.selectedNpc.name ? "No recorded turning points yet." : "Select a fate to read its chronicle."; color: "#667792"; font.pixelSize: 11 }
                }
            }
        }
    }
}
