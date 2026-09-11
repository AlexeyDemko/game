import QtQuick
import QtQuick.Controls

// Справочник. Всё, что герой узнал, и откуда — по разделам. Пустой раздел не
// показывается: список из семи заголовков без записей врёт о полноте знания.
//
// Разделы свёрнуты. Раньше панель разворачивала все записи сразу, и к середине
// жизни это была лента на несколько экранов, в которой новая запись терялась
// среди трёх десятков прочитанных. Свёрнутый раздел показывает только счёт, а
// раздел со свежими записями открыт по умолчанию.
Item {
    id: root

    property var view: ({})
    property bool shown: false
    // Явно свёрнутые или развёрнутые игроком разделы. Остальные решают сами.
    property var openState: ({})

    readonly property var book: root.view.codex || ({})
    readonly property var sections: root.book.sections || []

    function isOpen(section) {
        var forced = root.openState[section.id];
        if (forced !== undefined)
            return forced;
        return (section.fresh || 0) > 0;
    }

    function toggle(section) {
        var next = {};
        for (var key in root.openState)
            next[key] = root.openState[key];
        next[section.id] = !root.isOpen(section);
        root.openState = next;
    }

    // Пометка «новое» гаснет при закрытии, а не при открытии: иначе она исчезала
    // бы ровно в тот момент, когда её собираются прочесть.
    onShownChanged: {
        if (!root.shown) {
            mecultivateBridge.markCodexRead();
            root.openState = ({});
        }
    }

    Rectangle {
        id: panel
        width: 470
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
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            Column {
                id: column
                width: parent.width
                spacing: 10

                Label {
                    text: "СПРАВОЧНИК  ·  " + (root.book.total || 0)
                          + ((root.book.fresh || 0) > 0
                             ? "  ·  " + root.book.fresh + " нов." : "")
                    color: "#8a7d69"
                    font.pixelSize: 10
                    font.letterSpacing: 1.8
                }

                Label {
                    width: column.width
                    visible: (root.book.total || 0) === 0
                    text: "Пусто."
                    color: "#786d5c"
                    font.pixelSize: 12
                }

                Repeater {
                    model: root.sections
                    delegate: Column {
                        required property var modelData
                        readonly property bool opened: root.isOpen(modelData)
                        width: column.width
                        spacing: 6

                        Rectangle {
                            width: parent.width
                            height: 28
                            color: header.containsMouse ? "#efe7d6" : "transparent"
                            radius: 2

                            Label {
                                anchors.left: parent.left
                                anchors.verticalCenter: parent.verticalCenter
                                text: (opened ? "−  " : "+  ") + modelData.title
                                color: modelData.fresh > 0 ? "#a97b32" : "#8a7d69"
                                font.pixelSize: 10
                                font.letterSpacing: 1.6
                            }

                            Label {
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.fresh > 0
                                      ? modelData.fresh + " нов. из " + modelData.entries.length
                                      : String(modelData.entries.length)
                                color: modelData.fresh > 0 ? "#a97b32" : "#8a7d69"
                                font.pixelSize: 10
                            }

                            MouseArea {
                                id: header
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: root.toggle(modelData)
                            }
                        }

                        Repeater {
                            model: opened ? modelData.entries : []
                            delegate: Column {
                                required property var modelData
                                width: column.width
                                spacing: 2

                                Label {
                                    width: column.width
                                    text: (modelData.fresh ? "• " : "") + modelData.title
                                    color: modelData.fresh ? "#30453f" : "#5d584d"
                                    font.pixelSize: 13
                                    wrapMode: Text.WordWrap
                                }

                                Repeater {
                                    model: modelData.lines
                                    delegate: Label {
                                        required property var modelData
                                        width: column.width - 12
                                        x: 12
                                        text: modelData
                                        color: "#665f53"
                                        font.pixelSize: 11
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                Label {
                                    width: column.width - 12
                                    x: 12
                                    text: (modelData.source !== "" ? "Источник: " + modelData.source : "")
                                          + (modelData.trust !== "" ? "  ·  " + modelData.trust : "")
                                          + (modelData.note !== "" ? "  ·  " + modelData.note : "")
                                    color: modelData.trust === "устарело" ? "#a45d52" : "#786d5c"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }

                                Item { width: 1; height: 6 }
                            }
                        }
                    }
                }
            }
        }
    }
}
