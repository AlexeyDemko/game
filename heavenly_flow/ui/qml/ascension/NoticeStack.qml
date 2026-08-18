import QtQuick 2.15

// Notices stack up in the bottom-right corner and leave on their own.
//
// The previous single card sat across the top of the window and covered the
// thing the player had just clicked. Here nothing important ever lives, cards
// are narrow, at most three are shown at once, and a click dismisses one early.
Item {
    id: root

    property int maxVisible: 3
    property int lifetimeMs: 4600
    property int cardWidth: 330

    property int _sequence: 0

    function push(title, detail, success) {
        _sequence += 1
        notices.append({"uid": _sequence, "titleText": title, "detailText": detail, "successValue": success === undefined ? true : success})
        while (notices.count > maxVisible)
            notices.remove(0)
    }

    function dismiss(uid) {
        for (var i = 0; i < notices.count; ++i) {
            if (notices.get(i).uid === uid) {
                notices.remove(i)
                return
            }
        }
    }

    ListModel { id: notices }

    Column {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 18
        anchors.bottomMargin: 16
        spacing: 7

        Repeater {
            model: notices
            delegate: Rectangle {
                id: card
                required property int index
                required property int uid
                required property string titleText
                required property string detailText
                required property bool successValue

                width: root.cardWidth
                height: cardColumn.implicitHeight + 18
                radius: 10
                color: successValue ? "#f2e8d0" : "#efd9cd"
                border.color: successValue ? "#c2a262" : "#bb8175"
                opacity: 0
                x: 26

                Column {
                    id: cardColumn
                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                    anchors.margins: 9
                    spacing: 2
                    Text {
                        width: parent.width
                        text: card.titleText
                        color: card.successValue ? "#6f5320" : "#8a4f47"
                        font.pixelSize: 9; font.bold: true
                        elide: Text.ElideRight
                    }
                    Text {
                        width: parent.width
                        text: card.detailText
                        color: "#6c6455"; font.pixelSize: 8
                        wrapMode: Text.WordWrap
                        maximumLineCount: 3; elide: Text.ElideRight
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.dismiss(card.uid)
                }

                // Slide in from the right edge, hold, then fade out and remove.
                ParallelAnimation {
                    running: true
                    NumberAnimation { target: card; property: "opacity"; to: .97; duration: 220 }
                    NumberAnimation { target: card; property: "x"; to: 0; duration: 320; easing.type: Easing.OutCubic }
                }

                SequentialAnimation {
                    running: true
                    PauseAnimation { duration: root.lifetimeMs }
                    NumberAnimation { target: card; property: "opacity"; to: 0; duration: 420 }
                    ScriptAction { script: root.dismiss(card.uid) }
                }
            }
        }
    }
}
