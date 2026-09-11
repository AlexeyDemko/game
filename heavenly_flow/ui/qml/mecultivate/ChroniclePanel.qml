import QtQuick
import QtQuick.Controls

// The chronicle is reference material, not a permanent chat window over the
// world. Newest events come first so opening the tab never requires scrolling.
Item {
    id: root

    property var view: ({})
    property bool shown: false
    signal closeRequested()
    readonly property var people: root.view.people || []
    readonly property var entries: {
        var rows = root.view.log || [];
        return rows.slice().reverse();
    }

    z: 12

    Rectangle {
        id: panel
        width: Math.min(410, root.width * 0.42)
        height: root.height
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

        Label {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.margins: 18
            text: "ХРОНИКА  ·  " + root.entries.length
            color: "#8a7d69"
            font.pixelSize: 10
            font.letterSpacing: 1.8
        }

        Button {
            id: closeButton
            anchors.top: parent.top
            anchors.right: parent.right
            anchors.margins: 10
            width: 30
            height: 30
            text: "×"
            font.pixelSize: 20
            onClicked: root.closeRequested()

            background: Rectangle {
                radius: 4
                color: closeButton.hovered ? "#d8cdb7" : "#e8dfcd"
                border.color: "#bca984"
            }
            contentItem: Label {
                text: closeButton.text
                color: "#665f53"
                font: closeButton.font
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }

        Flickable {
            id: scroll
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.leftMargin: 18
            anchors.rightMargin: 14
            anchors.topMargin: 54
            anchors.bottomMargin: 18
            contentWidth: width
            contentHeight: timeline.height
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            Column {
                id: timeline
                width: scroll.width - 8
                spacing: 12

                Column {
                    width: timeline.width
                    spacing: 9
                    visible: root.people.length > 0

                    Label {
                        text: "ЗНАКОМЫЕ  ·  " + root.people.length
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.6
                    }

                    Repeater {
                        model: root.people
                        delegate: Rectangle {
                            width: timeline.width
                            height: personColumn.implicitHeight + 22
                            radius: 6
                            color: "#e7ddca"
                            border.color: "#bca984"

                            Column {
                                id: personColumn
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 11
                                spacing: 3

                                Label {
                                    width: parent.width
                                    text: modelData.name + "  ·  " + modelData.role
                                    color: "#30453f"
                                    font.pixelSize: 13
                                    font.family: "Georgia"
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    text: modelData.impression
                                    color: "#665f53"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    text: modelData.relation
                                          + (modelData.obligation !== ""
                                             ? "  ·  ДОЛГ: " + modelData.obligation
                                               + (modelData.obligationState === "called"
                                                  ? " · ждёт до дня " + modelData.obligationExpiresDay
                                                  : " · срок: день " + modelData.obligationDueDay)
                                             : "")
                                    color: modelData.obligation !== "" ? "#9a6f2c" : "#5d8e82"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    visible: modelData.where !== ""
                                    text: modelData.where
                                    color: "#8a6a2f"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    visible: modelData.agenda !== ""
                                    text: "Путь: " + modelData.agenda
                                    color: "#5d756d"
                                    font.pixelSize: 10
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    visible: modelData.pursuit !== ""
                                    text: "ПРЕСЛЕДОВАНИЕ: " + modelData.pursuit
                                    color: "#a05b4f"
                                    font.pixelSize: 10
                                    font.bold: true
                                    wrapMode: Text.WordWrap
                                }

                                Label {
                                    width: parent.width
                                    visible: modelData.memory !== ""
                                    text: modelData.memory
                                    color: "#786d5c"
                                    font.pixelSize: 10
                                    font.italic: true
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }

                    Rectangle { width: parent.width; height: 1; color: "#c9bda4" }
                }

                Label {
                    text: "СОБЫТИЯ"
                    color: "#8a7d69"
                    font.pixelSize: 9
                    font.letterSpacing: 1.6
                }

                Label {
                    width: parent.width
                    visible: root.entries.length === 0
                    text: "Значимых событий пока не записано."
                    color: "#786d5c"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }

                Repeater {
                    model: root.entries
                    delegate: Item {
                        width: timeline.width
                        height: entryText.implicitHeight + 24

                        Rectangle {
                            x: 4
                            y: 8
                            width: 7
                            height: 7
                            radius: 4
                            color: index === 0 ? "#5d8e82" : "#b59a65"
                        }

                        Rectangle {
                            visible: index < root.entries.length - 1
                            x: 7
                            y: 17
                            width: 1
                            height: parent.height - 9
                            color: "#c9bda4"
                        }

                        Label {
                            id: entryText
                            x: 22
                            y: 4
                            width: parent.width - 22
                            text: modelData
                            color: index === 0 ? "#30453f" : "#5f594d"
                            font.pixelSize: 11
                            lineHeight: 1.2
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }
    }
}
