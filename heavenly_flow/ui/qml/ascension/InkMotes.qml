import QtQuick 2.15

// Ambient ink motes drifting upward. Deliberately few and deliberately faint:
// the point is that the scene is never completely still, not that it sparkles.
Item {
    id: root

    property int count: 10
    property color tone: "#5c6f66"
    property bool frozen: false

    Repeater {
        model: root.count
        delegate: Rectangle {
            id: mote
            required property int index

            width: 2 + (index % 3)
            height: width
            radius: width / 2
            color: root.tone
            opacity: 0
            x: root.width * ((index * 0.137 + 0.06) % 1)
            y: root.height

            SequentialAnimation {
                running: !root.frozen
                loops: Animation.Infinite
                PauseAnimation { duration: mote.index * 1300 }
                ParallelAnimation {
                    NumberAnimation {
                        target: mote; property: "y"
                        from: root.height * 0.95; to: root.height * 0.08
                        duration: 12000 + mote.index * 900; easing.type: Easing.InOutSine
                    }
                    NumberAnimation {
                        target: mote; property: "x"
                        to: root.width * (((mote.index * 0.137 + 0.06) % 1) + (mote.index % 2 ? 0.06 : -0.06))
                        duration: 12000 + mote.index * 900; easing.type: Easing.InOutSine
                    }
                    SequentialAnimation {
                        NumberAnimation { target: mote; property: "opacity"; to: 0.22; duration: 2400 }
                        PauseAnimation { duration: 6000 + mote.index * 600 }
                        NumberAnimation { target: mote; property: "opacity"; to: 0; duration: 3200 }
                    }
                }
            }
        }
    }
}
