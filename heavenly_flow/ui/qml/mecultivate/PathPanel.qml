import QtQuick
import QtQuick.Controls

// One place for the chosen development: what the hero is, which techniques
// form the working set, and what still blocks the next stage.
Item {
    id: root
    objectName: "mecultivatePathPanel"

    property var view: ({})
    property bool shown: false
    property int tab: 0
    signal closeRequested()
    visible: root.shown

    readonly property var build: root.view.build || ({})
    readonly property var development: root.view.development || ({})
    readonly property var preparation: root.view.preparation || ({})

    Rectangle { anchors.fill: parent; color: "#eee6d5" }

    Rectangle {
        id: panel
        width: Math.min(1000, root.width - 48)
        height: parent.height
        x: (root.width - width) / 2
        color: "#f3ecde"
        border.color: "#a89065"
        border.width: 1

        Behavior on x {
            NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onWheel: function(wheel) { wheel.accepted = true; }
        }

        Rectangle {
            id: header
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            height: 66
            color: "#e8dfcd"

            Row {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 18
                spacing: 7

                Label {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 92
                    text: "ПУТЬ"
                    color: "#30453f"
                    font.pixelSize: 18
                    font.family: "Georgia"
                }
                Repeater {
                    model: ["ОБЗОР", "ПРИЁМЫ", "СТУПЕНЬ"]
                    delegate: Button {
                        required property int index
                        required property string modelData
                        checkable: true
                        checked: root.tab === index
                        text: modelData
                        onClicked: root.tab = index
                    }
                }
            }

            Button {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.rightMargin: 14
                width: 36
                height: 36
                text: "×"
                onClicked: root.closeRequested()
            }
        }

        Flickable {
            id: overview
            visible: root.tab === 0
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: header.bottom
            anchors.bottom: parent.bottom
            anchors.margins: 18
            contentHeight: overviewColumn.height
            clip: true

            Column {
                id: overviewColumn
                width: parent.width
                spacing: 13

                Label {
                    width: parent.width
                    text: "Состояние тела: " + (root.view.body || 0)
                          + ((root.view.injuryDays || 0) > 0 ? " · Рана: ещё " + root.view.injuryDays + " дн." : " · Без ран")
                    color: "#665f53"
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    text: ((root.view.vessel || ({})).resource || "Запас основания")
                          + ": " + ((root.view.vessel || ({})).stored || 0)
                    color: "#4f7165"
                    wrapMode: Text.WordWrap
                }
                Repeater {
                    model: root.view.roadEffects || []
                    delegate: Label {
                        required property var modelData
                        width: overviewColumn.width
                        text: modelData.name + ": " + modelData.effect
                        wrapMode: Text.WordWrap
                        color: "#665f53"
                    }
                }

                Label {
                    text: "ВЫБРАННОЕ РАЗВИТИЕ"
                    color: "#80652f"
                    font.pixelSize: 10
                    font.letterSpacing: 1.5
                }

                Row {
                    width: parent.width
                    spacing: 10

                    Rectangle {
                        width: (parent.width - 20) / 3
                        height: 106
                        radius: 5
                        color: "#ebe3d3"
                        border.color: "#c5b594"
                        Column {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 5
                            Label { text: "СЕЙЧАС"; color: "#8a7d69"; font.pixelSize: 9; font.letterSpacing: 1.2 }
                            Label { width: parent.width; text: root.development.stageName || ""; color: "#30453f"; font.pixelSize: 16; font.family: "Georgia"; wrapMode: Text.WordWrap }
                            Label { width: parent.width; text: "ступень " + (root.development.stageIndex || 0); color: "#6d6455"; font.pixelSize: 10 }
                        }
                    }

                    Rectangle {
                        width: (parent.width - 20) / 3
                        height: 106
                        radius: 5
                        color: "#e2ebe4"
                        border.color: "#9eb4a8"
                        Column {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 5
                            Label { text: "НАПРАВЛЕНИЕ"; color: "#6b877e"; font.pixelSize: 9; font.letterSpacing: 1.2 }
                            Label { width: parent.width; text: root.development.direction || ""; color: "#30453f"; font.pixelSize: 15; font.family: "Georgia"; wrapMode: Text.WordWrap }
                            Label {
                                width: parent.width
                                text: ((root.preparation.reserve || {}).name || "Запас") + ": "
                                      + ((root.preparation.reserve || {}).value || 0) + " из "
                                      + ((root.preparation.reserve || {}).max || 0)
                                color: "#58756c"
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                            }
                        }
                    }

                    Rectangle {
                        width: (parent.width - 20) / 3
                        height: 106
                        radius: 5
                        color: "#eee3cd"
                        border.color: "#c8ab76"
                        Column {
                            anchors.fill: parent
                            anchors.margins: 11
                            spacing: 5
                            Label { text: "СЛЕДУЮЩАЯ СТУПЕНЬ"; color: "#8a6a2f"; font.pixelSize: 9; font.letterSpacing: 1.0 }
                            Label { width: parent.width; text: root.development.nextStage || "Путь этого среза сложен"; color: "#5a4b35"; font.pixelSize: 15; font.family: "Georgia"; wrapMode: Text.WordWrap }
                            Label { width: parent.width; text: root.development.benefitLine || "Новых ступеней пока нет."; color: "#6d6455"; font.pixelSize: 9; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                        }
                    }
                }

                Rectangle { width: parent.width; height: 1; color: "#c9bda4" }

                Row {
                    width: parent.width
                    spacing: 18

                    Column {
                        width: (parent.width - 18) * 0.52
                        spacing: 4
                        Label { text: "ИЗЪЯН  ·  " + (root.build.flawName || ""); color: "#87594e"; font.pixelSize: 10; font.letterSpacing: 1.1 }
                        Label { width: parent.width; text: root.build.flawLine || ""; color: "#665f53"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                    }

                    Column {
                        width: (parent.width - 18) * 0.48
                        spacing: 4
                        Label { text: "ПРИНЯТЫЕ ПРИНЦИПЫ  ·  " + (root.build.principles || []).length + " из " + (root.build.principleCap || 0); color: "#80652f"; font.pixelSize: 10; font.letterSpacing: 1.0 }
                        Label { width: parent.width; visible: (root.build.principles || []).length === 0; text: "Принципов пока нет."; color: "#786d5c"; font.pixelSize: 10 }
                        Repeater {
                            model: root.build.principles || []
                            delegate: Label {
                                required property var modelData
                                width: parent.width
                                text: modelData.name + " — " + modelData.changes
                                color: "#4f6d63"
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                            }
                        }
                    }
                }

                Rectangle { width: parent.width; height: 1; color: "#c9bda4" }

                Row {
                    width: parent.width
                    spacing: 18

                    Column {
                        width: (parent.width - 18) * 0.52
                        spacing: 7

                        Label {
                            text: "ДО СЛЕДУЮЩЕЙ СТУПЕНИ  ·  "
                                  + (root.development.metCount || 0) + " из "
                                  + (root.development.requirementCount || 0)
                            color: "#80652f"
                            font.pixelSize: 10
                            font.letterSpacing: 1.1
                        }
                        Label {
                            width: parent.width
                            visible: (root.development.unmet || []).length === 0
                            text: root.development.nextStage ? "Все известные условия выполнены." : "Доступных ступеней больше нет."
                            color: "#5d8e82"
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                        }
                        Repeater {
                            model: root.development.unmet || []
                            delegate: Rectangle {
                                required property var modelData
                                width: parent.width
                                height: needColumn.implicitHeight + 16
                                radius: 4
                                color: "#eee6d7"
                                border.color: "#cfbea0"
                                Column {
                                    id: needColumn
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 8
                                    spacing: 3
                                    Label { width: parent.width; text: modelData.title + " · " + modelData.evidence; color: "#87594e"; font.pixelSize: 11; wrapMode: Text.WordWrap }
                                    Label { width: parent.width; text: modelData.preparation || ""; color: "#665f53"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                                }
                            }
                        }
                        Button {
                            width: parent.width
                            visible: (root.development.nextStage || "") !== ""
                            text: "ОТКРЫТЬ ПОДГОТОВКУ К СТУПЕНИ"
                            onClicked: root.tab = 2
                        }
                    }

                    Column {
                        width: (parent.width - 18) * 0.48
                        spacing: 7

                        Label { text: "РАБОЧАЯ СВЯЗКА"; color: "#80652f"; font.pixelSize: 10; font.letterSpacing: 1.2 }
                        Label { width: parent.width; text: root.development.loadoutSource || ""; color: "#786d5c"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                        Repeater {
                            model: root.development.loadout || []
                            delegate: Rectangle {
                                required property int index
                                required property var modelData
                                width: parent.width
                                height: 47
                                radius: 4
                                color: "#e2ebe4"
                                border.color: "#a8baad"
                                Row {
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 8
                                    Label { text: (index + 1) + "."; color: "#5d8e82"; font.pixelSize: 12 }
                                    Column {
                                        width: parent.width - 28
                                        Label { width: parent.width; text: modelData.name || ""; color: "#30453f"; font.pixelSize: 12; elide: Text.ElideRight }
                                        Label { width: parent.width; text: modelData.rule || ""; color: "#6d6455"; font.pixelSize: 9; elide: Text.ElideRight }
                                    }
                                }
                            }
                        }
                        Label {
                            width: parent.width
                            visible: (root.development.loadout || []).length === 0
                            text: "Изучи первый боевой приём. После этого связку можно проверить в учебном поединке."
                            color: "#786d5c"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                        Button {
                            width: parent.width
                            text: (root.development.test || {}).title || "ПРОВЕРИТЬ В ПОСЕЛЕНИИ"
                            enabled: (root.development.test || {}).available === true
                            visible: (root.development.test || {}).id !== undefined
                            onClicked: mecultivateBridge.beginEncounter(root.development.test.id)
                        }
                        Label {
                            width: parent.width
                            text: ((root.development.test || {}).reason || "Учебный бой доступен в достигнутом поселении.")
                            color: "#786d5c"
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                        }
                        Button {
                            width: parent.width
                            text: "РАЗОБРАТЬ ПРИЁМЫ"
                            onClicked: root.tab = 1
                        }
                    }
                }
            }
        }

        Flickable {
            id: techniquesView
            visible: root.tab === 1
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: header.bottom
            anchors.bottom: parent.bottom
            anchors.margins: 18
            contentHeight: techniquesColumn.height
            clip: true

            Column {
                id: techniquesColumn
                width: parent.width
                spacing: 11

                Label { text: "ИЗУЧЕННЫЕ ПРИЁМЫ  ·  ПРОЗРЕНИЕ " + (root.build.insight || 0); color: "#80652f"; font.pixelSize: 10; font.letterSpacing: 1.3 }
                Label { width: parent.width; visible: (root.build.techniques || []).length === 0; text: "Приёмов пока нет. Их источники появляются через занятия, людей и исследование."; color: "#786d5c"; font.pixelSize: 11; wrapMode: Text.WordWrap }

                Repeater {
                    model: root.build.techniques || []
                    delegate: Rectangle {
                        id: techniqueRow
                        required property var modelData
                        property var card: modelData.combatCard || ({})
                        width: parent.width
                        height: techniqueBody.implicitHeight + 22
                        radius: 5
                        color: "#eee6d7"
                        border.color: modelData.flawed ? "#bd8b7f" : "#bca984"

                        Column {
                            id: techniqueBody
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 11
                            spacing: 5

                            Row {
                                width: parent.width
                                Label { width: parent.width * 0.62; text: techniqueRow.modelData.name + (techniqueRow.modelData.flawed ? " · несовершенная" : ""); color: techniqueRow.modelData.flawed ? "#a45d52" : "#30453f"; font.pixelSize: 14; font.family: "Georgia"; elide: Text.ElideRight }
                                Label { width: parent.width * 0.38; horizontalAlignment: Text.AlignRight; text: techniqueRow.modelData.levelName + " · " + techniqueRow.modelData.experience + " опыта"; color: "#8a7050"; font.pixelSize: 10 }
                            }
                            Label { width: parent.width; text: techniqueRow.card.effect || techniqueRow.modelData.rule || ""; color: "#4f6d63"; font.pixelSize: 11; wrapMode: Text.WordWrap }
                            Label { width: parent.width; visible: techniqueRow.modelData.combat === true; text: (techniqueRow.card.cost || "") + ((techniqueRow.card.condition || "") !== "" ? " · " + techniqueRow.card.condition : ""); color: "#6d6455"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                            SmoothProgressBar { width: parent.width; height: 5; visible: techniqueRow.modelData.combat === true; progress: techniqueRow.modelData.progress || 0 }
                            Button {
                                width: parent.width
                                visible: techniqueRow.modelData.combat === true && (techniqueRow.modelData.level || 0) < 1
                                enabled: techniqueRow.modelData.practiceAvailable === true
                                text: techniqueRow.modelData.practiceAvailable ? "ОТРАБОТАТЬ  ·  " + techniqueRow.modelData.practiceDays + " ДНЕЙ" : techniqueRow.modelData.practiceReason
                                onClicked: mecultivateBridge.practiceTechnique(techniqueRow.modelData.id)
                            }
                            Repeater {
                                model: techniqueRow.modelData.upgrades || []
                                delegate: Button {
                                    required property var modelData
                                    width: parent.width
                                    visible: modelData.chosen || modelData.available
                                    enabled: modelData.available
                                    text: (modelData.chosen ? "ВЫБРАНО  ·  " : "УЛУЧШИТЬ  ·  ") + modelData.name + " — " + modelData.summary
                                    onClicked: mecultivateBridge.chooseTechniqueUpgrade(techniqueRow.modelData.id, modelData.id)
                                }
                            }
                        }
                    }
                }

                Label { visible: (root.build.techniqueSources || []).length > 0; text: "ОТКРЫТЫЕ ИСТОЧНИКИ"; color: "#80652f"; font.pixelSize: 10; font.letterSpacing: 1.2 }
                Repeater {
                    model: root.build.techniqueSources || []
                    delegate: Column {
                        required property var modelData
                        width: parent.width
                        spacing: 4
                        Label { width: parent.width; text: modelData.techniqueName + " · " + modelData.title; color: "#30453f"; font.pixelSize: 12; wrapMode: Text.WordWrap }
                        Label { width: parent.width; text: modelData.description; color: "#6d6455"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                        Button { width: parent.width; enabled: modelData.available; text: modelData.available ? "ИЗУЧИТЬ  ·  " + modelData.insight + " ПРОЗРЕНИЯ  ·  " + modelData.days + " ДНЕЙ" : modelData.reason; onClicked: mecultivateBridge.studyTechniqueSource(modelData.id) }
                    }
                }

                Label { visible: (root.build.vesselCandidates || []).length > 0; text: "НАЙДЕННЫЕ ОСНОВАНИЯ"; color: "#80652f"; font.pixelSize: 10; font.letterSpacing: 1.2 }
                Repeater {
                    model: root.build.vesselCandidates || []
                    delegate: Column {
                        required property var modelData
                        width: parent.width
                        spacing: 4
                        Label { width: parent.width; text: modelData.name + (modelData.chosen ? " · выбрано" : ""); color: modelData.chosen ? "#5d8e82" : "#30453f"; font.pixelSize: 13 }
                        Label { width: parent.width; text: modelData.production + " Ограничение: " + modelData.price; color: "#6d6455"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                        Button { visible: !modelData.chosen; enabled: modelData.available; text: modelData.available ? "ВЫБРАТЬ ОСНОВАНИЕ" : modelData.reason; onClicked: mecultivateBridge.chooseVessel(modelData.id) }
                    }
                }
            }
        }

        BreakthroughPanel {
            visible: root.tab === 2
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: header.bottom
            anchors.bottom: parent.bottom
            view: root.view
            shown: true
            embedded: true
        }
    }
}
