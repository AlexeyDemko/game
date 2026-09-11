import QtQuick
import QtQuick.Controls

// Тело: возраст, раны, ресурс основания и то, что уже работает само.
// Отдельный раздел для автоматических эффектов — долг B1: мул применялся
// молча, и игрок не знал, что он вообще что-то делает.
Item {
    id: root

    property var view: ({})
    property bool shown: false
    readonly property var vessel: root.view.vessel || ({})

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
                    text: "ТЕЛО"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Label {
                    width: column.width
                    text: "возраст " + (root.view.ageLabel || "")
                          + "\nостаток " + (root.view.remainingLabel || "")
                          + "  ·  " + (root.view.remainingDays || 0) + " д."
                    color: "#30453f"
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }

                Label {
                    width: column.width
                    text: "тело " + (root.view.body || 0)
                          + "  ·  припасы " + (root.view.supplies || 0)
                          + ((root.view.injuryDays || 0) > 0
                             ? "  ·  рана ещё " + root.view.injuryDays + " дн." : "")
                    color: "#665f53"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Label {
                    text: "ОСНОВАНИЕ"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Label {
                    width: column.width
                    visible: root.vessel.vesselId === undefined
                    text: "Основания нет."
                    color: "#786d5c"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }

                Label {
                    width: column.width
                    visible: root.vessel.vesselId !== undefined
                    text: (root.vessel.resource || "") + ": " + (root.vessel.stored || 0)
                          + (root.vessel.scars > 0 ? "  ·  рубцов " + root.vessel.scars : "")
                          + (root.vessel.windowDays > 0
                             ? "  ·  жар держится ещё " + root.vessel.windowDays + " дн." : "")
                    color: "#5d8e82"
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Label {
                    text: "РАБОТАЕТ САМО"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Label {
                    width: column.width
                    visible: (root.view.roadEffects || []).length === 0
                    text: "Ничего не действует."
                    color: "#786d5c"
                    font.pixelSize: 11
                }

                Repeater {
                    model: root.view.roadEffects || []
                    delegate: Column {
                        width: column.width
                        spacing: 2
                        Label {
                            width: column.width
                            text: modelData.name + "  ·  само"
                            color: "#8a6a2f"
                            font.pixelSize: 13
                        }
                        Label {
                            width: column.width
                            text: modelData.effect
                            color: "#665f53"
                            font.pixelSize: 11
                            wrapMode: Text.WordWrap
                        }
                    }
                }

                Rectangle { width: column.width; height: 1; color: "#c9bda4" }

                Label {
                    text: "ИЗЪЯН"
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.6
                }

                // Здесь только имя и то, что изъян делает прямо сейчас.
                // Описание, ограничение и источник — это справочник; дублировать
                // их в панели состояния значит превращать её в статью.
                Label {
                    width: column.width
                    text: root.view.flawName || ""
                    color: "#7d6a8f"
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }

                // Состояние правила словами. Разбирать его в QML нельзя:
                // у каждого изъяна поля свои, и панель начала бы врать.
                Repeater {
                    model: (root.view.flawRule || ({})).lines || []
                    delegate: Label {
                        width: column.width
                        text: modelData
                        color: "#665f53"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }
                }

                Label {
                    width: column.width
                    text: "Что это за изъян и чем он закрывает Путь — в справочнике."
                    color: "#8a7d69"
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
}
