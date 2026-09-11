import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Стенд боя MeCultivate. Схематично намеренно: здесь проверяют числа и решения,
// а не рисуют финальный бой. Слева собирается боец, справа идёт повтор.
ApplicationWindow {
    id: window
    visible: true
    width: 1360
    height: 860
    minimumWidth: 1180
    minimumHeight: 720
    color: "#0e1420"
    title: "MeCultivate · стенд боя"

    property var view: labBridge.state
    readonly property var record: window.view.record || ({})
    readonly property var prep: window.view.preparation || ({})
    readonly property var batch: window.view.batch || ({})

    function pct(value) {
        return Math.round((value || 0) * 100) + "%"
    }

    component Section: ColumnLayout {
        property string title: ""
        Layout.fillWidth: true
        spacing: 6
        Label {
            text: parent.title
            color: "#6d809c"
            font.pixelSize: 10
            font.letterSpacing: 1.6
        }
    }

    component Chip: Button {
        property bool picked: false
        implicitHeight: 30
        background: Rectangle {
            radius: 4
            color: parent.picked ? "#1d3550" : (parent.hovered ? "#1a2942" : "#152135")
            border.color: parent.picked ? "#5d8e82" : "#25344c"
            border.width: 1
        }
        contentItem: Label {
            text: parent.text
            color: parent.enabled ? (parent.picked ? "#e7edf8" : "#c8d5e8") : "#55637a"
            font.pixelSize: 11
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 14

        // ------------------------------------------------------------ сборка
        Rectangle {
            Layout.preferredWidth: 430
            Layout.fillHeight: true
            color: "#101b2e"
            border.color: "#25344c"
            border.width: 1
            radius: 5

            Flickable {
                anchors.fill: parent
                anchors.margins: 16
                contentHeight: setup.height
                clip: true

                ColumnLayout {
                    id: setup
                    width: parent.width
                    spacing: 16

                    Label {
                        text: "БОЕЦ"
                        color: "#e2c684"
                        font.pixelSize: 13
                        font.letterSpacing: 1.6
                    }

                    Section {
                        title: "ОСНОВАНИЕ"
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: window.view.vessels || []
                                delegate: Chip {
                                    text: modelData.name
                                    picked: window.view.hero.vesselId === modelData.id
                                    onClicked: labBridge.setVessel(modelData.id)
                                }
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            text: window.prep.resourceCommitment || ""
                            color: "#8593a8"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                    }

                    Section {
                        title: "ТЕЛО И ЗАПАС"
                        Repeater {
                            model: [
                                {key: "body", label: "тело", from: 20, to: 100, value: window.view.hero.body},
                                {key: "tempering", label: "закалка", from: 0, to: 3, value: window.view.hero.tempering},
                                {key: "supplies", label: "припасы", from: 0, to: 200, value: window.view.hero.supplies},
                                {key: "stored", label: window.prep.vesselResource || "запас", from: 0, to: 100, value: window.view.hero.stored},
                                {key: "scars", label: "рубцы", from: 0, to: 6, value: window.view.hero.scars}
                            ]
                            delegate: RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                Label {
                                    Layout.preferredWidth: 108
                                    text: modelData.label
                                    color: "#9fb2cb"
                                    font.pixelSize: 11
                                }
                                Slider {
                                    Layout.fillWidth: true
                                    from: modelData.from
                                    to: modelData.to
                                    stepSize: 1
                                    value: modelData.value
                                    onMoved: labBridge.setHeroValue(modelData.key, value)
                                }
                                Label {
                                    Layout.preferredWidth: 34
                                    text: modelData.value
                                    color: "#e7edf8"
                                    font.pixelSize: 11
                                    horizontalAlignment: Text.AlignRight
                                }
                            }
                        }
                        CheckBox {
                            text: "рана"
                            checked: window.view.hero.injured
                            onToggled: labBridge.setInjured(checked)
                        }
                    }

                    Section {
                        title: "ИЗУЧЕНО"
                        Repeater {
                            model: window.view.learnable || []
                            delegate: Chip {
                                Layout.fillWidth: true
                                text: modelData.name + (modelData.combat ? "  ·  бой" : "  ·  вне боя")
                                picked: (window.view.hero.techniqueIds || []).indexOf(modelData.id) >= 0
                                onClicked: labBridge.toggleKnownTechnique(modelData.id)
                            }
                        }
                    }

                    Section {
                        title: "ПРОТИВНИК"
                        Repeater {
                            model: window.view.enemies || []
                            delegate: Chip {
                                Layout.fillWidth: true
                                text: modelData.name + "  ·  тело " + modelData.stats.hp
                                      + " · удар " + modelData.stats.attack
                                picked: window.view.enemyId === modelData.id
                                onClicked: labBridge.setEnemy(modelData.id)
                            }
                        }
                    }

                    Section {
                        title: "ПОСЕВ"
                        TextField {
                            Layout.fillWidth: true
                            text: window.view.seed
                            color: "#e7edf8"
                            onEditingFinished: labBridge.setSeed(text)
                            background: Rectangle {
                                radius: 4
                                color: "#152135"
                                border.color: "#25344c"
                            }
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------- решение и бой
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: plan.height + 30
                color: "#101b2e"
                border.color: "#25344c"
                border.width: 1
                radius: 5

                ColumnLayout {
                    id: plan
                    x: 16
                    y: 15
                    width: parent.width - 32
                    spacing: 12

                    Label {
                        text: "ПОДГОТОВКА"
                        color: "#e2c684"
                        font.pixelSize: 13
                        font.letterSpacing: 1.6
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 20

                        Section {
                            title: "ЦЕЛЬ"
                            Repeater {
                                model: window.view.objectives || []
                                delegate: Chip {
                                    Layout.fillWidth: true
                                    text: modelData.name
                                    picked: window.view.plan.objectiveId === modelData.id
                                    onClicked: labBridge.setObjective(modelData.id)
                                }
                            }
                        }

                        Section {
                            title: "СТОЙКА"
                            Repeater {
                                model: window.view.stances || []
                                delegate: Chip {
                                    Layout.fillWidth: true
                                    text: modelData.name + "   удар " + modelData.attack
                                          + " · защита " + modelData.defense
                                    picked: window.view.plan.stanceId === modelData.id
                                    onClicked: labBridge.setStance(modelData.id)
                                }
                            }
                        }

                        Section {
                            title: "ТЕХНИКИ К БОЮ"
                            Repeater {
                                model: window.prep.techniques || []
                                delegate: Chip {
                                    Layout.fillWidth: true
                                    enabled: modelData.available
                                    text: modelData.name + (modelData.available ? "" : "  ·  " + modelData.reason)
                                    picked: (window.view.plan.techniqueIds || []).indexOf(modelData.id) >= 0
                                    onClicked: labBridge.togglePrepared(modelData.id)
                                }
                            }
                            Label {
                                Layout.fillWidth: true
                                visible: (window.prep.techniques || []).length === 0
                                text: "Ни одна боевая техника не изучена."
                                color: "#8593a8"
                                font.pixelSize: 11
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Button {
                            text: "БОЙ"
                            onClicked: labBridge.runFight()
                        }
                        Button {
                            text: "40 БОЁВ"
                            onClicked: labBridge.runBatch(40)
                        }
                        Button {
                            text: "200 БОЁВ"
                            onClicked: labBridge.runBatch(200)
                        }
                        Item { Layout.fillWidth: true }
                        Label {
                            text: window.view.error || ""
                            color: "#d98a6a"
                            font.pixelSize: 11
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: "#101b2e"
                border.color: "#25344c"
                border.width: 1
                radius: 5

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Label {
                            text: window.record.resultTitle
                                  ? window.record.resultTitle + "  ·  обменов " + window.record.turns
                                  : "ПОВТОР"
                            color: "#e2c684"
                            font.pixelSize: 13
                            font.letterSpacing: 1.4
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            visible: window.view.replayTotal > 0
                            text: window.view.playing ? "ПАУЗА" : "ИДТИ"
                            onClicked: labBridge.togglePlay()
                        }
                        Button {
                            visible: window.view.replayTotal > 0
                            text: "ШАГ"
                            onClicked: labBridge.stepOnce()
                        }
                        Button {
                            visible: window.view.replayTotal > 0
                            text: "ДО КОНЦА"
                            onClicked: labBridge.skipReplay()
                        }
                    }

                    // Две условные фигуры и полосы: доказательство контракта, не анимация.
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 92
                        visible: window.view.replayTotal > 0
                        spacing: 18

                        Repeater {
                            model: [
                                {name: "Ты", hp: window.record.heroHp, max: window.record.heroMaxHp, tint: "#5d8e82"},
                                {name: window.record.enemyName || "Противник", hp: window.record.enemyHp, max: window.record.enemyMaxHp, tint: "#a86355"}
                            ]
                            delegate: ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 5
                                Label {
                                    text: modelData.name + "   " + (modelData.hp || 0) + " / " + (modelData.max || 0)
                                    color: "#c8d5e8"
                                    font.pixelSize: 12
                                }
                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 8
                                    radius: 3
                                    color: "#22304a"
                                    Rectangle {
                                        width: parent.width * Math.max(0, Math.min(1, (modelData.hp || 0) / Math.max(1, modelData.max || 1)))
                                        height: parent.height
                                        radius: 3
                                        color: modelData.tint
                                    }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 44
                                    Layout.preferredHeight: 44
                                    radius: 22
                                    color: modelData.tint
                                    opacity: 0.75
                                }
                            }
                        }
                    }

                    ScrollView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true

                        ColumnLayout {
                            width: parent.width
                            spacing: 3

                            Label {
                                Layout.fillWidth: true
                                visible: window.view.replayTotal === 0 && !window.batch.runs
                                text: "Собери бойца слева и нажми «БОЙ». Один посев всегда даёт один и тот же бой."
                                color: "#8593a8"
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }

                            Repeater {
                                model: window.view.shownEvents || []
                                delegate: Label {
                                    Layout.fillWidth: true
                                    text: "[" + modelData.exchange + "] " + modelData.text
                                          + (modelData.damage ? "   −" + modelData.damage : "")
                                    color: modelData.type === "hit" ? "#e7edf8"
                                           : (modelData.type === "finish" ? "#e2c684"
                                              : (modelData.techniqueId ? "#7ec0b4" : "#9fb2cb"))
                                    font.pixelSize: 12
                                    wrapMode: Text.WordWrap
                                }
                            }

                            Label {
                                Layout.fillWidth: true
                                visible: window.view.finished && window.record.aftermath !== undefined
                                text: window.record.spendNote || ""
                                color: "#8a6f9c"
                                font.pixelSize: 11
                                wrapMode: Text.WordWrap
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: batchColumn.height + 22
                        visible: (window.batch.runs || 0) > 0
                        radius: 4
                        color: "#152135"
                        border.color: "#25344c"

                        ColumnLayout {
                            id: batchColumn
                            x: 12
                            y: 11
                            width: parent.width - 24
                            spacing: 4

                            Label {
                                text: "СЕРИЯ  ·  " + (window.batch.runs || 0) + " боёв"
                                color: "#6d809c"
                                font.pixelSize: 10
                                font.letterSpacing: 1.4
                            }
                            Label {
                                Layout.fillWidth: true
                                text: "победы " + ((window.batch.results || ({})).victory || 0)
                                      + "   отходы " + ((window.batch.results || ({})).retreat || 0)
                                      + "   поражения " + ((window.batch.results || ({})).defeat || 0)
                                      + "   ничьи " + ((window.batch.results || ({})).draw || 0)
                                color: "#e7edf8"
                                font.pixelSize: 13
                            }
                            Label {
                                Layout.fillWidth: true
                                text: "обменов в среднем " + (window.batch.avgTurns || 0)
                                      + "   ·   твоего тела осталось " + window.pct(window.batch.avgHeroHpShare)
                                      + "   ·   чужого " + window.pct(window.batch.avgEnemyHpShare)
                                color: "#9fb2cb"
                                font.pixelSize: 11
                            }
                        }
                    }
                }
            }
        }
    }
}
