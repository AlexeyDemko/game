import QtQuick
import QtQuick.Controls

// Knowledge is not a quest log: it holds what the hero knows, from whom, and
// what is still only an area on the map.
Item {
    id: root

    property var view: ({})
    property bool shown: false

    Rectangle {
        id: panel
        width: 396
        height: parent.height
        x: root.shown ? root.width - width : root.width
        color: "#f7eee6d5"
        border.color: "#a89065"
        border.width: 1

        Behavior on x {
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
                    text: "ЧТО ТЫ ЗНАЕШЬ"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Label {
                    width: column.width
                    visible: (root.view.rumors || []).length === 0
                    text: "Известен только собственный изъян.\n\n"
                          + "Чтобы получить направление, выбери разговор во вкладке «Занятия» "
                          + "в текущем поселении. Разговор расходует указанное число дней."
                    color: "#786d5c"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }

                Repeater {
                    model: root.view.rumors || []
                    delegate: Column {
                        width: column.width
                        spacing: 4

                        Label {
                            width: column.width
                            text: modelData.title
                            color: modelData.resolved ? "#5d8e82" : "#a97b32"
                            font.pixelSize: 15
                        }
                        Label {
                            width: column.width
                            text: modelData.text
                            color: "#5f594d"
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                        }
                        Label {
                            width: column.width
                            text: "источник: " + modelData.source
                            color: "#8a7d69"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                        Label {
                            width: column.width
                            text: modelData.changed ? "сведения устарели: место изменилось"
                                  : (modelData.resolved ? "найдено"
                                  : (modelData.narrowed ? "область сузилась по следу" : "только приблизительная область")
                                  )
                            color: modelData.narrowed ? "#5d8e82" : "#786d5c"
                            font.pixelSize: 11
                        }
                        Button {
                            text: "ПОКАЗАТЬ ОБЛАСТЬ"
                            onClicked: mecultivateBridge.inspectRumor(modelData.id)
                        }
                    }
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Label {
                    text: "ИЗВЕСТНЫЕ МЕСТА"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Repeater {
                    model: root.view.places || []
                    delegate: Column {
                        width: column.width
                        spacing: 3

                        Label {
                            width: column.width
                            text: modelData.name + (modelData.state === "changed" ? "  ·  занято" : "")
                            color: modelData.kind === "found" ? "#8a6a2f" : "#3d554e"
                            font.pixelSize: 13
                        }
                        Label {
                            width: column.width
                            text: modelData.note
                            color: "#786d5c"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                    }
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Label {
                    width: column.width
                    text: "СОСТОЯНИЕ\nтело " + (root.view.body || 0)
                          + "  ·  припасы " + (root.view.supplies || 0)
                          + ((root.view.mount || false) ? "  ·  мул" : "")
                          + ((root.view.injuryDays || 0) > 0 ? "  ·  рана ещё " + root.view.injuryDays + " д." : "")
                          + ((root.view.springReserve || false) ? "\nзапас источника: испытание колоколом займёт "
                             + (root.view.bellTrialDays || 0) + " дней вместо 220" : "")
                    color: "#665f53"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }

                Repeater {
                    model: root.view.worldChanges || []
                    delegate: Column {
                        width: column.width
                        spacing: 3

                        Label {
                            width: column.width
                            text: modelData.title
                            color: "#a45d52"
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                        }
                        Label {
                            width: column.width
                            text: modelData.text
                            color: "#786d5c"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }
    }
}
