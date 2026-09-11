import QtQuick
import QtQuick.Controls

Rectangle {
    id: root

    property var feedback: ({})
    property int seenToken: 0
    property bool shown: false
    property bool suppressed: false
    property string placeName: ""
    signal enterRequested()

    onFeedbackChanged: {
        var token = root.feedback.token || 0;
        if (token > 0 && token !== root.seenToken) {
            root.seenToken = token;
            root.shown = true;
            hideTimer.restart();
        }
    }

    visible: root.shown && !root.suppressed
    width: Math.min(460, parent ? parent.width - 48 : 460)
    height: content.implicitHeight + 24 + (root.placeName !== "" ? 36 : 0)
    radius: 6
    color: "#f2f3ecdd"
    border.color: "#a89065"
    border.width: 1

    Column {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 12
        spacing: 4

        Label {
            width: parent.width - closeButton.width - 8
            text: root.feedback.title || ""
            color: "#30453f"
            font.pixelSize: 15
            font.family: "Georgia"
            wrapMode: Text.WordWrap
        }
        Label {
            width: parent.width - closeButton.width - 8
            text: root.feedback.text || ""
            color: "#665f53"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }
    }

    Button {
        id: closeButton
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 8
        width: 28
        height: 28
        text: "×"
        onClicked: root.shown = false
        background: Rectangle { color: "transparent" }
    }

    NavButton {
        objectName: "arrivalEnter"
        visible: root.placeName !== ""
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 8
        text: "Войти"
        onClicked: { root.shown = false; root.enterRequested(); }
    }

    Timer {
        id: hideTimer
        interval: 5200
        onTriggered: root.shown = false
    }
}
