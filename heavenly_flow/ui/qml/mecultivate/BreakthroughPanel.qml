import QtQuick
import QtQuick.Controls

// Экран подготовки прорыва: три группы требований, выбранная подготовка,
// известный риск. Числа готовности здесь нет намеренно — есть вопросы и
// доказательства, потому что одно число снова превратило бы ступень в полосу.
Item {
    id: root

    property var view: ({})
    property bool shown: false
    property bool embedded: false
    property var chosenAids: []
    readonly property var board: root.view.breakthrough || ({})
    readonly property var attempt: root.board.attempt || ({})
    readonly property var next: root.board.next || ({})
    readonly property var lives: root.view.lives || ({})

    function toggleAid(aidId) {
        var picked = [];
        var found = false;
        for (var i = 0; i < root.chosenAids.length; ++i) {
            if (root.chosenAids[i] === aidId)
                found = true;
            else
                picked.push(root.chosenAids[i]);
        }
        if (!found)
            picked.push(aidId);
        root.chosenAids = picked;
    }

    function hasAid(aidId) {
        for (var i = 0; i < root.chosenAids.length; ++i) {
            if (root.chosenAids[i] === aidId)
                return true;
        }
        return false;
    }

    Rectangle {
        id: panel
        width: root.embedded ? parent.width : 460
        height: parent.height
        x: root.embedded ? 0 : (root.shown ? root.width - width : root.width)
        color: root.embedded ? "transparent" : "#f7eee6d5"
        border.color: "#a89065"
        border.width: root.embedded ? 0 : 1

        Behavior on x {
            enabled: !root.embedded
            NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
        }

        Flickable {
            anchors.fill: parent
            anchors.margins: 18
            contentHeight: column.height
            clip: true

            Column {
                id: column
                width: parent.width
                spacing: 16

                Label {
                    text: "ПРОРЫВ  ·  ступень " + (root.board.stageIndex || 0)
                          + " из " + (root.board.stagesTotal || 3)
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                // --- идёт попытка ---
                Column {
                    width: column.width
                    spacing: 8
                    visible: root.attempt.stageName !== undefined

                    Label {
                        width: column.width
                        text: (root.attempt.stageName || "") + "  ·  фаза "
                              + (root.attempt.phase || 0) + " из " + (root.attempt.phases || 0)
                        color: "#30453f"
                        font.pixelSize: 15
                        wrapMode: Text.WordWrap
                    }
                    Label {
                        width: column.width
                        text: (root.attempt.daysDone || 0) + " из " + (root.attempt.days || 0)
                              + " дней  ·  известный риск "
                              + Math.round((root.attempt.knownRisk || 0) * 100) + "%"
                        color: "#665f53"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                    Rectangle {
                        width: column.width
                        height: 4
                        color: "#c3b7a3"
                        Rectangle {
                            width: parent.width * (root.attempt.progress || 0)
                            height: parent.height
                            color: "#a97b32"
                        }
                    }
                    Button {
                        text: "ОТСТУПИТЬ"
                        onClicked: mecultivateBridge.retreatBreakthrough()
                    }
                }

                // --- путь сложен: ступеней больше нет ---
                Column {
                    width: column.width
                    spacing: 8
                    visible: root.attempt.stageName === undefined
                             && root.next.stageName === undefined
                             && root.lives.pathFormed === true

                    Label {
                        width: column.width
                        text: "Путь сложен"
                        color: "#a97b32"
                        font.pixelSize: 17
                    }
                    Label {
                        width: column.width
                        text: "Собранное держится без тебя. Ступени этого среза "
                              + "кончились: дальше — только прожитые дни."
                        color: "#6c6252"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                    Label {
                        width: column.width
                        text: "Можно досидеть отпущенный срок и собрать больше — "
                              + "или отпустить сейчас и унести в следующую жизнь "
                              + "то, что уже есть."
                        color: "#6c6252"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                    Button {
                        text: "ОТПУСТИТЬ"
                        enabled: root.lives.canRelease === true
                        onClicked: mecultivateBridge.releaseLife()
                    }
                    Label {
                        width: column.width
                        visible: root.lives.canRelease !== true
                        text: root.lives.releaseReason || ""
                        color: "#8c3a2f"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }
                }

                // --- подготовка ---
                Column {
                    width: column.width
                    spacing: 14
                    visible: root.attempt.stageName === undefined && root.next.stageName !== undefined

                    Column {
                        width: column.width
                        spacing: 3
                        Label {
                            width: column.width
                            text: root.next.stageName || ""
                            color: "#a97b32"
                            font.pixelSize: 17
                        }
                        Label {
                            width: column.width
                            text: root.next.question || ""
                            color: "#665f53"
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                        }
                        Label {
                            width: column.width
                            text: "УСПЕХ  ·  предел жизни +"
                                  + ((root.next.benefits || ({})).lifespanYears || 0)
                                  + " лет  ·  тело в бою +"
                                  + ((((root.next.benefits || ({})).stats || [])[0] || ({})).value || 0)
                                  + "  ·  практика быстрее на "
                                  + ((root.next.benefits || ({})).practiceTimePercent || 0) + "%"
                            color: "#4f7469"
                            font.pixelSize: 11
                            font.bold: true
                            wrapMode: Text.WordWrap
                        }
                        Label {
                            width: column.width
                            text: (root.next.days || 0) + " дней  ·  известный риск "
                                  + Math.round((root.next.knownRisk || 0) * 100) + "%  ·  "
                                  + (root.next.unknownNote || "")
                            color: "#786d5c"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                    }

                    Repeater {
                        model: root.board.groups || []
                        delegate: Column {
                            width: column.width
                            spacing: 3

                            Label {
                                width: column.width
                                text: (modelData.met ? "✓  " : "✗  ") + modelData.title
                                color: modelData.met ? "#5d8e82" : "#a45d52"
                                font.pixelSize: 13
                            }

                            Repeater {
                                model: modelData.requirements
                                delegate: Label {
                                    width: column.width - 14
                                    x: 14
                                    text: modelData.title + " — " + modelData.evidence
                                          + "\n" + modelData.detail
                                    color: modelData.met ? "#665f53" : "#8a7d69"
                                    font.pixelSize: 11
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }

                    Label {
                        text: "ПОДГОТОВКА"
                        color: "#8a7d69"
                        font.pixelSize: 10
                        font.letterSpacing: 1.6
                    }

                    Repeater {
                        model: root.board.aids || []
                        delegate: Column {
                            width: column.width
                            spacing: 2
                            Button {
                                width: column.width
                                enabled: modelData.available
                                text: (root.hasAid(modelData.id) ? "◆  " : "◇  ") + modelData.name
                                      + (modelData.used ? "  ·  уже потрачена" : "")
                                onClicked: root.toggleAid(modelData.id)
                            }
                            Label {
                                width: column.width
                                text: modelData.reason || modelData.detail
                                color: "#786d5c"
                                font.pixelSize: 11
                                wrapMode: Text.WordWrap
                            }
                        }
                    }

                    Button {
                        width: column.width
                        enabled: root.board.canBegin || false
                        text: (root.board.canBegin || false)
                              ? "НАЧАТЬ ИСПЫТАНИЕ"
                              : (root.board.reason || "Сейчас нельзя")
                        onClicked: mecultivateBridge.beginBreakthrough(root.chosenAids)
                    }
                }

                Label {
                    width: column.width
                    visible: root.attempt.stageName === undefined && root.next.stageName === undefined
                    text: "Доступных ступеней больше нет."
                    color: "#786d5c"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Repeater {
                    model: root.board.passed || []
                    delegate: Label {
                        width: column.width
                        text: "пройдено: " + modelData.stageName + " (день " + modelData.day + ")"
                              + (modelData.benefit && modelData.benefit.statsAfter
                                 ? "  ·  тело " + Math.round(modelData.benefit.statsBefore.hp)
                                   + " → " + Math.round(modelData.benefit.statsAfter.hp)
                                   + "  ·  удар " + Math.round(modelData.benefit.statsBefore.attack)
                                   + " → " + Math.round(modelData.benefit.statsAfter.attack)
                                 : "")
                        color: "#5d8e82"
                        font.pixelSize: 11
                    }
                }
            }
        }
    }
}
