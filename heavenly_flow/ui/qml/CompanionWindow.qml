import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

ApplicationWindow {
    id: window
    visible: true
    width: 452
    height: compactMode ? 486 : 720
    minimumWidth: 420
    maximumWidth: 520
    minimumHeight: compactMode ? 440 : 620
    maximumHeight: compactMode ? 520 : 860
    color: "transparent"
    title: "Heavenly Flow · Тихая культивация"
    flags: Qt.Window | Qt.FramelessWindowHint | (pinned ? Qt.WindowStaysOnTopHint : 0)

    property bool compactMode: false
    property bool pinned: true
    property var cultivation: companionBridge.state
    property string toastTitle: ""
    property string toastDetail: ""

    Behavior on height { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

    onClosing: companionBridge.saveNow()

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: 18
        color: "#f1ead9"
        border.color: "#8b7b60"
        border.width: 1
        clip: true

        Rectangle {
            anchors.fill: parent
            color: "transparent"
            opacity: 0.32
            Canvas {
                anchors.fill: parent
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.strokeStyle = "#6f806f"
                    ctx.globalAlpha = 0.15
                    ctx.lineWidth = 1
                    for (var y = 26; y < height; y += 34) {
                        ctx.beginPath()
                        ctx.moveTo(0, y)
                        ctx.bezierCurveTo(width * 0.28, y - 7, width * 0.68, y + 8, width, y - 2)
                        ctx.stroke()
                    }
                }
            }
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 48
                color: "#e5dcc8"
                border.color: "#b9aa8d"
                border.width: 0

                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.LeftButton
                    onPressed: window.startSystemMove()
                    onDoubleClicked: window.compactMode = !window.compactMode
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 16
                    anchors.rightMargin: 10
                    spacing: 8

                    Rectangle {
                        width: 25; height: 25; radius: 12
                        color: "#314f49"
                        Text { anchors.centerIn: parent; text: "气"; color: "#f5e9c8"; font.pixelSize: 14; font.family: "Microsoft YaHei" }
                    }
                    Column {
                        Layout.fillWidth: true
                        spacing: 0
                        Text { text: "НЕБЕСНЫЙ ПОТОК"; color: "#30443f"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.2 }
                        Text { text: "тихая культивация"; color: "#7f755f"; font.pixelSize: 9 }
                    }

                    Repeater {
                        model: [
                            { glyph: window.pinned ? "◆" : "◇", tip: window.pinned ? "Открепить от переднего плана" : "Поверх других окон", action: "pin" },
                            { glyph: window.compactMode ? "▣" : "▤", tip: "Свернуть журнал", action: "compact" },
                            { glyph: "—", tip: "Свернуть окно", action: "minimize" },
                            { glyph: "×", tip: "Закрыть", action: "close" }
                        ]
                        delegate: Button {
                            required property var modelData
                            implicitWidth: 31; implicitHeight: 29
                            hoverEnabled: true
                            ToolTip.visible: hovered
                            ToolTip.text: modelData.tip
                            background: Rectangle {
                                radius: 7
                                color: parent.hovered ? (modelData.action === "close" ? "#c9897f" : "#cfc3aa") : "transparent"
                            }
                            contentItem: Text {
                                text: modelData.glyph
                                color: modelData.action === "close" && parent.hovered ? "#fffaf0" : "#5f5a4e"
                                font.pixelSize: modelData.action === "close" ? 18 : 13
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                            onClicked: {
                                if (modelData.action === "pin") window.pinned = !window.pinned
                                else if (modelData.action === "compact") window.compactMode = !window.compactMode
                                else if (modelData.action === "minimize") window.showMinimized()
                                else { companionBridge.saveNow(); Qt.quit() }
                            }
                        }
                    }
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: window.compactMode ? 260 : 322
                clip: true

                Image {
                    id: cultivatorArt
                    anchors.fill: parent
                    source: "../assets/companion/" + (window.cultivation.imageName || "cultivator-mortal.png")
                    fillMode: Image.PreserveAspectCrop
                    verticalAlignment: Image.AlignTop
                    asynchronous: true
                    sourceSize.width: 700
                    sourceSize.height: 700
                    transformOrigin: Item.Center
                    SequentialAnimation on scale {
                        loops: Animation.Infinite
                        NumberAnimation { from: 1.0; to: 1.012; duration: 4800; easing.type: Easing.InOutSine }
                        NumberAnimation { from: 1.012; to: 1.0; duration: 4800; easing.type: Easing.InOutSine }
                    }
                }

                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        GradientStop { position: 0.00; color: "#160f0c08" }
                        GradientStop { position: 0.58; color: "#05000000" }
                        GradientStop { position: 1.00; color: "#d8ece3d1" }
                    }
                }

                Repeater {
                    model: 11
                    delegate: Rectangle {
                        required property int index
                        width: 3 + index % 3
                        height: width
                        radius: width / 2
                        color: window.cultivation.accent || "#8fb8ab"
                        opacity: 0.16 + (index % 4) * 0.05
                        x: 30 + ((index * 71) % Math.max(100, parent.width - 60))
                        y: parent.height - 28 - ((index * 23) % 72)
                        SequentialAnimation on y {
                            loops: Animation.Infinite
                            running: true
                            PauseAnimation { duration: index * 170 }
                            NumberAnimation { to: parent.height - 120 - (index % 4) * 13; duration: 3400 + index * 190; easing.type: Easing.OutSine }
                            PropertyAction { value: parent.height - 24 }
                        }
                        SequentialAnimation on opacity {
                            loops: Animation.Infinite
                            NumberAnimation { from: 0.08; to: 0.42; duration: 1700 + index * 70 }
                            NumberAnimation { to: 0.0; duration: 1700 + index * 80 }
                        }
                    }
                }

                Rectangle {
                    anchors.left: parent.left
                    anchors.bottom: parent.bottom
                    anchors.margins: 17
                    width: identityColumn.implicitWidth + 22
                    height: 48
                    radius: 10
                    color: "#b8f1eadb"
                    border.color: "#78908370"
                    Column {
                        id: identityColumn
                        anchors.centerIn: parent
                        Text { text: window.cultivation.name || "Безымянный практик"; color: "#2f413d"; font.pixelSize: 12; font.bold: true }
                        Text { text: "бессмертное созерцание"; color: "#6c776a"; font.pixelSize: 9 }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 143
                color: "#e9e1d0"
                border.color: "#c8baa0"
                border.width: 0

                ColumnLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 20
                    anchors.rightMargin: 20
                    anchors.topMargin: 12
                    anchors.bottomMargin: 12
                    spacing: 7

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: window.cultivation.realmName || "Закалка тела"
                            color: "#263e39"
                            font.pixelSize: 16
                            font.bold: true
                            Layout.fillWidth: true
                        }
                        Rectangle {
                            implicitWidth: stageText.implicitWidth + 18; implicitHeight: 24; radius: 12
                            color: "#d5cbb5"; border.color: "#aa9a7d"
                            Text {
                                id: stageText; anchors.centerIn: parent
                                text: window.cultivation.atPeak ? "вершина" : ("ступень " + (window.cultivation.sublevel || 1) + "/" + (window.cultivation.sublevelCount || 9))
                                color: "#635b4c"; font.pixelSize: 9; font.bold: true
                            }
                        }
                    }

                    Item {
                        Layout.fillWidth: true; Layout.preferredHeight: 18
                        Rectangle { anchors.fill: parent; radius: 9; color: "#c9c0ae"; border.color: "#ad9f84" }
                        Rectangle {
                            height: parent.height; radius: 9
                            width: Math.max(height, parent.width * Math.max(0, Math.min(1, window.cultivation.stageProgress || 0)))
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "#426c62" }
                                GradientStop { position: 1; color: window.cultivation.accent || "#8fb8ab" }
                            }
                            Behavior on width { NumberAnimation { duration: 850; easing.type: Easing.OutCubic } }
                        }
                        Text {
                            anchors.centerIn: parent
                            text: (window.cultivation.progressPercent || 0).toFixed(1) + "%"
                            color: "#fffdf5"; style: Text.Outline; styleColor: "#70463d38"; font.pixelSize: 9; font.bold: true
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: window.cultivation.atPeak ? "Покой Золотого ядра" : "До следующего прорыва"; color: "#7b715f"; font.pixelSize: 9; Layout.fillWidth: true }
                        Text { text: window.cultivation.remainingText || ""; color: "#39564f"; font.pixelSize: 10; font.bold: true }
                    }

                    RowLayout {
                        Layout.fillWidth: true; spacing: 10
                        Text { text: "Весь путь"; color: "#8b806c"; font.pixelSize: 8 }
                        Rectangle {
                            Layout.fillWidth: true; Layout.preferredHeight: 4; radius: 2; color: "#c9c0ae"
                            Rectangle { height: parent.height; radius: 2; width: parent.width * Math.max(0, Math.min(1, window.cultivation.pathProgress || 0)); color: "#a07c3f" }
                        }
                        Text { text: (window.cultivation.stageIndex || 0) + "/" + (window.cultivation.totalStages || 36); color: "#776a55"; font.pixelSize: 8; font.bold: true }
                    }
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: !window.compactMode

                ColumnLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 18
                    anchors.rightMargin: 18
                    anchors.topMargin: 12
                    anchors.bottomMargin: 11
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "ЗАПИСИ УЕДИНЕНИЯ"; color: "#5d594e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.0; Layout.fillWidth: true }
                        Text { text: "каждые 20 минут"; color: "#918570"; font.pixelSize: 8 }
                    }

                    ListView {
                        id: journalList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        model: companionBridge.journal
                        spacing: 7
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                        delegate: Rectangle {
                            required property var modelData
                            width: journalList.width - 7
                            height: entryColumn.implicitHeight + 18
                            radius: 10
                            color: modelData.kind === "breakthrough" ? "#eee0bd" : "#e1d8c7"
                            border.color: modelData.kind === "breakthrough" ? "#bf9850" : "#c2b59c"
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 11; anchors.rightMargin: 11; anchors.topMargin: 8; anchors.bottomMargin: 8
                                spacing: 9
                                Rectangle {
                                    Layout.alignment: Qt.AlignTop
                                    width: 7; height: 7; radius: 4
                                    color: modelData.kind === "breakthrough" ? "#c89536" : (modelData.kind === "setback" ? "#a76f68" : "#66867c")
                                }
                                ColumnLayout {
                                    id: entryColumn
                                    Layout.fillWidth: true; spacing: 3
                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: modelData.title || "Запись"; color: "#45483f"; font.pixelSize: 10; font.bold: true; Layout.fillWidth: true }
                                        Text { text: modelData.stamp || ""; color: "#988b74"; font.pixelSize: 7 }
                                    }
                                    Text { text: modelData.text || ""; color: "#6a6558"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; lineHeight: 1.18 }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 31
                color: "#ded4c0"
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
                    Text { text: "●  РЕАЛЬНОЕ ВРЕМЯ"; color: "#577368"; font.pixelSize: 7; font.bold: true }
                    Item { Layout.fillWidth: true }
                    Text { text: "без ускорения  ·  автопрорыв  ·  без смерти"; color: "#837966"; font.pixelSize: 7 }
                }
            }
        }
    }

    Rectangle {
        id: toast
        z: 20
        anchors.horizontalCenter: parent.horizontalCenter
        y: 58
        width: parent.width - 40
        height: toastColumn.implicitHeight + 24
        radius: 13
        color: "#f3e6c5"
        border.color: "#c99b43"
        opacity: 0
        scale: 0.96
        Column {
            id: toastColumn
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4
            Text { text: window.toastTitle; color: "#735728"; font.pixelSize: 12; font.bold: true; width: parent.width; horizontalAlignment: Text.AlignHCenter }
            Text { text: window.toastDetail; color: "#6d6454"; font.pixelSize: 9; wrapMode: Text.WordWrap; width: parent.width; horizontalAlignment: Text.AlignHCenter }
        }
        SequentialAnimation {
            id: toastAnimation
            ParallelAnimation {
                NumberAnimation { target: toast; property: "opacity"; from: 0; to: 1; duration: 240 }
                NumberAnimation { target: toast; property: "scale"; from: 0.96; to: 1; duration: 240; easing.type: Easing.OutBack }
            }
            PauseAnimation { duration: 5600 }
            NumberAnimation { target: toast; property: "opacity"; to: 0; duration: 420 }
        }
    }

    Connections {
        target: companionBridge
        function onStateChanged() { window.cultivation = companionBridge.state }
        function onBreakthrough(title, detail) {
            window.toastTitle = title
            window.toastDetail = detail
            toastAnimation.restart()
        }
    }
}
