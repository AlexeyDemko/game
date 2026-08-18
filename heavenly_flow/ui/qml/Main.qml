import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "pages"

ApplicationWindow {
    id: window
    visible: true
    width: 1460
    height: 900
    minimumWidth: 1180
    minimumHeight: 720
    title: "Heavenly Flow - 天道流转"
    color: window.lightTheme ? "#d8e3df" : "#0d1424"

    property int currentPage: 0
    property bool lightTheme: false
    property string toastText: ""
    property bool toastSuccess: true
    property var rebirthStateSafe: gameBridge.rebirthState || ({})
    property var rebirthSummarySafe: (rebirthStateSafe && rebirthStateSafe.summary) ? rebirthStateSafe.summary : ({})
    property var debugStateSafe: gameBridge.debugState || ({})
    property var latestSituationSafe: gameBridge.latestSituation || ({})
    property var pendingCombatSafe: gameBridge.pendingCombat || ({})
    property var pendingCultivationSafe: (gameBridge.cultivationPlanner && gameBridge.cultivationPlanner.pending) ? gameBridge.cultivationPlanner.pending : ({})
    property var pendingStorySafe: gameBridge.pendingStory || ({})
    property var pendingPrologueSafe: gameBridge.pendingPrologue || ({})
    property var secondLifeReportSafe: gameBridge.secondLifeReport || ({})

    function speedColor(speed) {
        if (speed === "paused") return "#b7485a"
        if (speed === "x1") return "#33465f"
        if (speed === "x2") return "#8b6528"
        if (speed === "x4") return "#7f3f58"
        return "#28765f"
    }

    Connections {
        target: gameBridge
        function onToastRequested(message, success) {
            window.toastText = message
            window.toastSuccess = success
            toast.opacity = 1
            toastTimer.restart()
        }
        function onBattleAccepted(battleId) {
            window.currentPage = 4
        }
    }

    Timer {
        id: toastTimer
        interval: 3200
        repeat: false
        onTriggered: toast.opacity = 0
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            color: window.lightTheme ? "#edf2ec" : "#111b30"
            border.color: window.lightTheme ? "#b9c9c2" : "#243553"

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 22
                anchors.rightMargin: 22
                spacing: 18

                RowLayout {
                    spacing: 10
                    Rectangle {
                        width: 36; height: 36; radius: 10
                        color: window.lightTheme ? "#d8e5dd" : "#273b62"; border.color: window.lightTheme ? "#79958a" : "#6a78b1"
                        Text { anchors.centerIn: parent; text: "☯"; color: "#d9c678"; font.pixelSize: 21 }
                    }
                    ColumnLayout {
                        spacing: 0
                        Text { text: "HEAVENLY FLOW"; color: window.lightTheme ? "#243d45" : "#edf1f9"; font.pixelSize: 17; font.weight: Font.DemiBold; font.letterSpacing: 1.0 }
                        Text { text: "天道流转  •  " + gameBridge.t("app.subtitle", "living cultivation world"); color: window.lightTheme ? "#617b78" : "#6f7d99"; font.pixelSize: 9 }
                    }
                }

                Item { Layout.fillWidth: true }

                RowLayout {
                    spacing: 5

                    Repeater {
                        model: [
                            { id: "cultivation", label: gameBridge.t("debug.cultivation", "CULT ×10"), active: window.debugStateSafe.cultivationX10 === true },
                            { id: "immortal", label: gameBridge.t("debug.immortal", "IMMORTAL"), active: window.debugStateSafe.immortal === true },
                            { id: "breakthrough", label: gameBridge.t("debug.auto", "AUTO ↑"), active: window.debugStateSafe.autoBreakthrough === true }
                        ]
                        delegate: Button {
                            required property var modelData
                            implicitWidth: modelData.id === "immortal" ? 82 : 72
                            implicitHeight: 34
                            background: Rectangle {
                                radius: 7
                                color: modelData.active ? "#28765f" : (parent.hovered ? (window.lightTheme ? "#d5e2dc" : "#25334a") : (window.lightTheme ? "#e3ebe6" : "#18243a"))
                                border.width: 1
                                border.color: modelData.active ? "#67dcb0" : (window.lightTheme ? "#9db3aa" : "#344763")
                            }
                            contentItem: Text {
                                text: modelData.label
                                color: modelData.active ? "#f2fff8" : (window.lightTheme ? "#405b5b" : "#9ba9bf")
                                font.pixelSize: 9
                                font.bold: true
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            onClicked: {
                                if (modelData.id === "cultivation") gameBridge.toggleDebugCultivation()
                                else if (modelData.id === "immortal") gameBridge.toggleDebugImmortality()
                                else gameBridge.toggleDebugAutoBreakthrough()
                            }
                            ToolTip.visible: hovered
                            ToolTip.text: modelData.id === "cultivation" ? "Multiply cultivation practice by ten" : (modelData.id === "immortal" ? "Block every cause of player death" : "Attempt a breakthrough as soon as it becomes available")
                        }
                    }

                    Button {
                        implicitWidth: 50; implicitHeight: 34
                        background: Rectangle {
                            radius: 7
                            color: parent.hovered ? "#765527" : "#523f25"
                            border.color: "#a98243"
                        }
                        contentItem: Text { text: "⚔"; color: "#ffe7ae"; font.pixelSize: 15; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: gameBridge.debugForceCombat()
                        ToolTip.visible: hovered
                        ToolTip.text: "Create a valid local combat incident (danger places only)"
                    }

                    Button {
                        implicitWidth: 50; implicitHeight: 34
                        background: Rectangle {
                            radius: 7
                            color: parent.hovered ? "#873f50" : "#5e3040"
                            border.color: "#a85d70"
                        }
                        contentItem: Text { text: "☠"; color: "#ffe9ed"; font.pixelSize: 15; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: gameBridge.debugKillPlayer()
                        ToolTip.visible: hovered
                        ToolTip.text: "End the current incarnation"
                    }

                    Button {
                        implicitWidth: 54; implicitHeight: 34
                        background: Rectangle {
                            radius: 7
                            color: parent.hovered ? (window.lightTheme ? "#d5e2dc" : "#25334a") : (window.lightTheme ? "#e3ebe6" : "#18243a")
                            border.color: window.lightTheme ? "#9db3aa" : "#344763"
                        }
                        contentItem: Text {
                            text: "SAVE"
                            color: window.lightTheme ? "#405b5b" : "#9ba9bf"
                            font.pixelSize: 9; font.bold: true
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        }
                        onClicked: gameBridge.saveGame("manual_1")
                        ToolTip.visible: hovered
                        ToolTip.text: "Save to manual slot 1"
                    }

                    Button {
                        implicitWidth: 42; implicitHeight: 34
                        text: gameBridge.language === "ru" ? "RU" : "EN"
                        onClicked: gameBridge.setLanguage(gameBridge.language === "ru" ? "en" : "ru")
                        ToolTip.visible: hovered
                        ToolTip.text: "Русский / English"
                    }
                }

                Rectangle {
                    implicitWidth: timeRow.implicitWidth + 24
                    implicitHeight: 40
                    radius: 9
                    color: window.lightTheme ? "#dce7e0" : "#0e192c"
                    border.color: window.lightTheme ? "#a9beb4" : "#283a5b"
                    Row {
                        id: timeRow
                        anchors.centerIn: parent
                        spacing: 9
                        Text { text: gameBridge.t("time.day", "DAY") + " " + gameBridge.gameTime.day; color: "#67ddb0"; font.family: "Consolas"; font.pixelSize: 11; font.bold: true }
                        Text { text: "·"; color: "#53617b" }
                        Text { text: gameBridge.t("time.hour", "HOUR") + " " + gameBridge.gameTime.hour; color: window.lightTheme ? "#405a59" : "#bfc8da"; font.family: "Consolas"; font.pixelSize: 11 }
                        Text { text: "·"; color: "#53617b" }
                        Text { text: "T" + gameBridge.gameTime.tick; color: "#7586a6"; font.family: "Consolas"; font.pixelSize: 10 }
                    }
                }

                RowLayout {
                    spacing: 6
                    Repeater {
                        model: [
                            { label: "Pause", speed: "paused" },
                            { label: "×1", speed: "x1" },
                            { label: "×2", speed: "x2" },
                            { label: "×4", speed: "x4" },
                            { label: "×8", speed: "x8" }
                        ]
                        delegate: Button {
                            required property var modelData
                            implicitWidth: modelData.speed === "paused" ? 76 : 54
                            implicitHeight: 38
                            enabled: gameBridge.gameTime.speed !== modelData.speed
                            background: Rectangle {
                                radius: 8
                                color: parent.enabled ? (parent.hovered ? Qt.lighter(window.speedColor(modelData.speed), 1.15) : window.speedColor(modelData.speed)) : "#202b3e"
                                border.width: parent.enabled ? 0 : 1
                                border.color: "#4b5c78"
                            }
                            contentItem: Text {
                                text: modelData.label
                                color: parent.enabled ? "#f2f5fb" : "#7a879e"
                                font.pixelSize: 11
                                font.bold: true
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            onClicked: gameBridge.setSpeed(modelData.speed)
                        }
                    }
                }

                Button {
                    implicitWidth: 44
                    implicitHeight: 38
                    background: Rectangle {
                        radius: 8
                        color: parent.hovered ? (window.lightTheme ? "#cbdcd4" : "#27364f") : (window.lightTheme ? "#dce8e1" : "#18243a")
                        border.color: window.lightTheme ? "#9db4aa" : "#344763"
                    }
                    contentItem: Text {
                        text: window.lightTheme ? "☾" : "☀"
                        color: window.lightTheme ? "#385657" : "#f2d784"
                        font.pixelSize: 16
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: window.lightTheme = !window.lightTheme
                    ToolTip.visible: hovered
                    ToolTip.text: window.lightTheme ? "Switch to the original dark theme" : "Switch to the light theme"
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                Layout.preferredWidth: 194
                Layout.fillHeight: true
                color: window.lightTheme ? "#e7ede8" : "#0f182a"
                border.color: window.lightTheme ? "#b8c8c1" : "#1d2b45"

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 5

                    Text {
                        text: "OBSERVE"
                        color: window.lightTheme ? "#627a76" : "#53627d"
                        font.pixelSize: 9
                        font.bold: true
                        font.letterSpacing: 1.2
                        Layout.leftMargin: 10
                        Layout.topMargin: 8
                        Layout.bottomMargin: 4
                    }
                    NavButton { visible: gameBridge.featureFlags.nav_world !== false; Layout.fillWidth: true; text: "World"; glyph: "◉"; selected: window.currentPage === 0; onClicked: window.currentPage = 0 }
                    NavButton { visible: gameBridge.featureFlags.nav_cultivator !== false; Layout.fillWidth: true; text: "Cultivator"; glyph: "☯"; selected: window.currentPage === 1; onClicked: window.currentPage = 1 }
                    NavButton { visible: gameBridge.featureFlags.nav_fates === true; Layout.fillWidth: true; text: "Fates"; glyph: "✦"; selected: window.currentPage === 2; onClicked: window.currentPage = 2 }
                    NavButton { visible: gameBridge.featureFlags.nav_inventory === true; Layout.fillWidth: true; text: "Inventory"; glyph: "◇"; selected: window.currentPage === 3; onClicked: window.currentPage = 3 }
                    NavButton { visible: gameBridge.featureFlags.nav_battles === true; Layout.fillWidth: true; text: "Battles"; glyph: "⚔"; selected: window.currentPage === 4; onClicked: window.currentPage = 4 }
                    NavButton { visible: gameBridge.featureFlags.nav_sects === true; Layout.fillWidth: true; text: "Sects"; glyph: "⌂"; selected: window.currentPage === 5; onClicked: window.currentPage = 5 }
                    NavButton { visible: gameBridge.featureFlags.nav_chronicle === true; Layout.fillWidth: true; text: "Chronicle"; glyph: "≡"; selected: window.currentPage === 6; onClicked: window.currentPage = 6 }

                    Item { Layout.fillHeight: true }

                    Rectangle { Layout.fillWidth: true; height: 1; color: window.lightTheme ? "#bdcbc5" : "#22314b" }
                    Text {
                        Layout.fillWidth: true
                        Layout.leftMargin: 10
                        Layout.bottomMargin: 8
                        text: (gameBridge.player.realm || "") + "\n" + (gameBridge.player.region || "")
                        color: window.lightTheme ? "#58716e" : "#65748f"
                        font.pixelSize: 9
                        lineHeight: 1.4
                        elide: Text.ElideRight
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: window.lightTheme ? "#d8e3df" : "#0d1424"

                StackLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    currentIndex: window.currentPage
                    WorldPage { }
                    CultivatorPage { }
                    FatesPage { }
                    InventoryPage { }
                    BattlesPage { }
                    SectsPage { }
                    ChroniclePage {
                        onBattleRequested: function(battleId) {
                            gameBridge.selectBattle(battleId)
                            window.currentPage = 4
                        }
                    }
                }
            }
        }
    }

    Rectangle {
        id: rebirthVeil
        anchors.fill: parent
        visible: window.rebirthStateSafe.pending === true
        color: "#e6070c18"
        z: 80

        MouseArea { anchors.fill: parent }

        Rectangle {
            id: rebirthCard
            anchors.centerIn: parent
            width: Math.min(parent.width - 80, 940)
            height: Math.min(parent.height - 70, 760)
            radius: 18
            color: "#111d32"
            border.color: "#8d6e45"
            border.width: 2

            property var chosenPerk: {
                var rows = window.rebirthStateSafe.perks || []
                return perkCombo.currentIndex >= 0 && perkCombo.currentIndex < rows.length ? rows[perkCombo.currentIndex] : ({})
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 24
                spacing: 12

                Text { text: "LIFE ENDED"; color: "#e3bd6a"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 2.0; Layout.alignment: Qt.AlignHCenter }
                Text {
                    text: (window.rebirthSummarySafe.name || "A cultivator") + " has returned to the cycle"
                    color: "#f0f3f9"; font.pixelSize: 23; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: "Age " + Number(window.rebirthSummarySafe.age || 0).toFixed(1) + "  •  " + (window.rebirthSummarySafe.realm || "Unknown realm") + "\n" + (window.rebirthSummarySafe.cause || "Fate reached its end")
                    color: "#aab7cc"; font.pixelSize: 11; horizontalAlignment: Text.AlignHCenter; Layout.alignment: Qt.AlignHCenter
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#35425b" }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Repeater {
                        model: [
                            {label: "Dao Points", value: window.rebirthStateSafe.daoPoints || 0},
                            {label: "Battles", value: window.rebirthSummarySafe.battles || 0},
                            {label: "Victories", value: window.rebirthSummarySafe.victories || 0},
                            {label: "Breakthroughs", value: window.rebirthSummarySafe.breakthroughs || 0}
                        ]
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; height: 70; radius: 9; color: "#0d1728"; border.color: "#283955"
                            Column { anchors.centerIn: parent; spacing: 4
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.value; color: "#65ddb0"; font.pixelSize: 18; font.bold: true }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.label; color: "#8796af"; font.pixelSize: 9 }
                            }
                        }
                    }
                }

                Text { text: "Choose what echoes into the next incarnation"; color: "#e5ebf5"; font.pixelSize: 14; font.bold: true }

                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 14; rowSpacing: 10

                    Text { text: "Rebirth perk"; color: "#93a2bb"; font.pixelSize: 10 }
                    DarkComboBox {
                        id: perkCombo; Layout.fillWidth: true
                        model: window.rebirthStateSafe.perks || []
                        textRole: "name"; valueRole: "id"; enabledRole: "affordable"
                    }

                    Text { text: "Entrust one technique echo"; color: "#93a2bb"; font.pixelSize: 10 }
                    DarkComboBox { id: techniqueCombo; Layout.fillWidth: true; model: window.rebirthStateSafe.techniques || []; textRole: "name"; valueRole: "id" }

                    Text { text: "Entrust one legacy item"; color: "#93a2bb"; font.pixelSize: 10 }
                    DarkComboBox { id: itemCombo; Layout.fillWidth: true; model: window.rebirthStateSafe.items || []; textRole: "name"; valueRole: "name" }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 78
                    radius: 10
                    color: "#0d1728"
                    border.color: "#32445f"
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 12; spacing: 3
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: rebirthCard.chosenPerk.name || "No permanent perk selected"; color: "#e4c677"; font.pixelSize: 11; font.bold: true; Layout.fillWidth: true }
                            Text { text: (rebirthCard.chosenPerk.cost || 0) > 0 ? (rebirthCard.chosenPerk.cost + " Dao") : "No cost"; color: rebirthCard.chosenPerk.affordable === false ? "#d56f7c" : "#65dcb0"; font.pixelSize: 9; font.bold: true }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: rebirthCard.chosenPerk.description || "Dao Points persist between incarnations. A purchased rebirth perk becomes a permanent rule applied to future lives."
                            color: rebirthCard.chosenPerk.affordable === false ? "#7d6a72" : "#aebbd0"
                            font.pixelSize: 10; wrapMode: Text.WordWrap
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: "Rebirth does not reset the world. Time passes for 6–12 years. A chosen echo remains with an owner in the world and must be found; it is not free next-life inventory."
                    color: "#8d9bb3"; font.pixelSize: 10; wrapMode: Text.WordWrap
                }

                Item { Layout.fillHeight: true }

                Button {
                    Layout.fillWidth: true; implicitHeight: 48
                    text: "ENTER THE NEXT LIFE"
                    background: Rectangle { radius: 10; color: parent.hovered ? "#a47a35" : "#846129" }
                    contentItem: Text { text: parent.text; color: "#fff3d3"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    onClicked: gameBridge.completeRebirth(perkCombo.currentValue || "", techniqueCombo.currentValue || "", itemCombo.currentValue || "")
                }
            }
        }
    }

    Rectangle {
        id: toast
        opacity: 0
        visible: opacity > 0
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 28
        width: Math.min(620, toastLabel.implicitWidth + 42)
        height: Math.max(48, toastLabel.implicitHeight + 22)
        radius: 11
        color: window.toastSuccess ? "#253f38" : "#482b35"
        border.color: window.toastSuccess ? "#4f9f83" : "#a45c6f"
        z: 100
        Behavior on opacity { NumberAnimation { duration: 220 } }
        Text {
            id: toastLabel
            anchors.centerIn: parent
            width: parent.width - 28
            text: window.toastText
            color: "#eef3f8"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
        }
    }

    IncidentCard {
        id: incidentCard
        anchors.right: parent.right
        anchors.rightMargin: 24
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 24
        width: Math.min(440, parent.width - 48)
        situation: window.latestSituationSafe
        visible: !!window.latestSituationSafe.situationId && !window.pendingCombatSafe.incidentId && window.rebirthStateSafe.pending !== true && window.pendingPrologueSafe.pending !== true
                 && !window.pendingStorySafe.decisionId
        z: 70
        onDismissed: function(situationId) { gameBridge.dismissSituation(situationId) }
    }

    CombatAlert {
        anchors.fill: parent
        incident: window.pendingCombatSafe
        visible: !!window.pendingCombatSafe.incidentId && window.pendingCombatSafe.status === "pending" && window.pendingPrologueSafe.pending !== true
        z: 90
        onChoiceSelected: function(choiceId) { gameBridge.respondToCombat(choiceId) }
    }

    StoryChoiceAlert {
        anchors.fill: parent
        decision: window.pendingStorySafe
        visible: !!window.pendingStorySafe.decisionId && !window.pendingCombatSafe.incidentId && window.rebirthStateSafe.pending !== true && window.pendingPrologueSafe.pending !== true
        z: 91
        onChoiceSelected: function(decisionId, choiceId) { gameBridge.respondToStory(decisionId, choiceId) }
    }

    CultivationWarning {
        anchors.fill: parent
        warning: window.pendingCultivationSafe
        visible: window.pendingCultivationSafe.status === "warning"
        z: 92
        onResponseSelected: function(responseId) { gameBridge.respondCultivationWarning(responseId) }
    }

    PrologueOverlay {
        anchors.fill: parent
        prologue: window.pendingPrologueSafe
        visible: window.pendingPrologueSafe.pending === true
        z: 96
        onChoiceSelected: function(choiceId) { gameBridge.respondToPrologue(choiceId) }
        onSkipSelected: function(factId) { gameBridge.skipPrologue(factId) }
    }

    Rectangle {
        anchors.fill: parent
        visible: window.secondLifeReportSafe.pending === true && window.pendingPrologueSafe.pending !== true
        color: "#df0c1220"; z: 95
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent; width: Math.min(parent.width - 100, 760); height: Math.min(parent.height - 100, 620)
            radius: 12; color: "#142238"; border.color: "#ad8b52"; border.width: 2
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 24; spacing: 10
                Text { text: "МИР БЕЗ ВАС"; color: "#e2bf78"; font.pixelSize: 22; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: (window.secondLifeReportSafe.years || 0) + " лет спустя · " + (window.secondLifeReportSafe.context || "новая жизнь"); color: "#9fb0c9"; font.pixelSize: 11; Layout.alignment: Qt.AlignHCenter }
                Repeater {
                    model: window.secondLifeReportSafe.changes || []
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; implicitHeight: 52; radius: 7; color: "#0e192b"; border.color: "#2c4160"
                        Column { anchors.fill: parent; anchors.margins: 8; spacing: 2
                            Text { text: modelData.heading; color: "#d8c386"; font.pixelSize: 9; font.bold: true }
                            Text { width: parent.width; text: modelData.text; color: "#aab7cb"; font.pixelSize: 9; elide: Text.ElideRight }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                Button { Layout.fillWidth: true; implicitHeight: 42; text: "НАЧАТЬ ВТОРУЮ ЖИЗНЬ"; onClicked: gameBridge.acknowledgeSecondLifeReport() }
            }
        }
    }
}
