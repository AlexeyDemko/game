import QtQuick
import QtQuick.Controls

// Одна строка текущего действия у края экрана.
//
// Живой прогон SB5 назвал прежнюю полосу «широкой»: девяносто пикселей и три
// колонки закрывали карту ради того, что читается одной строкой. Здесь
// остаётся необходимое — что идёт, сколько осталось, чем остановить, — а цена
// и ближайший результат раскрываются по нажатию и только когда нужны.
Rectangle {
    id: root

    property var activity: ({})
    property bool compact: false
    property bool paused: false
    property bool expanded: false

    readonly property string detailText: {
        var parts = [];
        if (root.activity.costLine)
            parts.push(root.activity.costLine);
        if (root.activity.nextResult || root.activity.nextStage)
            parts.push(root.activity.nextResult || root.activity.nextStage);
        return parts.join("   ·   ");
    }
    readonly property bool hasDetail: root.detailText !== ""

    function stopCurrent() {
        var kind = root.activity.type || "activity";
        if (kind === "job")
            mecultivateBridge.stopJob();
        else if (kind === "travel")
            mecultivateBridge.stopTravel();
        else if (kind === "breakthrough")
            mecultivateBridge.retreatBreakthrough();
        else
            mecultivateBridge.stopActivity();
    }

    visible: root.activity.id !== undefined
    width: Math.min(root.compact ? 560 : 700, parent ? parent.width - 48 : 700)
    // Сорок восемь пикселей на строку и ещё столько же на раскрытые подробности.
    height: 48 + (root.expanded && root.hasDetail ? 34 : 0)
    Behavior on height { NumberAnimation { duration: 110 } }
    radius: 6
    color: "#f2f4eee2"
    border.color: "#6f9b91"
    border.width: 1

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onWheel: function(wheel) { wheel.accepted = true; }
        onClicked: function(mouse) {
            if (root.hasDetail)
                root.expanded = !root.expanded;
            mouse.accepted = true;
        }
    }

    Row {
        id: line
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        height: 48
        spacing: 10

        // Пауза — единственное состояние, которое стоит назвать словом:
        // всё остальное видно по самой полосе.
        Rectangle {
            width: 6
            height: 6
            radius: 3
            anchors.verticalCenter: parent.verticalCenter
            color: root.paused ? "#b97b70" : "#5d8e82"
        }

        Label {
            id: title
            width: Math.min(parent.width * 0.34, 210)
            anchors.verticalCenter: parent.verticalCenter
            text: root.activity.name || ""
            color: "#30453f"
            font.pixelSize: 13
            elide: Text.ElideRight
        }

        Column {
            width: parent.width - title.width - stopButton.width - detailHint.width - 46
            anchors.verticalCenter: parent.verticalCenter
            spacing: 3

            SmoothProgressBar {
                width: parent.width
                compact: true
                visible: root.activity.showProgress !== false
                progress: root.activity.progress || 0
                // Ключ фазы приходит из проекции: смена круга ставит заливку
                // в новое значение мгновенно, без отката с полного до нуля.
                phaseKey: root.activity.phaseKey || ""
                paused: root.activity.paused === true
            }

            Label {
                width: parent.width
                text: {
                    var left = root.activity.remainingLabel || "";
                    var done = root.activity.progressLabel || "";
                    if (left && done)
                        return done + "  ·  " + left;
                    return left || done;
                }
                color: "#665f53"
                font.pixelSize: 10
                elide: Text.ElideRight
            }
        }

        Label {
            id: detailHint
            width: root.hasDetail ? 14 : 0
            visible: root.hasDetail
            anchors.verticalCenter: parent.verticalCenter
            text: root.expanded ? "▾" : "▸"
            color: "#8a9a92"
            font.pixelSize: 11
        }

        Button {
            id: stopButton
            width: 78
            height: 26
            anchors.verticalCenter: parent.verticalCenter
            // Ход сохраняется: это откладывание, а не потеря сделанного.
            text: root.activity.stopLabel || "ОТЛОЖИТЬ"
            onClicked: root.stopCurrent()
            background: Rectangle {
                radius: 4
                color: stopButton.hovered ? "#dfc9bf" : "#ead8cb"
                border.color: "#b97b70"
            }
            contentItem: Label {
                text: stopButton.text
                color: "#8c5045"
                font.pixelSize: 9
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }
    }

    Label {
        anchors.top: line.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 28
        anchors.rightMargin: 12
        visible: root.expanded && root.hasDetail
        text: root.detailText
        color: "#75684f"
        font.pixelSize: 10
        elide: Text.ElideRight
    }
}
