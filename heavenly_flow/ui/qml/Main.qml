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
    color: "#0d1424"

    property int currentPage: 0
    property string toastText: ""
    property bool toastSuccess: true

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
            color: "#111b30"
            border.color: "#243553"

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 22
                anchors.rightMargin: 22
                spacing: 18

                RowLayout {
                    spacing: 10
                    Rectangle {
                        width: 36; height: 36; radius: 10
                        color: "#273b62"; border.color: "#6a78b1"
                        Text { anchors.centerIn: parent; text: "☯"; color: "#d9c678"; font.pixelSize: 21 }
                    }
                    ColumnLayout {
                        spacing: 0
                        Text { text: "HEAVENLY FLOW"; color: "#edf1f9"; font.pixelSize: 17; font.weight: Font.DemiBold; font.letterSpacing: 1.0 }
                        Text { text: "天道流转  •  living cultivation world"; color: "#6f7d99"; font.pixelSize: 9 }
                    }
                }

                Item { Layout.fillWidth: true }

                Rectangle {
                    implicitWidth: timeRow.implicitWidth + 24
                    implicitHeight: 40
                    radius: 9
                    color: "#0e192c"
                    border.color: "#283a5b"
                    Row {
                        id: timeRow
                        anchors.centerIn: parent
                        spacing: 9
                        Text { text: "DAY " + gameBridge.gameTime.day; color: "#67ddb0"; font.family: "Consolas"; font.pixelSize: 11; font.bold: true }
                        Text { text: "·"; color: "#53617b" }
                        Text { text: "HOUR " + gameBridge.gameTime.hour; color: "#bfc8da"; font.family: "Consolas"; font.pixelSize: 11 }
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
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                Layout.preferredWidth: 194
                Layout.fillHeight: true
                color: "#0f182a"
                border.color: "#1d2b45"

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 5

                    Text {
                        text: "OBSERVE"
                        color: "#53627d"
                        font.pixelSize: 9
                        font.bold: true
                        font.letterSpacing: 1.2
                        Layout.leftMargin: 10
                        Layout.topMargin: 8
                        Layout.bottomMargin: 4
                    }
                    NavButton { Layout.fillWidth: true; text: "World"; glyph: "◉"; selected: window.currentPage === 0; onClicked: window.currentPage = 0 }
                    NavButton { Layout.fillWidth: true; text: "Cultivator"; glyph: "☯"; selected: window.currentPage === 1; onClicked: window.currentPage = 1 }
                    NavButton { Layout.fillWidth: true; text: "Fates"; glyph: "✦"; selected: window.currentPage === 2; onClicked: window.currentPage = 2 }
                    NavButton { Layout.fillWidth: true; text: "Inventory"; glyph: "◇"; selected: window.currentPage === 3; onClicked: window.currentPage = 3 }
                    NavButton { Layout.fillWidth: true; text: "Battles"; glyph: "⚔"; selected: window.currentPage === 4; onClicked: window.currentPage = 4 }
                    NavButton { Layout.fillWidth: true; text: "Sects"; glyph: "⌂"; selected: window.currentPage === 5; onClicked: window.currentPage = 5 }
                    NavButton { Layout.fillWidth: true; text: "Chronicle"; glyph: "≡"; selected: window.currentPage === 6; onClicked: window.currentPage = 6 }

                    Item { Layout.fillHeight: true }

                    Rectangle { Layout.fillWidth: true; height: 1; color: "#22314b" }
                    Text {
                        Layout.fillWidth: true
                        Layout.leftMargin: 10
                        Layout.bottomMargin: 8
                        text: (gameBridge.player.realm || "") + "\n" + (gameBridge.player.region || "")
                        color: "#65748f"
                        font.pixelSize: 9
                        lineHeight: 1.4
                        elide: Text.ElideRight
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: "#0d1424"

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
        visible: gameBridge.rebirthState.pending === true
        color: "#d9070c18"
        z: 80

        MouseArea { anchors.fill: parent }

        Rectangle {
            anchors.centerIn: parent
            width: Math.min(parent.width - 80, 920)
            height: Math.min(parent.height - 80, 720)
            radius: 18
            color: "#111d32"
            border.color: "#8d6e45"
            border.width: 2

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 24
                spacing: 13

                Text { text: "LIFE ENDED"; color: "#e3bd6a"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 2.0; Layout.alignment: Qt.AlignHCenter }
                Text {
                    text: (gameBridge.rebirthState.summary.name || "A cultivator") + " has returned to the cycle"
                    color: "#f0f3f9"; font.pixelSize: 23; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: "Age " + Number(gameBridge.rebirthState.summary.age || 0).toFixed(1) + "  •  " + (gameBridge.rebirthState.summary.realm || "Unknown realm") + "\n" + (gameBridge.rebirthState.summary.cause || "Fate reached its end")
                    color: "#9eabc0"; font.pixelSize: 11; horizontalAlignment: Text.AlignHCenter; Layout.alignment: Qt.AlignHCenter
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#35425b" }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Repeater {
                        model: [
                            {label: "Dao Points", value: gameBridge.rebirthState.daoPoints || 0},
                            {label: "Battles", value: gameBridge.rebirthState.summary.battles || 0},
                            {label: "Victories", value: gameBridge.rebirthState.summary.victories || 0},
                            {label: "Breakthroughs", value: gameBridge.rebirthState.summary.breakthroughs || 0}
                        ]
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; height: 70; radius: 9; color: "#0d1728"; border.color: "#283955"
                            Column { anchors.centerIn: parent; spacing: 4
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.value; color: "#65ddb0"; font.pixelSize: 18; font.bold: true }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.label; color: "#71819b"; font.pixelSize: 9 }
                            }
                        }
                    }
                }

                Text { text: "Choose what echoes into the next incarnation"; color: "#e5ebf5"; font.pixelSize: 14; font.bold: true }

                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 14; rowSpacing: 10

                    Text { text: "Rebirth perk"; color: "#8090aa"; font.pixelSize: 10 }
                    ComboBox {
                        id: perkCombo; Layout.fillWidth: true
                        model: gameBridge.rebirthState.perks || []
                        textRole: "name"; valueRole: "id"
                        delegate: ItemDelegate {
                            required property var modelData
                            width: perkCombo.width
                            enabled: modelData.affordable !== false
                            contentItem: Text { text: modelData.name + (modelData.cost > 0 ? "  •  " + modelData.cost + " Dao" : ""); color: modelData.affordable === false ? "#5f6675" : "#dce4f2"; font.pixelSize: 10; verticalAlignment: Text.AlignVCenter }
                        }
                    }

                    Text { text: "Remember one technique"; color: "#8090aa"; font.pixelSize: 10 }
                    ComboBox { id: techniqueCombo; Layout.fillWidth: true; model: gameBridge.rebirthState.techniques || []; textRole: "name"; valueRole: "id" }

                    Text { text: "Carry one legacy item"; color: "#8090aa"; font.pixelSize: 10 }
                    ComboBox { id: itemCombo; Layout.fillWidth: true; model: gameBridge.rebirthState.items || []; textRole: "name"; valueRole: "name" }
                }

                Text {
                    Layout.fillWidth: true
                    text: "The world will continue for 1–3 years without you. NPCs may age, die, rise, wage wars and remember the previous incarnation."
                    color: "#7b8aa4"; font.pixelSize: 10; wrapMode: Text.WordWrap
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
}
