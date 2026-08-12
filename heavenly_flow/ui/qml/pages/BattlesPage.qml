import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    property int playbackTurn: 9999
    property bool playing: false

    function resetPlayback() {
        playbackTurn = 0
        playing = false
    }

    Timer {
        id: playbackTimer
        interval: 700
        repeat: true
        running: root.playing
        onTriggered: {
            var entries = gameBridge.selectedBattle.log || []
            if (root.playbackTurn >= entries.length) {
                root.playing = false
                return
            }
            root.playbackTurn += 1
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 14

        GlassPanel {
            Layout.preferredWidth: 360
            Layout.minimumWidth: 320
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "Battles"; Layout.fillWidth: true }
                    Text { text: gameBridge.battles.length + " recorded"; color: "#697995"; font.pixelSize: 9 }
                }
                Text {
                    text: "Battles are resolved by the simulation, then replayed here turn by turn. Techniques, Qi and combat stats matter in the result."
                    color: "#73829d"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true
                }

                ListView {
                    id: battleList
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    model: gameBridge.battles
                    clip: true
                    spacing: 7
                    ScrollBar.vertical: ScrollBar { }

                    delegate: Rectangle {
                        required property var modelData
                        width: battleList.width
                        height: 92
                        radius: 10
                        color: gameBridge.selectedBattle.id === modelData.id ? "#21395c" : "#101d33"
                        border.width: gameBridge.selectedBattle.id === modelData.id ? 2 : 1
                        border.color: modelData.important ? "#9a5364" : "#2b3d5e"

                        Column {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 4
                            Row {
                                width: parent.width
                                spacing: 8
                                Text { text: "D" + modelData.day + " H" + modelData.hour; color: "#63d9ae"; font.family: "Consolas"; font.pixelSize: 9 }
                                Text { text: modelData.region; color: "#6f809e"; font.pixelSize: 9 }
                            }
                            Text {
                                width: parent.width
                                text: modelData.left + "  ⚔  " + modelData.right
                                color: "#e7edf8"; font.pixelSize: 12; font.bold: true; elide: Text.ElideRight
                            }
                            Text {
                                width: parent.width
                                text: modelData.turns + " turns  •  " + modelData.result
                                color: "#9aabc3"; font.pixelSize: 9; elide: Text.ElideRight
                            }
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                gameBridge.selectBattle(modelData.id)
                                root.resetPlayback()
                            }
                        }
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
                spacing: 11

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text {
                            text: gameBridge.selectedBattle.id ? ((gameBridge.selectedBattle.left.name || "?") + "  ⚔  " + (gameBridge.selectedBattle.right.name || "?")) : "Select a battle"
                            color: "#eef3fb"; font.pixelSize: 19; font.weight: Font.DemiBold
                        }
                        Text {
                            text: gameBridge.selectedBattle.id ? ((gameBridge.selectedBattle.region || "Unknown region") + "  •  " + (gameBridge.selectedBattle.turns || 0) + " turns") : "Combat history will appear here."
                            color: "#73839f"; font.pixelSize: 10
                        }
                    }
                    Button {
                        visible: !!gameBridge.selectedBattle.id
                        implicitWidth: 118; implicitHeight: 36
                        text: root.playing ? "Pause Replay" : (root.playbackTurn > 0 && root.playbackTurn < (gameBridge.selectedBattle.log || []).length ? "Continue" : "Replay")
                        background: Rectangle { radius: 8; color: parent.hovered ? "#3c806e" : "#2b6557" }
                        contentItem: Text { text: parent.text; color: "#eef5f3"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: {
                            if (root.playing) { root.playing = false; return }
                            if (root.playbackTurn >= (gameBridge.selectedBattle.log || []).length) root.playbackTurn = 0
                            root.playing = true
                        }
                    }
                    Button {
                        visible: !!gameBridge.selectedBattle.id
                        implicitWidth: 88; implicitHeight: 36
                        text: "Show All"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#344766" : "#263852" }
                        contentItem: Text { text: parent.text; color: "#dce5f4"; font.pixelSize: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: { root.playing = false; root.playbackTurn = 9999 }
                    }
                }

                RowLayout {
                    visible: !!gameBridge.selectedBattle.id
                    Layout.fillWidth: true
                    Layout.preferredHeight: 168
                    spacing: 12

                    Repeater {
                        model: [gameBridge.selectedBattle.left || {}, gameBridge.selectedBattle.right || {}]
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; Layout.fillHeight: true
                            radius: 11; color: "#101d33"; border.color: "#2b3e60"
                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 13; spacing: 5
                                Text { text: modelData.name || "Unknown"; color: "#eaf0f9"; font.pixelSize: 14; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { text: (modelData.path || "Unknown path") + "  •  Stage " + (modelData.stage || "?"); color: "#8798b4"; font.pixelSize: 9 }
                                GridLayout {
                                    columns: 4; Layout.fillWidth: true; columnSpacing: 8; rowSpacing: 5
                                    Text { text: "HP"; color: "#697a96"; font.pixelSize: 9 }
                                    Text { text: modelData.maxHp || 0; color: "#db7784"; font.pixelSize: 10; font.bold: true }
                                    Text { text: "Qi"; color: "#697a96"; font.pixelSize: 9 }
                                    Text { text: modelData.maxQi || 0; color: "#62bddd"; font.pixelSize: 10; font.bold: true }
                                    Text { text: "ATK"; color: "#697a96"; font.pixelSize: 9 }
                                    Text { text: Number(modelData.attack || 0).toFixed(1); color: "#e0bc6e"; font.pixelSize: 10; font.bold: true }
                                    Text { text: "DEF"; color: "#697a96"; font.pixelSize: 9 }
                                    Text { text: Number(modelData.defense || 0).toFixed(1); color: "#72d4b0"; font.pixelSize: 10; font.bold: true }
                                }
                                Text { text: "Techniques: " + ((modelData.skills || []).join(", ") || "none"); color: "#8f9fba"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                            }
                        }
                    }
                }

                Rectangle { visible: !!gameBridge.selectedBattle.id; Layout.fillWidth: true; height: 1; color: "#273956" }

                ListView {
                    id: combatLog
                    visible: !!gameBridge.selectedBattle.id
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    model: gameBridge.selectedBattle.log || []
                    clip: true
                    spacing: 6
                    ScrollBar.vertical: ScrollBar { }

                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        visible: index < root.playbackTurn
                        width: combatLog.width
                        height: visible ? Math.max(52, actionLine.implicitHeight + 20) : 0
                        radius: 8
                        color: String(modelData.action || "").indexOf("uses ") === 0 ? "#1b253d" : "#101a2e"
                        border.color: String(modelData.action || "").indexOf("uses ") === 0 ? "#695b85" : "#263750"

                        RowLayout {
                            anchors.fill: parent; anchors.margins: 9; spacing: 10
                            Text { text: "T" + modelData.turn; color: "#5fd6ad"; font.family: "Consolas"; font.pixelSize: 9; Layout.preferredWidth: 28 }
                            Text {
                                id: actionLine
                                Layout.fillWidth: true
                                text: (modelData.actor || "") + "  " + (modelData.action || "acts") + (modelData.target ? " → " + modelData.target : "") + "\n" + (modelData.result || "")
                                color: String(modelData.action || "").indexOf("uses ") === 0 ? "#d9c7ed" : "#c6d0e0"
                                font.pixelSize: 10; wrapMode: Text.WordWrap
                            }
                            Text { visible: (modelData.damage || 0) > 0; text: "−" + modelData.damage; color: "#e16f7d"; font.pixelSize: 12; font.bold: true }
                        }
                    }
                }

                Text {
                    visible: !gameBridge.selectedBattle.id
                    Layout.alignment: Qt.AlignHCenter | Qt.AlignVCenter
                    text: "No battle selected."
                    color: "#687995"; font.pixelSize: 12
                }
            }
        }
    }
}
