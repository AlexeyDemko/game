import QtQuick
import QtQuick.Controls

Rectangle {
    id: root

    property var activity: ({})
    property bool running: false
    property real progress: 0
    // Фаза и пауза приходят из проекции вместе с выполнением: иначе полоса
    // на границе круга поехала бы назад.
    property string phaseKey: ""
    property bool paused: false
    signal chosen(string activityId)

    readonly property bool available: root.activity.available !== false
    readonly property string outcome: (root.activity.rewardPreview || "") !== ""
                                      ? root.activity.rewardPreview
                                      : (root.activity.reward || "")

    width: 250
    height: 84
    radius: 6
    color: root.running ? "#e6f0ead6"
           : (root.available
              ? (area.containsMouse ? "#f5e5d8be" : "#eff1e8d5")
              : "#e8ddd5c6")
    border.color: root.running ? "#5d8e82" : (root.available ? "#a89065" : "#bdb4a3")
    border.width: 1
    // Недоступное приглушено, а не подписано словами: серая карточка уже
    // сказала всё, что нужно, а объяснение читается как оправдание.
    opacity: root.available ? 1.0 : 0.5

    Column {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 4

        Row {
            width: parent.width
            Label {
                width: parent.width - days.width - 8
                text: root.activity.name || ""
                color: root.available ? "#30453f" : "#837c6f"
                font.pixelSize: 13
                elide: Text.ElideRight
            }
            Label {
                id: days
                text: (root.activity.days || 0) + " дн."
                color: "#80652f"
                font.pixelSize: 11
            }
        }

        SmoothProgressBar {
            visible: root.running
            width: parent.width
            compact: true
            progress: root.progress
            phaseKey: root.phaseKey
            paused: root.paused
        }

        Label {
            width: parent.width
            visible: root.running
            text: "идёт сейчас"
            color: "#5d8e82"
            font.pixelSize: 11
        }

        Label {
            width: parent.width
            visible: !root.running
            text: !root.available ? ""
                  : ((root.activity.cost || 0) > 0
                     ? "Цена: " + root.activity.cost + " припасов · " + root.outcome
                     : root.outcome)
            color: root.available ? "#5f6659" : "#976a5c"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        enabled: root.available && !root.running
        preventStealing: true
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.chosen(root.activity.id)
    }
}
