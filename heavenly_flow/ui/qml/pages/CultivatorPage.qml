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

            GlassPanel {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 3
                            Text { text: gameBridge.cultivationMethod.name || "No primary method"; color: "#e6d08c"; font.pixelSize: 20; font.weight: Font.DemiBold }
                            Text { text: (gameBridge.cultivationMethod.grade || "") + " · " + (gameBridge.cultivationMethod.archetype || ""); color: "#8e9db6"; font.pixelSize: 11 }
                        }
                        Rectangle {
                            Layout.preferredWidth: 180
                            Layout.preferredHeight: 58
                            radius: 9
                            color: "#192c2d"
                            border.color: "#527d70"
                            Column {
                                anchors.centerIn: parent
                                spacing: 4
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "CULTIVATION CORE"; color: "#6bc0a3"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.2 }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Efficiency ×" + Number(gameBridge.cultivationMethod.multiplier || 1).toFixed(3); color: "#e4eee9"; font.pixelSize: 14; font.bold: true }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#2e3d59" }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 12

                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            spacing: 10
                            SectionTitle { text: "Principle" }
                            Text { text: gameBridge.cultivationMethod.principle || ""; color: "#c8d2df"; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            SectionTitle { text: "Incomplete Scripture" }
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 92
                                radius: 9
                                color: "#2d222a"
                                border.color: "#714c5d"
                                Text { anchors.fill: parent; anchors.margins: 12; text: gameBridge.cultivationMethod.flaw || ""; color: "#d7a8b6"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                            }
                            SectionTitle { text: "Method Insight" }
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 12
                                radius: 6
                                color: "#101a29"
                                Rectangle { width: parent.width * (gameBridge.cultivationMethod.insight || 0) / 100; height: parent.height; radius: 6; color: "#6bbf9f"; Behavior on width { NumberAnimation { duration: 600 } } }
                            }
                            Text { text: Number(gameBridge.cultivationMethod.insight || 0).toFixed(1) + "% insight accumulated through cultivation"; color: "#7e8da7"; font.pixelSize: 9 }
                            Item { Layout.fillHeight: true }
                        }

                        Rectangle {
                            Layout.preferredWidth: 360
                            Layout.fillHeight: true
                            radius: 11
                            color: "#111f34"
                            border.color: "#30435f"
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 15
                                spacing: 10
                                SectionTitle { text: "Foundation Nodes" }
                                Text {
                                    text: "Unlike combat arts, this method defines how your entire cultivation foundation grows. Repair its circulation with specific resources."
                                    color: "#8392aa"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    Repeater {
                                        model: gameBridge.cultivationMethod.maxRefinements || 3
                                        delegate: Rectangle {
                                            required property int index
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 62
                                            radius: 9
                                            color: index < (gameBridge.cultivationMethod.refinements || 0) ? "#244438" : "#172439"
                                            border.color: index < (gameBridge.cultivationMethod.refinements || 0) ? "#69b394" : "#3a4962"
                                            Column { anchors.centerIn: parent; spacing: 3
                                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: index < (gameBridge.cultivationMethod.refinements || 0) ? "◆" : "◇"; color: index < (gameBridge.cultivationMethod.refinements || 0) ? "#79d4ad" : "#687891"; font.pixelSize: 18 }
                                                Text { text: "NODE " + (index + 1); color: "#8e9cb2"; font.pixelSize: 7; font.bold: true }
                                            }
                                        }
                                    }
                                }
                                Text { text: gameBridge.cultivationMethod.nextCondition || ""; color: "#dfc779"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Text { text: "Owned: " + (gameBridge.cultivationMethod.resourceOwned || 0) + " × " + (gameBridge.cultivationMethod.resource || "resource"); color: "#9daabd"; font.pixelSize: 9 }
                                Button {
                                    id: refineMethodButton
                                    Layout.fillWidth: true
                                    implicitHeight: 42
                                    text: "Refine cultivation method"
                                    enabled: gameBridge.cultivationMethod.canRefine === true
                                    background: Rectangle { radius: 8; color: refineMethodButton.enabled ? (refineMethodButton.hovered ? "#3d846d" : "#306c5a") : "#242e3e"; border.color: refineMethodButton.enabled ? "#61a98d" : "#394456" }
                                    contentItem: Text { text: refineMethodButton.text; color: refineMethodButton.enabled ? "#ecf7f2" : "#6f7b8e"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    onClicked: gameBridge.refineCultivationMethod()
                                }
                                Text { text: "Resources can be bought in settlements or earned from local commissions."; color: "#66758e"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Item { Layout.fillHeight: true }
                            }
                        }
                    }
                }
            }

            // Combat arts are separate from the primary cultivation method.
            GlassPanel {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        SectionTitle { text: "Known Techniques"; Layout.fillWidth: true }
                        Text { text: "Active slots: " + (gameBridge.player.activeTechniqueCount || 0) + " / 3"; color: "#69dcb0"; font.pixelSize: 10; font.bold: true }
                    }
                    Text {
                        text: "Manuals are studied from Inventory. Active techniques shape cultivation and become combat forms; mastery grows through use."
                        color: "#74839e"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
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
                            height: 208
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
