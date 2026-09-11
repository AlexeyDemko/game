import QtQuick
import QtQuick.Controls

// IR4: одно короткое уведомление на карте — и не больше одного.
//
// Показывается только самая свежая тихая запись и только один раз: дальше её
// место — на странице занятия, в спокойном поле последних записей. Уведомление
// не останавливает время, ничего не спрашивает и уходит само.
Rectangle {
    id: root

    property var situations: ({})
    readonly property var records: situations.records || []
    readonly property var latest: root.records.length > 0 ? root.records[0] : ({})
    property int seenDay: -1
    property string seenId: ""
    property bool shown: false

    function stamp() {
        return (root.latest.id || "") + ":" + (root.latest.day || 0);
    }

    onRecordsChanged: {
        if (root.records.length === 0)
            return;
        var mark = root.stamp();
        if (mark === root.seenId)
            return;
        root.seenId = mark;
        root.seenDay = root.latest.day || 0;
        root.shown = true;
        hideTimer.restart();
    }

    visible: root.shown
    width: Math.min(420, parent ? parent.width - 48 : 420)
    height: body.implicitHeight + 22
    radius: 6
    color: "#f2f3ecdd"
    border.color: "#b3a68f"
    border.width: 1
    z: 29

    Column {
        id: body
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 11
        spacing: 3

        Label {
            width: parent.width
            text: root.latest.title || ""
            color: "#30453f"
            font.pixelSize: 14
            font.family: "Georgia"
            wrapMode: Text.WordWrap
        }
        Label {
            width: parent.width
            text: root.latest.note || ""
            color: "#665f53"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: root.shown = false
    }

    Timer {
        id: hideTimer
        interval: 5200
        onTriggered: root.shown = false
    }
}
