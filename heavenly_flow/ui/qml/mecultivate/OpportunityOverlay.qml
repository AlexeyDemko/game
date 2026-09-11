import QtQuick
import QtQuick.Controls

// A place is a side scene, not a modal and not a floating button list. The map
// remains visible at the left while the player reads what this place offers.
Item {
    id: root

    property var view: ({})
    signal activitiesRequested()
    readonly property var activity: root.view.activity || ({})
    readonly property var place: root.view.selectedPlace || ({})
    readonly property var offers: []
    // The active activity lives in one compact strip. Reopening the full place
    // card while it runs was the nested panel that obscured half the map.
    // Текущее поселение уже представлено меткой и полноценной сценой занятий.
    // Повторять его справа пустой панелью на всю высоту карты незачем.
    readonly property bool idle: root.place.id === undefined || root.activity.id !== undefined
                                 || root.place.here === true
    readonly property string placeKind: root.place.kind || "opportunity"
    readonly property color accent: root.placeKind === "sect" ? "#4f7c68"
                                    : root.placeKind === "city" ? "#9a6f2c"
                                    : root.placeKind === "village" ? "#6d8f6b"
                                    : root.placeKind === "worksite" ? "#8a6f50"
                                    : "#5d8e82"

    function glyphFor(kind) {
        if (kind === "sect") return "С"
        if (kind === "city") return "Г"
        if (kind === "village") return "Д"
        if (kind === "worksite") return "К"
        if (kind === "crossing") return "Б"
        return "✦"
    }

    visible: !root.idle
    opacity: visible ? 1.0 : 0.0
    z: 8

    Behavior on opacity { NumberAnimation { duration: 140 } }

    Rectangle {
        anchors.fill: parent
        radius: 8
        color: "#f8eee6d5"
        border.color: "#a89065"
        border.width: 1

        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: 3
            radius: 2
            color: root.accent
            opacity: 0.85
        }

        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: 7
            color: "transparent"
            border.color: "#d7cbb5"
        }
    }

    Button {
        id: closeButton
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 10
        width: 30
        height: 30
        z: 3
        text: "×"
        font.pixelSize: 20
        visible: root.place.id !== undefined
        onClicked: mecultivateBridge.selectPlace("")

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
        anchors.fill: parent
        anchors.leftMargin: 22
        anchors.rightMargin: 15
        anchors.topMargin: 20
        anchors.bottomMargin: 18
        contentWidth: width
        contentHeight: scene.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        Column {
            id: scene
            width: scroll.width - 8
            spacing: 13

            Row {
                width: parent.width
                spacing: 13
                visible: root.place.id !== undefined

                Rectangle {
                    width: 48
                    height: 48
                    radius: 6
                    color: "#e5dcc9"
                    border.color: root.accent
                    border.width: 1

                    Label {
                        anchors.centerIn: parent
                        text: root.glyphFor(root.placeKind)
                        color: root.accent
                        font.pixelSize: 22
                        font.family: "Georgia"
                    }
                }

                Column {
                    width: parent.width - 61
                    spacing: 3

                    Label {
                        width: parent.width - 28
                        text: (root.place.subtitle || "НАЙДЕННОЕ МЕСТО").toUpperCase()
                        color: root.accent
                        font.pixelSize: 9
                        font.letterSpacing: 1.6
                        elide: Text.ElideRight
                    }

                    Label {
                        width: parent.width - 28
                        text: root.place.name || ""
                        color: "#30453f"
                        font.pixelSize: 20
                        font.family: "Georgia"
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Label {
                width: parent.width
                visible: root.place.id !== undefined
                text: root.place.note || ""
                color: "#665f53"
                font.pixelSize: 12
                lineHeight: 1.25
                wrapMode: Text.WordWrap
            }

            Rectangle {
                width: parent.width
                height: travelContent.implicitHeight + 24
                radius: 6
                color: "#e7ddca"
                border.color: "#bca984"
                visible: root.activity.id === undefined && root.place.id !== undefined
                         && !root.place.here

                Column {
                    id: travelContent
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 8

                    Label {
                        width: parent.width
                        text: "До места около " + (root.place.days || 0) + " дней; нужно примерно "
                              + (root.place.supplies || 0) + " припасов. Дела места откроются после прибытия."
                        color: root.place.suppliesEnough ? "#786d5c" : "#a45d52"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }

                    Button {
                        id: travelButton
                        width: parent.width
                        height: 34
                        text: "ПРОЛОЖИТЬ ПУТЬ  ·  " + (root.place.days || 0) + " ДН. · "
                              + (root.place.supplies || 0) + " ПРИП."
                        onClicked: mecultivateBridge.setDestination(root.place.x, root.place.y)

                        background: Rectangle {
                            radius: 4
                            color: travelButton.hovered ? "#94713a" : "#806032"
                            border.color: root.accent
                        }
                        contentItem: Label {
                            text: travelButton.text
                            color: "#fff0ce"
                            font.pixelSize: 10
                            font.letterSpacing: 1.0
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: currentContent.implicitHeight + 26
                radius: 7
                color: "#e3d9c0"
                border.color: root.accent
                visible: root.activity.id !== undefined

                Column {
                    id: currentContent
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 13
                    spacing: 9

                    Label {
                        text: "СЕЙЧАС  ·  " + (root.activity.category || "ЗАНЯТИЕ").toUpperCase()
                        color: root.accent
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }

                    Label {
                        width: parent.width
                        text: root.activity.name || ""
                        color: "#30453f"
                        font.pixelSize: 16
                        wrapMode: Text.WordWrap
                    }

                    Label {
                        text: (root.activity.daysDone || 0) + " из " + (root.activity.days || 0) + " дней"
                        color: "#786d5c"
                        font.pixelSize: 11
                    }

                    Rectangle {
                        width: parent.width
                        height: 5
                        radius: 2
                        color: "#c3b7a3"
                        Rectangle {
                            width: parent.width * (root.activity.progress || 0)
                            height: parent.height
                            radius: 2
                            color: root.accent
                        }
                    }

                    Button {
                        id: stopButton
                        width: 112
                        height: 30
                        text: "ПРЕРВАТЬ"
                        onClicked: mecultivateBridge.stopActivity()
                        background: Rectangle {
                            radius: 4
                            color: stopButton.hovered ? "#d9c3ba" : "#ead4c6"
                            border.color: "#b97b70"
                        }
                        contentItem: Label {
                            text: stopButton.text
                            color: "#8c5045"
                            font.pixelSize: 10
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }

            Label {
                width: parent.width
                visible: false
                text: "ЧЕМ ЗАНЯТЬСЯ"
                color: "#8a7d69"
                font.pixelSize: 9
                font.letterSpacing: 1.8
            }

            Repeater {
                model: []

                delegate: Rectangle {
                    id: offerCard
                    width: scene.width
                    height: offerContent.implicitHeight + 24
                    radius: 6
                    color: modelData.available
                           ? (offerMouse.containsMouse ? "#e2d5bd" : "#eee5d3")
                           : "#e1d9ca"
                    border.color: modelData.available ? "#c5b18a" : "#cec3ad"
                    opacity: modelData.available ? 1.0 : 0.72

                    Column {
                        id: offerContent
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 5

                        Row {
                            width: parent.width
                            spacing: 8

                            Label {
                                width: parent.width - daysLabel.width - 8
                                text: (modelData.category || "ЗАНЯТИЕ").toUpperCase()
                                color: modelData.available ? root.accent : "#9a8f7a"
                                font.pixelSize: 8
                                font.letterSpacing: 1.3
                                elide: Text.ElideRight
                            }

                            Label {
                                id: daysLabel
                                text: modelData.days + " ДН."
                                color: "#8a7d69"
                                font.pixelSize: 9
                            }
                        }

                        Label {
                            width: parent.width
                            text: modelData.name
                            color: modelData.available ? "#3d4f49" : "#918878"
                            font.pixelSize: 14
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            visible: (modelData.summary || "") !== ""
                            text: modelData.summary || ""
                            color: "#786d5c"
                            font.pixelSize: 11
                            lineHeight: 1.18
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            visible: (modelData.reward || "") !== ""
                            text: modelData.reward || ""
                            color: modelData.available ? "#4f7165" : "#908b7b"
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            visible: !modelData.available && (modelData.reason || "") !== ""
                            text: modelData.reason || ""
                            color: "#976a5c"
                            font.pixelSize: 10
                            lineHeight: 1.15
                            wrapMode: Text.WordWrap
                        }

                        Label {
                            width: parent.width
                            visible: modelData.daysDone > 0 && modelData.available
                            text: "Уже прожито: " + modelData.daysDone + " дн."
                            color: "#8a7d69"
                            font.pixelSize: 9
                        }
                    }

                    MouseArea {
                        id: offerMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        enabled: modelData.available
                        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked: mecultivateBridge.startActivity(modelData.id)
                    }
                }
            }

            Label {
                width: parent.width
                visible: false
                text: "Для этого места нет доступных занятий."
                color: "#8a7d69"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Button {
                id: activitiesButton
                width: parent.width
                height: 38
                visible: root.activity.id === undefined && Boolean(root.place.here)
                text: "ОТКРЫТЬ ЗАНЯТИЯ"
                onClicked: root.activitiesRequested()
                background: Rectangle {
                    radius: 5
                    color: activitiesButton.hovered ? "#94713a" : "#806032"
                    border.color: root.accent
                }
                contentItem: Label {
                    text: activitiesButton.text
                    color: "#fff0ce"
                    font.pixelSize: 10
                    font.letterSpacing: 1.1
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }
}
