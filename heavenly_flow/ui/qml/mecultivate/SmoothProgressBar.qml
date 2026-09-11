import QtQuick

// Одна полоса на всю игру. Толщина её не касается процента.
//
// Живой прогон: «полоса то тонкая, то толстая». Причина была конкретной —
// заливка меняла `scale`, а это двумерное преобразование: при десяти процентах
// заполнения высота тоже становилась десятью процентами. Здесь трек стоит
// неподвижно, а заливка меняет только ширину внутри него.
Item {
    id: root

    // Подтверждённое выполнение. Рисовальщик ничего не начисляет и не
    // додумывает: это доля круга, посчитанная симуляцией.
    property real progress: 0
    // Ключ визуальной фазы. Его смена — это новый круг, а не движение назад:
    // заливка обязана встать в новое значение мгновенно, без отката.
    property string phaseKey: ""
    property bool paused: false
    property color trackColor: "#c3b7a3"
    property color fillColor: "#5d8e82"
    property bool compact: false
    // Толщина трека — постоянная величина. Ни процент, ни наведение, ни
    // активность на неё не влияют.
    property real trackHeight: root.compact ? 9 : 13

    readonly property real clamped: Math.max(0, Math.min(1, root.progress))
    // На время смены фазы движение выключается: иначе полный круг уезжал бы
    // в ноль анимацией, и игрок видел бы, как у него отнимают сделанное.
    property bool jumping: false

    implicitHeight: root.trackHeight

    onPhaseKeyChanged: {
        root.jumping = true;
        jumpTimer.restart();
    }

    Timer {
        id: jumpTimer
        interval: 16
        onTriggered: root.jumping = false
    }

    Rectangle {
        id: track
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        height: root.trackHeight
        radius: height / 2
        color: root.trackColor
        border.color: "#b3a68f"
        border.width: 1
        clip: true

        Rectangle {
            id: fill
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: track.width * root.clamped
            radius: height / 2
            color: root.fillColor

            // Анимируется только ширина. Прежняя версия двигала `scale` всего
            // прямоугольника и вместе с шириной тянула высоту.
            Behavior on width {
                enabled: !root.jumping && !root.paused
                // Цель сдвигается снова раньше, чем предыдущий переход кончился.
                // NumberAnimation перезапускал easing на каждом тике симуляции —
                // это и был видимый рывок.
                SmoothedAnimation {
                    velocity: 220
                    maximumEasingTime: 110
                }
            }
        }
    }
}
