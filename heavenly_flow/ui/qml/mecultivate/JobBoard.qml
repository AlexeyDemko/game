import QtQuick
import QtQuick.Controls

// Работы места. Не список поручений, а то, на чём герой стоит: одна работа
// идёт, остальные ждут своего уровня.
Item {
    id: board

    property var jobs: ({})
    readonly property var rows: board.jobs.rows || []
    readonly property bool hasJobs: (board.jobs.placeId || "") !== ""

    implicitHeight: shell.height
    visible: board.hasJobs

    Rectangle {
        id: shell
        width: parent.width
        height: body.height + 22
        color: "#efe7d6"
        border.color: "#a89065"
        border.width: 1
        radius: 2

        Column {
            id: body
            x: 13
            y: 11
            width: parent.width - 26
            spacing: 7

            Row {
                width: parent.width
                spacing: 8
                Label {
                    text: "РАБОТА"
                    color: "#80652f"
                    font.pixelSize: 10
                    font.letterSpacing: 1.5
                }
                Item { width: parent.width - 190; height: 1 }
                Label {
                    text: (board.jobs.earned || 0) + " припасов заработано"
                    color: "#8a7f6d"
                    font.pixelSize: 10
                }
            }

            Label {
                width: parent.width
                visible: (board.jobs.shortNote || "") !== ""
                text: board.jobs.shortNote || ""
                color: "#8c3a2f"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            // Полный мешок — единственный честный повод уйти с работы:
            // дни продолжают уходить, а плата уже никуда не ложится.
            Label {
                width: parent.width
                visible: (board.jobs.fullNote || "") !== ""
                text: board.jobs.fullNote || ""
                color: "#8c5045"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Repeater {
                model: board.rows
                delegate: Rectangle {
                    required property var modelData
                    width: body.width
                    implicitHeight: line.height + 16
                    radius: 3
                    color: modelData.current ? "#e2ece2"
                           : (row.containsMouse ? "#f2ecdd" : "#f6f1e5")
                    border.color: modelData.current ? "#5d8e82" : "#cabfa9"
                    border.width: 1

                    Column {
                        id: line
                        x: 10
                        y: 8
                        width: parent.width - 20
                        spacing: 4

                        Row {
                            width: parent.width
                            spacing: 8
                            Label {
                                text: modelData.name
                                color: "#30453f"
                                font.pixelSize: 14
                                font.family: "Georgia"
                            }
                            Label {
                                text: "ур. " + modelData.level
                                color: modelData.current ? "#5d8e82" : "#8a7f6d"
                                font.pixelSize: 12
                            }
                            Item { width: Math.max(0, parent.width - 260); height: 1 }
                            Label {
                                text: modelData.income + " припасов в день"
                                color: "#6c6252"
                                font.pixelSize: 11
                            }
                        }

                        SmoothProgressBar {
                            width: parent.width
                            compact: true
                            visible: true
                            progress: modelData.progress
                            phaseKey: modelData.id + ":" + modelData.level
                            trackColor: "#d9cfba"
                            fillColor: modelData.current ? "#5d8e82" : "#a89065"
                        }

                        // Плата без еды не говорит, остаётся ли что-то:
                        // строка из движка уже вычла дневной расход.
                        Label {
                            width: parent.width
                            visible: (modelData.incomeLine || "") !== ""
                            text: modelData.incomeLine || ""
                            color: modelData.net > 0 ? "#3f6f5f" : "#8c3a2f"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            text: modelData.line
                            color: "#6c6252"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                        }

                        // Работа, которая отличается только платой, — это одна
                        // работа с разными числами. Чем она отличается по сути,
                        // должно быть написано на доске.
                        Label {
                            width: parent.width
                            visible: (modelData.gives || "") !== ""
                            text: "даёт: " + modelData.gives
                            color: "#5d8e82"
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            visible: (modelData.opens || "") !== ""
                            text: "откроет: " + modelData.opens
                            color: "#8a7f6d"
                            font.pixelSize: 10
                        }
                    }

                    MouseArea {
                        id: row
                        anchors.fill: parent
                        hoverEnabled: true
                        enabled: modelData.unlocked
                        // The surrounding service page must be scrollable.
                        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: {
                            if (modelData.current)
                                mecultivateBridge.stopJob();
                            else
                                mecultivateBridge.startJob(modelData.id);
                        }
                    }
                }
            }
        }
    }
}
