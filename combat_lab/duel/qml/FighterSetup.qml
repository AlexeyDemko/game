import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Компактная сборка бойца. Направление задаёт ресурс и базовые свойства,
// порядок приёмов — автоматическое решение бойца во время обмена.
Rectangle {
    id: card

    property var info: ({})
    property var options: []
    property var appearanceParts: ({})
    property string appearanceMode: "hybrid"
    property string fixedAppearance: ""
    property int headIndex: 0
    property int torsoIndex: 0
    property int legIndex: 0
    property bool showAvailable: false
    readonly property var visibleMoves: {
        var rows = card.info.moves || []
        return rows.filter(function(row) { return card.showAvailable ? !row.used : row.used })
    }

    signal schoolPicked(string schoolId)
    signal moveRaised(int at)
    signal moveLowered(int at)
    signal moveToggled(int at)
    signal resetAsked()
    signal presetPicked(string key)
    signal appearanceStepped(string part)

    function partName(part, at) {
        if (card.appearanceMode === "hybrid" && part === "heads") {
            return at % 2 === 0 ? "Тёмный узел" : "Серебряные"
        }
        var rows = card.appearanceParts[part] || []
        return rows.length > 0 ? rows[Math.max(0, at) % rows.length].name : "—"
    }

    color: "#f5f0e6"
    border.color: "#cabfa9"
    border.width: 1
    radius: 3

    component SmallButton: Button {
        implicitWidth: 24
        implicitHeight: 24
        background: Rectangle {
            radius: 3
            color: parent.enabled ? "#e5dccb" : "transparent"
            border.color: parent.enabled ? "#c8baa2" : "transparent"
        }
        contentItem: Label {
            text: parent.text
            color: parent.enabled ? "#4a4237" : "#c2b8a4"
            font.pixelSize: 12
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    component PartButton: Button {
        Layout.fillWidth: true
        implicitHeight: 25
        background: Rectangle {
            radius: 3
            color: "#ece4d5"
            border.color: "#cabfa9"
        }
        contentItem: Label {
            text: parent.text
            color: "#4a4237"
            font.pixelSize: 10
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 7

        RowLayout {
            Layout.fillWidth: true
            spacing: 5
            Repeater {
                model: card.options
                Button {
                    Layout.fillWidth: true
                    implicitHeight: 30
                    text: modelData.shortName || modelData.name
                    onClicked: card.schoolPicked(modelData.id)
                    background: Rectangle {
                        radius: 3
                        color: modelData.id === card.info.schoolId ? "#d4c6ae" : "#ece4d5"
                        border.color: modelData.id === card.info.schoolId ? "#796f60" : "#cabfa9"
                    }
                    contentItem: Label {
                        text: parent.text
                        color: "#24211d"
                        font.pixelSize: 12
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                text: card.info.name || ""
                color: "#24211d"
                font.pixelSize: 17
                elide: Text.ElideRight
            }
            Label {
                text: card.info.school || ""
                color: "#8a7f6d"
                font.pixelSize: 11
            }
        }

        Label {
            Layout.fillWidth: true
            text: card.info.line || ""
            color: "#62594d"
            font.pixelSize: 12
            elide: Text.ElideRight
        }

        Label {
            Layout.fillWidth: true
            text: "Тело " + (card.info.hp || 0)
                  + "   Дыхание " + (card.info.breath || 0)
                  + " ( +" + (card.info.breathRegen || 0) + " )"
                  + "   Скорость " + (card.info.speed || 0)
                  + "   Защита " + (card.info.guard || 0)
            color: "#756b5d"
            font.pixelSize: 11
            elide: Text.ElideRight
        }

        Label {
            Layout.fillWidth: true
            visible: text !== ""
            text: {
                var rows = []
                if ((card.info.startResource || 0) > 0) {
                    rows.push((card.info.resourceName || "Ресурс") + " " + card.info.startResource)
                }
                if ((card.info.guardPierce || 0) > 0) {
                    rows.push("Игнор защиты " + Math.round(card.info.guardPierce * 100) + "%")
                }
                if (card.info.stunImmune === true) {
                    rows.push("Нельзя сбить ход")
                }
                return rows.join("   ")
            }
            color: "#756b5d"
            font.pixelSize: 11
            elide: Text.ElideRight
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            Label {
                text: card.fixedAppearance ? "ОБЛИК · " + card.fixedAppearance.toUpperCase()
                      : card.appearanceMode === "rig"
                      ? "ОБЛИК · ГОЛОВА / КОРПУС / НОГИ"
                      : (card.appearanceMode === "hybrid"
                         ? "ОБЛИК · СМЕННАЯ ГОЛОВА / ЦЕЛЬНОЕ ТЕЛО"
                         : "ОБЛИК · ЦЕЛЬНЫЙ АТЛАС")
                color: "#776c5d"
                font.pixelSize: 9
                font.letterSpacing: 0.8
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 4
                visible: card.fixedAppearance === ""
                PartButton {
                    text: card.partName("heads", card.headIndex)
                    enabled: card.appearanceMode !== "atlas"
                    onClicked: card.appearanceStepped("head")
                    ToolTip.visible: hovered
                    ToolTip.text: "Сменить голову"
                }
                PartButton {
                    visible: card.appearanceMode === "rig"
                    text: card.partName("torsos", card.torsoIndex)
                    onClicked: card.appearanceStepped("torso")
                    ToolTip.visible: hovered
                    ToolTip.text: "Сменить корпус"
                }
                PartButton {
                    visible: card.appearanceMode === "rig"
                    text: card.partName("legs", card.legIndex)
                    onClicked: card.appearanceStepped("leg")
                    ToolTip.visible: hovered
                    ToolTip.text: "Сменить ноги"
                }
                Label {
                    visible: card.appearanceMode !== "rig"
                    Layout.fillWidth: true
                    text: card.appearanceMode === "hybrid"
                          ? "тело и сложные позы не разрезаются"
                          : "один согласованный персонаж"
                    color: "#958977"
                    font.pixelSize: 9
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                }
            }
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#d9cfbd" }

        RowLayout {
            Layout.fillWidth: true
            Label {
                text: "ПРИОРИТЕТ ПРИЁМОВ"
                color: "#776c5d"
                font.pixelSize: 10
                font.letterSpacing: 1.2
            }
            Item { Layout.fillWidth: true }
            Label {
                text: (card.info.activeMoves || 0) + "/" + (card.info.maxActiveMoves || 4)
                color: (card.info.activeMoves || 0) >= (card.info.maxActiveMoves || 4)
                       ? "#8b4b3f" : "#756b5d"
                font.pixelSize: 11
            }
            SmallButton {
                implicitWidth: 52
                text: "сброс"
                onClicked: card.resetAsked()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Repeater {
                model: [{key: "original", name: "Исходная"}, {key: "pressure", name: "Напор"}, {key: "defense", name: "Защита"}]
                PartButton {
                    text: modelData.name
                    onClicked: { card.presetPicked(modelData.key); card.showAvailable = false }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            PartButton {
                text: "Связка · " + (card.info.activeMoves || 0)
                enabled: card.showAvailable
                onClicked: card.showAvailable = false
            }
            PartButton {
                text: "Приёмы · " + ((card.info.moves || []).length - (card.info.activeMoves || 0))
                enabled: !card.showAvailable
                onClicked: card.showAvailable = true
            }
        }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

            ColumnLayout {
                width: Math.max(100, card.width - 28)
                spacing: 5

                Repeater {
                    model: card.visibleMoves

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 58
                        radius: 3
                        color: modelData.used ? "#ebe1d0" : "#f1ece2"
                        border.color: modelData.used ? "#b7a486" : "#ddd4c2"

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 6
                            spacing: 6

                            Button {
                                implicitWidth: 25
                                implicitHeight: 25
                                enabled: modelData.used
                                         || (card.info.activeMoves || 0) < (card.info.maxActiveMoves || 4)
                                text: modelData.used ? "●" : "○"
                                onClicked: card.moveToggled(modelData.index)
                                background: Rectangle { color: "transparent" }
                                contentItem: Label {
                                    text: parent.text
                                    color: modelData.used ? "#7d3a30" : "#a89c88"
                                    font.pixelSize: 14
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Label {
                                    Layout.fillWidth: true
                                    text: (card.showAvailable ? "" : (index + 1) + ".  ") + modelData.name
                                    color: modelData.used ? "#24211d" : "#827767"
                                    font.pixelSize: 12
                                    font.weight: modelData.used ? Font.DemiBold : Font.Normal
                                    elide: Text.ElideRight
                                }
                                Label {
                                    Layout.fillWidth: true
                                    text: modelData.effect || ""
                                    color: "#62594d"
                                    font.pixelSize: 10
                                    elide: Text.ElideRight
                                }
                                Label {
                                    Layout.fillWidth: true
                                    text: modelData.note || ""
                                    color: "#958977"
                                    font.pixelSize: 9
                                    elide: Text.ElideRight
                                }
                            }

                            ColumnLayout {
                                visible: !card.showAvailable
                                spacing: 3
                                SmallButton {
                                    text: "↑"
                                    enabled: index > 0
                                    onClicked: card.moveRaised(modelData.index)
                                }
                                SmallButton {
                                    text: "↓"
                                    enabled: index < card.visibleMoves.length - 1
                                    onClicked: card.moveLowered(modelData.index)
                                }
                            }
                        }
                        ToolTip.visible: detailHover.containsMouse
                        ToolTip.text: modelData.effect + "\n" + modelData.note
                        MouseArea { id: detailHover; anchors.fill: parent; acceptedButtons: Qt.NoButton; hoverEnabled: true }
                    }
                }
            }
        }
    }
}
