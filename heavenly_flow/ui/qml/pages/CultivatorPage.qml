import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    property int section: 0

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 42
            spacing: 8

            Text {
                text: gameBridge.player.name || "Cultivator"
                color: "#edf2fa"
                font.pixelSize: 19
                font.weight: Font.DemiBold
                Layout.fillWidth: true
            }

            Repeater {
                model: ["Overview", "Cultivation Method", "Combat Arts"]
                delegate: Button {
                    required property string modelData
                    required property int index
                    text: modelData
                    checkable: true
                    checked: root.section === index
                    implicitWidth: index === 1 ? 156 : 116
                    implicitHeight: 34
                    background: Rectangle {
                        radius: 8
                        color: parent.checked ? "#29466f" : (parent.hovered ? "#1d304f" : "#14223b")
                        border.color: parent.checked ? "#5b79ad" : "#2a3c5d"
                    }
                    contentItem: Text {
                        text: parent.text
                        color: parent.checked ? "#edf4ff" : "#8091ad"
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        font.pixelSize: 11
                        font.weight: parent.checked ? Font.DemiBold : Font.Normal
                    }
                    onClicked: root.section = index
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: root.section

            // ----------------------------------------------------------
            // Overview: everything important fits in one normal screen.
            // A Flickable still protects smaller laptop resolutions.
            // ----------------------------------------------------------
            Flickable {
                id: overviewFlick
                clip: true
                contentWidth: width
                contentHeight: Math.max(height + 1, overviewContent.implicitHeight + 190)
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { }

                ColumnLayout {
                    id: overviewContent
                    width: overviewFlick.width - 10
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 250
                        spacing: 12

                        GlassPanel {
                            Layout.preferredWidth: 355
                            Layout.fillHeight: true

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 14
                                spacing: 12

                                CultivatorAvatar {
                                    Layout.preferredWidth: 112
                                    Layout.fillHeight: true
                                    player: true
                                    accent: gameBridge.player.path === "Sword" ? "#e6c66f" : (gameBridge.player.path === "Body" ? "#da796c" : "#78c8e8")
                                    robeColor: gameBridge.player.path === "Sword" ? "#21385e" : (gameBridge.player.path === "Body" ? "#4b2b36" : "#253f50")
                                    showSword: gameBridge.player.path === "Sword"
                                    activity: gameBridge.player.activity || "cultivate"
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    spacing: 6
                                    Text {
                                        text: gameBridge.player.name || "Cultivator"
                                        color: "#f1f4fb"
                                        font.pixelSize: 19
                                        font.weight: Font.DemiBold
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        text: (gameBridge.player.realm || "") + "  •  Level " + (gameBridge.player.level || 1)
                                        color: "#67deb0"
                                        font.pixelSize: 11
                                    }
                                    Rectangle { Layout.fillWidth: true; height: 1; color: "#2b3b61" }

                                    Repeater {
                                        model: [
                                            ["Path", gameBridge.player.path || "—"],
                                            ["Region", gameBridge.player.region || "—"],
                                            ["Age", (gameBridge.player.age || 20) + " / " + (gameBridge.player.lifespan || "—")],
                                            ["Years Left", gameBridge.player.yearsRemaining === undefined ? "—" : gameBridge.player.yearsRemaining],
                                            ["HP", (gameBridge.player.hp || 0) + " / " + (gameBridge.player.maxHp || 0)],
                                            ["Qi", (gameBridge.player.qi || 0) + " / " + (gameBridge.player.maxQi || 0)],
                                            ["Wounds", gameBridge.player.woundSummary || "None"],
                                            ["Dao", gameBridge.player.daoPoints || 0]
                                        ]
                                        delegate: RowLayout {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            Text { text: modelData[0]; color: "#7585a4"; font.pixelSize: 9; Layout.fillWidth: true }
                                            Text { text: modelData[1]; color: "#d8dfed"; font.pixelSize: 9; font.bold: true; elide: Text.ElideRight }
                                        }
                                    }
                                    Item { Layout.fillHeight: true }
                                }
                            }
                        }

                        GlassPanel {
                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 17
                                spacing: 8

                                RowLayout {
                                    Layout.fillWidth: true
                                    SectionTitle { text: "Inner Sea — Cultivation"; Layout.fillWidth: true }
                                    Text {
                                        text: gameBridge.player.flowState || "Steady"
                                        color: "#69dcb0"
                                        font.pixelSize: 10
                                        font.bold: true
                                    }
                                }

                                Text {
                                    text: (gameBridge.player.realm || "") + "  Level " + (gameBridge.player.level || 1) + "  →  " + (gameBridge.player.next || "")
                                    color: "#98a5be"
                                    font.pixelSize: 11
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 36
                                    radius: 11
                                    color: "#0d172a"
                                    border.color: "#314466"
                                    clip: true

                                    Rectangle {
                                        width: parent.width * Math.max(0, Math.min(100, gameBridge.player.progress || 0)) / 100
                                        height: parent.height
                                        radius: 11
                                        gradient: Gradient {
                                            GradientStop { position: 0.0; color: "#2bcf98" }
                                            GradientStop { position: 0.55; color: "#51c7d8" }
                                            GradientStop { position: 1.0; color: "#7c72ff" }
                                        }
                                        Behavior on width { NumberAnimation { duration: 950; easing.type: Easing.OutCubic } }
                                    }

                                    Text {
                                        anchors.centerIn: parent
                                        text: Number(gameBridge.player.progress || 0).toFixed(2) + "%"
                                        color: "#f5f8ff"
                                        font.family: "Consolas"
                                        font.pixelSize: 12
                                        font.bold: true
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "Qi Flow ×" + Number(gameBridge.player.flow || 1).toFixed(2); color: "#63dcb0"; font.pixelSize: 10 }
                                    Item { Layout.fillWidth: true }
                                    Text { text: "+" + Number(gameBridge.player.gain || 0).toFixed(3) + "% / game hour"; color: "#7788a6"; font.pixelSize: 9 }
                                }

                                Item { Layout.fillHeight: true }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 9

                                    Button {
                                        text: "Breakthrough  " + (gameBridge.player.canBreakthrough ? Number(gameBridge.player.breakthroughChance || 0).toFixed(0) + "%" : "Not Ready")
                                        enabled: gameBridge.player.canBreakthrough === true
                                        Layout.fillWidth: true
                                        implicitHeight: 39
                                        background: Rectangle { radius: 9; color: parent.enabled ? (parent.hovered ? "#3a977a" : "#2d7f69") : "#30394a" }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? "white" : "#78839b"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.bold: true; font.pixelSize: 10 }
                                        onClicked: gameBridge.attemptBreakthrough()
                                    }

                                    Button {
                                        text: gameBridge.player.eyeReady ? "Observe Fate — Omen Present" : "Heavenly Eye — Dormant"
                                        enabled: gameBridge.player.eyeReady === true
                                        Layout.fillWidth: true
                                        implicitHeight: 39
                                        background: Rectangle { radius: 9; color: parent.enabled ? (parent.hovered ? "#b98832" : "#9d742c") : "#30394a" }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? "#fff4d7" : "#78839b"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.bold: true; font.pixelSize: 10 }
                                        onClicked: gameBridge.observeFate()
                                        ToolTip.visible: hovered
                                        ToolTip.text: gameBridge.player.eyeStatus || ""
                                    }
                                }
                            }
                        }
                    }

                    GlassPanel {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 94

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 10

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                SectionTitle { text: "Current Intent" }
                                Text {
                                    text: gameBridge.player.activity === "explore" ? "Wander between connected regions. More encounters and danger; natural cultivation pauses."
                                         : gameBridge.player.activity === "rest" ? "Recover HP and Qi in safety. Events become much rarer."
                                         : "Remain in closed-door cultivation and devote this hour to the Inner Sea."
                                    color: "#73839f"
                                    font.pixelSize: 9
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                            }

                            Repeater {
                                model: [
                                    { label: "Cultivate", mode: "cultivate", glyph: "☯" },
                                    { label: "Explore", mode: "explore", glyph: "➜" },
                                    { label: "Rest", mode: "rest", glyph: "◌" }
                                ]
                                delegate: Button {
                                    required property var modelData
                                    implicitWidth: 112
                                    implicitHeight: 42
                                    checked: gameBridge.player.activity === modelData.mode
                                    background: Rectangle {
                                        radius: 9
                                        color: parent.checked ? "#2c5f57" : (parent.hovered ? "#213653" : "#16253f")
                                        border.color: parent.checked ? "#5ac69f" : "#30476b"
                                    }
                                    contentItem: Text {
                                        text: modelData.glyph + "  " + modelData.label
                                        color: parent.checked ? "#dff9ee" : "#a4b0c5"
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                        font.pixelSize: 10
                                        font.bold: true
                                    }
                                    onClicked: gameBridge.setPlayerActivity(modelData.mode)
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 510
                        spacing: 12

                        GlassPanel {
                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 8
                                SectionTitle { text: "Character Stats" }
                                Text { text: "Technique and equipment bonuses are shown separately."; color: "#687792"; font.pixelSize: 9 }

                                GridLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    columns: width > 620 ? 2 : 1
                                    columnSpacing: 9
                                    rowSpacing: 7
                                    Repeater {
                                        model: gameBridge.playerStats
                                        delegate: StatRow {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            label: modelData.name
                                            value: modelData.value
                                            detail: modelData.detail
                                        }
                                    }
                                }
                            }
                        }

                        GlassPanel {
                            Layout.preferredWidth: 380
                            Layout.minimumWidth: 330
                            Layout.fillHeight: true

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 8
                                SectionTitle { text: "Equipment" }
                                Text {
                                    text: "Weapon • robe • two artifacts. Their effects feed directly into visible stats."
                                    color: "#687792"
                                    font.pixelSize: 9
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }

                                Repeater {
                                    model: gameBridge.equipment
                                    delegate: EquipmentSlot {
                                        required property var modelData
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        itemData: modelData
                                        onUnequipRequested: function(slot) { gameBridge.unequipSlot(slot) }
                                    }
                                }
                            }
                        }
                    }

                    Item { Layout.fillWidth: true; Layout.preferredHeight: 150 }
                }
            }

            CultivationMethodPanel { }

            // Combat arts are separate from the primary cultivation method.
            GlassPanel {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        SectionTitle { text: "Known Techniques"; Layout.fillWidth: true }
                        Text { text: "Active slots: " + (gameBridge.player.activeTechniqueCount || 0) + " / 6"; color: "#69dcb0"; font.pixelSize: 10; font.bold: true }
                    }
                    Text {
                        text: "Forms have authored roles, tells, counters and tag chains. Your policy determines when the combat AI spends each prepared slot."
                        color: "#74839e"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Rectangle {
                        visible: gameBridge.featureFlags.combat_stance === true
                        Layout.fillWidth: true
                        Layout.preferredHeight: 74
                        radius: 10
                        color: "#111f34"
                        border.color: "#30445f"
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 11; spacing: 10
                            ColumnLayout {
                                Layout.preferredWidth: 260; spacing: 3
                                Text { text: "STANCE POLICY"; color: "#6d82a1"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.0 }
                                DarkComboBox {
                                    Layout.fillWidth: true
                                    model: gameBridge.stanceView.policies || []
                                    textRole: "name"; valueRole: "id"
                                    currentIndex: {
                                        var rows = gameBridge.stanceView.policies || []
                                        for (var i = 0; i < rows.length; ++i) if (rows[i].id === gameBridge.stanceView.policy) return i
                                        return 0
                                    }
                                    onActivated: gameBridge.setCombatPolicy(currentValue)
                                }
                            }
                            Rectangle { width: 1; Layout.fillHeight: true; color: "#2a3c58" }
                            Repeater {
                                model: [
                                    {name: "OPENER", value: gameBridge.stanceView.opener || "Unassigned"},
                                    {name: "REACTION", value: gameBridge.stanceView.reaction || "Unassigned"},
                                    {name: "MOVEMENT", value: gameBridge.stanceView.movement || "Unassigned"},
                                    {name: "CORE", value: (gameBridge.stanceView.core || []).join(", ") || "Unassigned"}
                                ]
                                delegate: ColumnLayout {
                                    required property var modelData
                                    Layout.fillWidth: true; spacing: 3
                                    Text { text: modelData.name; color: "#657894"; font.pixelSize: 7; font.bold: true }
                                    Text { text: modelData.value; color: "#c7d2df"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                                }
                            }
                        }
                    }

                    ListView {
                        id: techniquesList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 9
                        model: gameBridge.techniques
                        ScrollBar.vertical: ScrollBar { }

                        delegate: Rectangle {
                            required property var modelData
                            width: techniquesList.width
                            height: 252
                            radius: 12
                            color: modelData.active ? "#172d3d" : "#111e35"
                            border.color: modelData.active ? "#4a9d83" : "#2a3b5b"
                            border.width: modelData.active ? 2 : 1

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 14
                                spacing: 14

                                Rectangle {
                                    width: 5
                                    Layout.fillHeight: true
                                    radius: 2
                                    color: modelData.color || "#7788aa"
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    spacing: 5

                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: modelData.name; color: modelData.color || "#edf2fa"; font.pixelSize: 15; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
                                        Text { text: modelData.rarity; color: modelData.color || "#98a6bf"; font.pixelSize: 10; font.bold: true }
                                    }

                                    Text {
                                        text: modelData.paths + "  •  " + modelData.element + "  •  " + modelData.concept
                                        color: "#8898b3"
                                        font.pixelSize: 10
                                        Layout.fillWidth: true
                                        elide: Text.ElideRight
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Mastery " + modelData.mastery + "/10"; color: "#63dcb0"; font.pixelSize: 10; font.bold: true }
                                        Rectangle {
                                            Layout.fillWidth: true
                                            height: 7
                                            radius: 4
                                            color: "#0a1426"
                                            Rectangle { width: parent.width * Math.max(0, Math.min(100, modelData.masteryProgress || 0)) / 100; height: parent.height; radius: 4; color: "#51c7a2"; Behavior on width { NumberAnimation { duration: 500 } } }
                                        }
                                    }

                                    Text { text: modelData.passive; color: "#c2cbdc"; font.pixelSize: 10; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                                    Text { text: "Flaw: " + modelData.drawback; color: "#cf7d86"; font.pixelSize: 9; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                                    Text { text: "Next insight: " + modelData.nextGrowth; color: "#74c5ad"; font.pixelSize: 9; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Combat form: " + modelData.move + (modelData.moveDetail ? " — " + modelData.moveDetail : ""); color: "#d0a96c"; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Roles: " + modelData.roles + "  •  Effects: " + modelData.effects; color: "#71c7ad"; font.pixelSize: 9; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Tell: " + modelData.tells; color: "#a9b5c7"; font.pixelSize: 8; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Countered by: " + modelData.counters; color: "#ca7d89"; font.pixelSize: 8; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Chain  requires [" + modelData.requires + "]  →  produces [" + modelData.produces + "]"; color: "#7d8fab"; font.pixelSize: 8; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Text { text: "Origin: " + modelData.origin; color: "#6f7e99"; font.pixelSize: 9; font.italic: true; Layout.fillWidth: true; elide: Text.ElideRight }
                                }

                                Button {
                                    Layout.preferredWidth: 112
                                    implicitHeight: 38
                                    text: modelData.active ? "Deactivate" : "Activate"
                                    background: Rectangle { radius: 8; color: parent.hovered ? (modelData.active ? "#814454" : "#337a67") : (modelData.active ? "#653744" : "#285f51") }
                                    contentItem: Text { text: parent.text; color: "#edf3fb"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    onClicked: modelData.active ? gameBridge.deactivateTechnique(modelData.id) : gameBridge.activateTechnique(modelData.id)
                                }
                            }
                        }
                    }

                    Text {
                        visible: gameBridge.techniques.length === 0
                        text: "No technique has been comprehended yet. Find a manual and study it from Inventory."
                        color: "#70809c"
                        font.pixelSize: 12
                        Layout.alignment: Qt.AlignHCenter
                    }
                }
            }
        }
    }
}
