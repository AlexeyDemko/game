import QtQuick
import QtQuick.Controls

// Карточка дела с постоянной высотой и явной кнопкой.
//
// Живой прогон: список прыгал под курсором, а нажатие иногда не срабатывало.
// Причины были в самой карточке. Высота считалась от содержимого, а часть
// строк появлялась по мере данных («Сохранено: N дн.», уровень выучки) — с
// первым же кругом карточка становилась выше и сдвигала все следующие.
// Вся строка была одной MouseArea с `preventStealing`, поэтому протяжка по
// списку не прокручивала его, а щелчок сразу запускал затратное дело.
//
// Здесь высота постоянна, места под меняющиеся числа зарезервированы, а
// запускает дело отдельная кнопка. Щелчок по строке только выбирает её.
Rectangle {
    id: root

    property var activity: ({})
    property color accent: "#5d8e82"
    property bool selected: false
    property bool running: false
    property real progress: 0
    property string phaseKey: ""
    property bool paused: false
    signal chosen(string activityId)
    signal picked(string activityId)

    readonly property bool available: root.activity.available !== false
    readonly property string outcome: (root.activity.rewardPreview || "") !== ""
                                      ? root.activity.rewardPreview
                                      : (root.activity.reward || "")
    // Одна строка о деле: чем оно полезно, а если недоступно — почему.
    readonly property string line: root.available
                                   ? root.outcome
                                   : (root.activity.reason || "")

    width: parent ? parent.width : 420
    // Высота не зависит от данных. Иначе первый же прирост двигает список.
    height: 132
    radius: 6
    color: root.running ? "#e3efe6"
           : (root.available
              ? (root.selected ? "#e9dcc4" : "#eee5d3")
              : "#e1d9ca")
    border.color: root.running ? root.accent
                  : (root.selected ? "#b39a63"
                     : (root.available ? "#c5b18a" : "#cec3ad"))
    border.width: root.running || root.selected ? 2 : 1
    opacity: root.available || root.running ? 1.0 : 0.74

    // Анимируется цвет и рамка, но никогда не высота.
    Behavior on color { ColorAnimation { duration: 100 } }
    Behavior on border.color { ColorAnimation { duration: 100 } }

    MouseArea {
        id: rowArea
        anchors.fill: parent
        hoverEnabled: true
        // Без `preventStealing`: протяжка по карточке обязана прокручивать
        // список, а не застревать на ней.
        onClicked: root.picked(root.activity.id)
    }

    Column {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 11
        spacing: 4

        Row {
            width: parent.width
            spacing: 8
            Label {
                width: parent.width - days.width - 8
                text: (root.activity.category || "ЗАНЯТИЕ").toUpperCase()
                color: root.available ? root.accent : "#9a8f7a"
                font.pixelSize: 10
                font.letterSpacing: 1.0
                elide: Text.ElideRight
            }
            Label {
                id: days
                // Ширина под число зарезервирована: рост уровня не должен
                // передвигать заголовок.
                width: 58
                horizontalAlignment: Text.AlignRight
                text: (root.activity.days || 0) + " ДН."
                color: "#8a7d69"
                font.pixelSize: 11
            }
        }

        Label {
            width: parent.width
            height: 19
            text: root.activity.name || ""
            color: root.available ? "#30453f" : "#918878"
            font.pixelSize: 14
            elide: Text.ElideRight
        }

        Label {
            width: parent.width
            // Две строки зарезервированы всегда, независимо от того, есть ли
            // текст: пустое место лучше прыгающего списка.
            height: 30
            text: root.line
            color: root.available ? "#4f7165" : "#976a5c"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            elide: Text.ElideRight
            maximumLineCount: 2
        }

        Item {
            width: parent.width
            height: 13
            SmoothProgressBar {
                anchors.fill: parent
                visible: root.running
                compact: true
                progress: root.progress
                phaseKey: root.phaseKey
                paused: root.paused
            }
        }
    }

    Row {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 11
        spacing: 8

        Button {
            id: actionButton
            objectName: "activityStart_" + (root.activity.id || "")
            width: 128
            height: 28
            enabled: root.running || root.available
            text: root.running ? "ОСТАНОВИТЬ" : "ЗАНЯТЬСЯ"
            onClicked: root.chosen(root.activity.id)
            background: Rectangle {
                radius: 4
                color: !actionButton.enabled ? "#ded5c3"
                       : root.running
                         ? (actionButton.hovered ? "#dfc9bf" : "#ead8cb")
                         : (actionButton.pressed ? "#c6dbcd"
                            : (actionButton.hovered ? "#dcead9" : "#e6efe2"))
                border.color: root.running ? "#b97b70"
                              : (actionButton.enabled ? "#7fa294" : "#cec3ad")
                Behavior on color { ColorAnimation { duration: 90 } }
            }
            contentItem: Label {
                text: actionButton.text
                color: root.running ? "#8c5045"
                       : (actionButton.enabled ? "#3f6f61" : "#9a8f7a")
                font.pixelSize: 10
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }

        Label {
            width: parent.width - actionButton.width - 8
            anchors.verticalCenter: actionButton.verticalCenter
            // Цена, предел повтора и сохранённые дни — одной строкой справа
            // от кнопки, с постоянным местом.
            text: {
                var parts = [];
                if ((root.activity.cost || 0) > 0)
                    parts.push("цена " + root.activity.cost + " прип.");
                if ((root.activity.daysDone || 0) > 0)
                    parts.push("сохранено " + Math.floor(root.activity.daysDone) + " дн.");
                if ((root.activity.repeatNote || "") !== "")
                    parts.push(root.activity.repeatNote);
                if ((root.activity.masteryName || "") !== "")
                    parts.push(root.activity.masteryName.toLowerCase()
                               + " · " + (root.activity.masteryLevel || 0));
                return parts.join("  ·  ");
            }
            color: "#80652f"
            font.pixelSize: 10
            elide: Text.ElideRight
        }
    }
}
