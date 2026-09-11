import QtQuick
import QtQuick.Controls

// Choices own the screen. Information does not: it becomes one compact paused
// card, with no dimmed world and no decorative footer text.
Item {
    id: root

    property var notice: ({})
    readonly property string kind: root.notice.kind || ""
    readonly property var choices: root.notice.choices || []
    readonly property bool largeCard: root.choices.length > 0
                                      || root.kind === "intro"
                                      || root.kind === "ending"

    function heading() {
        if (root.kind === "breakthrough") return "ИСПЫТАНИЕ";
        if (root.kind === "stage_passed") return "СТУПЕНЬ ПРОЙДЕНА";
        if (root.kind === "stage_failed") return "СРЫВ";
        if (root.kind === "encounter") return "ВСТРЕЧА";
        if (root.kind === "actor_pursuit") return "ПРЕСЛЕДОВАНИЕ";
        if (root.kind === "situation")
            return root.notice.context === "road" ? "СЛУЧАЙ В ДОРОГЕ"
                 : (root.notice.context === "local" ? "СЛУЧАЙ НА РАБОТЕ" : "ЛЮДИ");
        if (root.kind === "actor_meeting")
            return root.notice.meetingPhase === "competition" ? "СПОР ЗА НАХОДКУ"
                 : (root.notice.meetingPhase === "debt_call" ? "СРОК ДОЛГА" : "ЗНАКОМСТВО");
        if (root.kind === "discovery") return "ОБНАРУЖЕНО";
        if (root.kind === "clue") return "СЛЕД";
        if (root.kind === "world") return "МИР ИЗМЕНИЛСЯ";
        if (root.kind === "intro") return "НАЧАЛО";
        if (root.kind === "ending") return "ИТОГ ПРОХОЖДЕНИЯ";
        return "СОБЫТИЕ";
    }

    visible: root.kind !== ""
    z: 80

    Rectangle {
        anchors.fill: parent
        visible: root.largeCard
        color: "#7051483b"

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onPressed: {
                if (root.choices.length === 0 && root.kind !== "ending")
                    mecultivateBridge.dismissNotice();
            }
        }
    }

    Rectangle {
        id: card
        x: (parent.width - width) / 2
        y: root.largeCard ? (parent.height - height) / 2
                          : parent.height - height - 96
        width: Math.min(root.largeCard && (root.kind === "ending" || root.kind === "intro")
                        ? 660 : 540, root.width - 64)
        height: cardColumn.implicitHeight + (root.largeCard ? 42 : 28)
        radius: root.largeCard ? 10 : 7
        color: "#edf5eee5"
        border.color: root.kind === "encounter" ? "#a86355"
                      : (root.kind === "situation" ? "#7d8f6a" : "#a89065")
        border.width: 1

        Column {
            id: cardColumn
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: root.largeCard ? 21 : 14
            spacing: root.largeCard ? 11 : 7

            Label {
                text: root.heading()
                color: "#8a6a2f"
                font.pixelSize: 10
                font.letterSpacing: 1.5
            }

            Label {
                width: parent.width
                text: root.notice.title || ""
                color: "#30453f"
                font.pixelSize: root.largeCard ? 20 : 16
                font.family: "Georgia"
                wrapMode: Text.WordWrap
            }

            Label {
                width: parent.width
                text: root.notice.text || ""
                color: "#665f53"
                font.pixelSize: 13
                lineHeight: 1.2
                wrapMode: Text.WordWrap
                maximumLineCount: root.largeCard ? 12 : 4
                elide: Text.ElideRight
            }

            Column {
                width: parent.width
                spacing: 7

                Repeater {
                    model: root.choices
                    delegate: Button {
                        id: choiceButton
                        width: cardColumn.width
                        height: 42
                        enabled: modelData.enabled === undefined || modelData.enabled
                        text: modelData.label + ((modelData.hint || "") !== ""
                              ? "   ·   " + modelData.hint : "")
                        onClicked: mecultivateBridge.resolveDecision(modelData.id)
                        background: Rectangle {
                            radius: 6
                            color: !choiceButton.enabled ? "#ddd5c6"
                                  : (choiceButton.hovered ? "#d8c8a7" : "#e7ddca")
                            border.color: "#bca984"
                        }
                        contentItem: Label {
                            text: choiceButton.text
                            color: choiceButton.enabled ? "#4f5148" : "#8c8170"
                            font.pixelSize: 11
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }

            Button {
                id: dismissButton
                visible: root.choices.length === 0 && root.kind !== "ending"
                width: root.largeCard ? implicitWidth : 100
                height: 32
                text: root.kind === "intro" ? "НАЧАТЬ" : "ЗАКРЫТЬ"
                onClicked: mecultivateBridge.dismissNotice()
                background: Rectangle {
                    radius: 5
                    color: dismissButton.hovered ? "#94713a" : "#806032"
                }
                contentItem: Label {
                    text: dismissButton.text
                    color: "#fff0ce"
                    font.pixelSize: 10
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }

            Button {
                id: restartButton
                visible: root.kind === "ending"
                // Рядом стоят переносы: «заново» здесь значит другой мир,
                // а не другую жизнь в этом.
                text: "ДРУГОЙ МИР"
                onClicked: mecultivateBridge.restart()
            }
        }
    }
}
