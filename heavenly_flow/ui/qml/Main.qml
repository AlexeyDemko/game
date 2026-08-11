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
                    NavButton { Layout.fillWidth: true; text: "Sects"; glyph: "⚔"; selected: window.currentPage === 4; onClicked: window.currentPage = 4 }
                    NavButton { Layout.fillWidth: true; text: "Chronicle"; glyph: "≡"; selected: window.currentPage === 5; onClicked: window.currentPage = 5 }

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
                    SectsPage { }
                    ChroniclePage { }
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
