import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    property int playbackTurn: 9999
    property bool playing: false
    property var battle: gameBridge.selectedBattle || ({})
    property var entries: (battle && battle.log) ? battle.log : []
    property var currentEntry: {
        if (!entries || entries.length === 0 || playbackTurn <= 0) return ({})
        var idx = Math.min(entries.length, playbackTurn) - 1
        return entries[idx] || ({})
    }

    function visibleCount() {
        return Math.min(entries.length, playbackTurn)
    }

    function remainingHp(name, maxHp) {
        var hp = Number(maxHp || 0)
        var count = visibleCount()
        for (var i = 0; i < count; ++i) {
            var row = entries[i]
            if (row && row.target === name) hp -= Number(row.damage || 0)
        }
        return Math.max(0, hp)
    }

    function currentTurnNumber() {
        if (playbackTurn <= 0 || entries.length === 0) return 0
        return Number(currentEntry.turn || 0)
    }

    function joinLabels(rows, key) {
        if (!rows) return ""
        var values = []
        for (var i = 0; i < rows.length; ++i) values.push(rows[i][key] || "")
        return values.filter(function(value) { return value.length > 0 }).join(" · ")
    }

    function replay() {
        playbackTurn = 0
        playing = true
        combatLog.positionViewAtBeginning()
    }

    Timer {
        id: playbackTimer
        interval: 900
        repeat: true
        running: root.playing
        onTriggered: {
            if (root.playbackTurn >= root.entries.length) {
                root.playing = false
                return
            }
            root.playbackTurn += 1
            combatLog.positionViewAtIndex(Math.max(0, root.playbackTurn - 1), ListView.Visible)
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 14

        GlassPanel {
            Layout.preferredWidth: 330
            Layout.minimumWidth: 300
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 9

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: "Your Battles"; Layout.fillWidth: true }
                    Text { text: gameBridge.battles.length + " recorded"; color: "#697995"; font.pixelSize: 9 }
                }
                Text {
                    text: "Only battles involving your current incarnation appear here. NPC-only conflicts stay in their Fate Chronicles."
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
                        height: 90
                        radius: 10
                        color: root.battle.id === modelData.id ? "#21395c" : "#101d33"
                        border.width: root.battle.id === modelData.id ? 2 : 1
                        border.color: modelData.important ? "#9a5364" : "#2b3d5e"

                        Column {
                            anchors.fill: parent; anchors.margins: 11; spacing: 4
                            Row { width: parent.width; spacing: 8
                                Text { text: "D" + modelData.day + " H" + modelData.hour; color: "#63d9ae"; font.family: "Consolas"; font.pixelSize: 9 }
                                Text { text: modelData.place || modelData.region; color: "#6f809e"; font.pixelSize: 9 }
                            }
                            Text { width: parent.width; text: modelData.left + "  ⚔  " + modelData.right; color: "#e7edf8"; font.pixelSize: 12; font.bold: true; elide: Text.ElideRight }
                            Text { width: parent.width; text: modelData.turns + " turns  •  " + modelData.result + "  •  " + String(modelData.objective || "defeat").replace(/_/g, " "); color: "#9aabc3"; font.pixelSize: 9; elide: Text.ElideRight }
                        }
                        MouseArea {
                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                gameBridge.selectBattle(modelData.id)
                                root.playing = false
                                root.playbackTurn = 9999
                            }
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: battleList.count === 0
                        width: parent.width - 30
                        text: "No personal battles yet. Explore dangerous regions or cross paths with hostile cultivators."
                        color: "#6c7c98"; font.pixelSize: 10; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter
                    }
                }
            }
        }

        GlassPanel {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 9

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 1
                        Text {
                            text: root.battle.id ? ((root.battle.left.name || "?") + "  ⚔  " + (root.battle.right.name || "?")) : "Select a battle"
                            color: "#eef3fb"; font.pixelSize: 18; font.weight: Font.DemiBold
                        }
                        Text {
                            text: root.battle.id ? ((root.battle.place || root.battle.region || "Unknown place") + "  •  " + (root.battle.turns || 0) + " turns  •  " + (root.battle.result || "resolved")) : "Your combat history will appear here."
                            color: "#73839f"; font.pixelSize: 9
                        }
                    }
                    Button {
                        visible: !!root.battle.id
                        implicitWidth: 108; implicitHeight: 34
                        text: root.playing ? "Pause" : "Replay"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#3c806e" : "#2b6557" }
                        contentItem: Text { text: parent.text; color: "#eef5f3"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: root.playing ? root.playing = false : root.replay()
                    }
                    Button {
                        visible: !!root.battle.id
                        implicitWidth: 86; implicitHeight: 34
                        text: "Show All"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#344766" : "#263852" }
                        contentItem: Text { text: parent.text; color: "#dce5f4"; font.pixelSize: 10; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: { root.playing = false; root.playbackTurn = 9999 }
                    }
                }

                Rectangle {
                    visible: !!root.battle.id && !!root.battle.incident_id
                    Layout.fillWidth: true
                    Layout.preferredHeight: 112
                    radius: 10
                    color: "#111d31"
                    border.color: "#354b69"

                    GridLayout {
                        anchors.fill: parent; anchors.margins: 11
                        columns: 2; columnSpacing: 14; rowSpacing: 4
                        Text { text: "INCIDENT"; color: "#7284a1"; font.pixelSize: 8; font.bold: true }
                        Text { Layout.fillWidth: true; text: (root.battle.objective || "defeat").replace(/_/g, " ") + " · response " + (root.battle.player_response || "engage").replace(/_/g, " "); color: "#d8e2ef"; font.pixelSize: 9; elide: Text.ElideRight }
                        Text { text: "FORECAST"; color: "#7284a1"; font.pixelSize: 8; font.bold: true }
                        Text { Layout.fillWidth: true; text: String(root.battle.threat ? root.battle.threat.band : "unknown").toUpperCase() + " · " + (root.battle.threat ? root.battle.threat.winChanceMin : 0) + "–" + (root.battle.threat ? root.battle.threat.winChanceMax : 0) + "%"; color: "#d7b76f"; font.pixelSize: 9 }
                        Text { text: "WHY IT ENDED"; color: "#7284a1"; font.pixelSize: 8; font.bold: true }
                        Text { Layout.fillWidth: true; text: root.joinLabels(root.battle.aftermath ? root.battle.aftermath.topCauses : [], "label") || "No breakdown"; color: "#aebdd1"; font.pixelSize: 9; elide: Text.ElideRight }
                        Text { text: "AFTERMATH"; color: "#7284a1"; font.pixelSize: 8; font.bold: true }
                        Text { Layout.fillWidth: true; text: (root.joinLabels(root.battle.aftermath ? root.battle.aftermath.wounds : [], "name") || "No lasting wound") + " · " + (root.joinLabels(root.battle.aftermath ? root.battle.aftermath.ownershipTransfers : [], "itemName") || "No ownership transfer"); color: "#8fcbb5"; font.pixelSize: 9; elide: Text.ElideRight }
                        Text { text: "REPLAY"; color: "#7284a1"; font.pixelSize: 8; font.bold: true }
                        Text { Layout.fillWidth: true; text: root.battle.replay_link || ""; color: "#718aaa"; font.family: "Consolas"; font.pixelSize: 8; elide: Text.ElideRight }
                    }
                }

                // Compact arena. The figures and health bars react to the same
                // resolved log that the Chronicle uses; no combat math lives here.
                Rectangle {
                    visible: !!root.battle.id
                    Layout.fillWidth: true
                    Layout.preferredHeight: 250
                    radius: 12
                    color: "#0d182a"
                    border.color: "#293d5d"

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 12

                        ColumnLayout {
                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 5
                            Text { text: root.battle.left ? root.battle.left.name : ""; color: "#eef3fb"; font.pixelSize: 13; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                            CultivatorAvatar {
                                id: leftAvatar
                                Layout.preferredWidth: 105; Layout.preferredHeight: 130; Layout.alignment: Qt.AlignHCenter
                                accent: "#66d9b0"; robeColor: "#203b56"; showSword: !!(root.battle.left && root.battle.left.path === "Sword")
                                scale: root.currentEntry.target === (root.battle.left ? root.battle.left.name : "") ? 0.94 : 1.0
                                Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } }
                            }
                            Rectangle {
                                Layout.fillWidth: true; height: 10; radius: 5; color: "#202b3e"
                                Rectangle {
                                    width: parent.width * root.remainingHp(root.battle.left ? root.battle.left.name : "", root.battle.left ? root.battle.left.maxHp : 1) / Math.max(1, root.battle.left ? root.battle.left.maxHp : 1)
                                    height: parent.height; radius: 5; color: "#d96978"; Behavior on width { NumberAnimation { duration: 420 } }
                                }
                            }
                            RowLayout { Layout.fillWidth: true
                                Text { text: "HP " + Math.round(root.remainingHp(root.battle.left ? root.battle.left.name : "", root.battle.left ? root.battle.left.maxHp : 0)) + "/" + (root.battle.left ? root.battle.left.maxHp : 0); color: "#aeb9cc"; font.pixelSize: 8; Layout.fillWidth: true }
                                Text { text: "ATK " + Number(root.battle.left ? root.battle.left.attack : 0).toFixed(1) + "  DEF " + Number(root.battle.left ? root.battle.left.defense : 0).toFixed(1); color: "#7e91ae"; font.pixelSize: 8 }
                            }
                        }

                        ColumnLayout {
                            Layout.preferredWidth: 190; Layout.fillHeight: true; spacing: 8
                            Item { Layout.fillHeight: true }
                            Text { text: "TURN " + root.currentTurnNumber() + " / " + (root.battle.turns || 0); color: "#d9bd70"; font.family: "Consolas"; font.pixelSize: 10; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                            Text { text: root.currentEntry.actor || "Resolved battle"; color: "#edf2fa"; font.pixelSize: 11; font.bold: true; Layout.alignment: Qt.AlignHCenter; horizontalAlignment: Text.AlignHCenter }
                            Text {
                                Layout.fillWidth: true
                                text: root.currentEntry.action ? ((root.currentEntry.action || "") + (root.currentEntry.target ? "  →  " + root.currentEntry.target : "")) : "Press Replay to watch the exchange turn by turn."
                                color: "#9cabc1"; font.pixelSize: 9; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter
                            }
                            Text { visible: (root.currentEntry.damage || 0) > 0; text: "−" + (root.currentEntry.damage || 0); color: "#e4727f"; font.pixelSize: 18; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                            Item { Layout.fillHeight: true }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 5
                            Text { text: root.battle.right ? root.battle.right.name : ""; color: "#eef3fb"; font.pixelSize: 13; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                            Loader {
                                Layout.preferredWidth: 105; Layout.preferredHeight: 130; Layout.alignment: Qt.AlignHCenter
                                sourceComponent: root.battle.right && root.battle.right.kind === "beast" ? beastOpponent : cultivatorOpponent
                                scale: root.currentEntry.target === (root.battle.right ? root.battle.right.name : "") ? 0.94 : 1.0
                                Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } }
                                Component {
                                    id: beastOpponent
                                    BattleOpponent { accent: "#d48a73"; name: root.battle.right ? root.battle.right.name : "Spirit beast" }
                                }
                                Component {
                                    id: cultivatorOpponent
                                    CultivatorAvatar {
                                        accent: "#d48a73"; robeColor: "#4b3038"
                                        showSword: !!(root.battle.right && root.battle.right.path === "Sword")
                                    }
                                }
                            }
                            Rectangle {
                                Layout.fillWidth: true; height: 10; radius: 5; color: "#202b3e"
                                Rectangle {
                                    width: parent.width * root.remainingHp(root.battle.right ? root.battle.right.name : "", root.battle.right ? root.battle.right.maxHp : 1) / Math.max(1, root.battle.right ? root.battle.right.maxHp : 1)
                                    height: parent.height; radius: 5; color: "#d96978"; Behavior on width { NumberAnimation { duration: 420 } }
                                }
                            }
                            RowLayout { Layout.fillWidth: true
                                Text { text: "HP " + Math.round(root.remainingHp(root.battle.right ? root.battle.right.name : "", root.battle.right ? root.battle.right.maxHp : 0)) + "/" + (root.battle.right ? root.battle.right.maxHp : 0); color: "#aeb9cc"; font.pixelSize: 8; Layout.fillWidth: true }
                                Text { text: "ATK " + Number(root.battle.right ? root.battle.right.attack : 0).toFixed(1) + "  DEF " + Number(root.battle.right ? root.battle.right.defense : 0).toFixed(1); color: "#7e91ae"; font.pixelSize: 8 }
                            }
                        }
                    }
                }

                RowLayout {
                    visible: !!root.battle.id
                    Layout.fillWidth: true
                    Text { text: "Combat Chronicle"; color: "#dce5f3"; font.pixelSize: 11; font.bold: true; Layout.fillWidth: true }
                    Text { text: root.visibleCount() + " / " + root.entries.length + " actions shown"; color: "#70819d"; font.pixelSize: 8 }
                }

                ListView {
                    id: combatLog
                    visible: !!root.battle.id
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    model: root.entries
                    clip: true
                    spacing: 5
                    ScrollBar.vertical: ScrollBar { }

                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        visible: index < root.playbackTurn
                        width: combatLog.width
                        height: visible ? Math.max(48, actionLine.implicitHeight + 18) : 0
                        radius: 8
                        color: String(modelData.action || "").indexOf("uses ") === 0 ? "#1b253d" : "#101a2e"
                        border.color: String(modelData.action || "").indexOf("uses ") === 0 ? "#695b85" : "#263750"

                        RowLayout {
                            anchors.fill: parent; anchors.margins: 8; spacing: 9
                            Text { text: "T" + modelData.turn; color: "#5fd6ad"; font.family: "Consolas"; font.pixelSize: 8; Layout.preferredWidth: 26 }
                            Text {
                                id: actionLine; Layout.fillWidth: true
                                text: (modelData.actor || "") + "  " + (modelData.action || "acts") + (modelData.target ? " → " + modelData.target : "")
                                      + "\n" + (modelData.result || "")
                                      + (modelData.ruleId ? ("\n" + modelData.ruleId
                                          + (modelData.breakdown && modelData.breakdown.finalDamage ? (" · ATK " + modelData.breakdown.attack + " / DEF " + modelData.breakdown.defense + " / mitigation " + Math.round(100 * modelData.breakdown.mitigation) + "%") : "")) : "")
                                color: String(modelData.action || "").indexOf("uses ") === 0 ? "#d9c7ed" : "#c6d0e0"
                                font.pixelSize: 9; wrapMode: Text.WordWrap
                            }
                            Text { visible: (modelData.damage || 0) > 0; text: "−" + modelData.damage; color: "#e16f7d"; font.pixelSize: 11; font.bold: true }
                        }
                    }
                }

                Text {
                    visible: !root.battle.id
                    Layout.alignment: Qt.AlignHCenter | Qt.AlignVCenter
                    text: "No personal battle selected."
                    color: "#687995"; font.pixelSize: 12
                }
            }
        }
    }
}
