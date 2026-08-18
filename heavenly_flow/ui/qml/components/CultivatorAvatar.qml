import QtQuick

Item {
    id: root
    property color accent: "#67dcb0"
    property color robeColor: "#203c5b"
    property color skinColor: "#d9c5aa"
    property bool player: false
    property bool tracked: false
    property bool unknown: false
    property bool showSword: false
    property bool compact: false
    property string activity: "cultivate"

    implicitWidth: compact ? 34 : 118
    implicitHeight: compact ? 48 : 164

    // A deliberately schematic paper-doll silhouette. It is made only from QML
    // primitives so the project does not depend on external sprite assets yet.
    Item {
        id: figure
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        width: compact ? 28 : 88
        height: compact ? 42 : 142


        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            width: compact ? 28 : 82
            height: width
            radius: width / 2
            color: "transparent"
            border.width: compact ? 1 : 2
            border.color: root.accent
            opacity: root.player ? 0.24 : (root.tracked ? 0.20 : 0.11)
            SequentialAnimation on scale {
                loops: Animation.Infinite
                NumberAnimation { from: 0.92; to: 1.08; duration: 1900; easing.type: Easing.InOutSine }
                NumberAnimation { from: 1.08; to: 0.92; duration: 1900; easing.type: Easing.InOutSine }
            }
        }

        // Robe / torso.
        Rectangle {
            id: torso
            anchors.horizontalCenter: parent.horizontalCenter
            y: compact ? 18 : 55
            width: compact ? 13 : 40
            height: compact ? 19 : 62
            radius: compact ? 5 : 14
            color: root.unknown ? "#35445b" : root.robeColor
            border.color: root.accent
            border.width: root.player || root.tracked ? 2 : 1
        }
        Rectangle {
            anchors.horizontalCenter: torso.horizontalCenter
            y: torso.y + torso.height * 0.48
            width: torso.width * 1.45
            height: torso.height * 0.46
            radius: height / 2
            color: torso.color
            opacity: 0.98
        }

        // Sleeves.
        Rectangle {
            x: torso.x - (compact ? 4 : 15); y: torso.y + (compact ? 4 : 12)
            width: compact ? 8 : 25; height: compact ? 4 : 8; radius: height / 2
            rotation: -22; color: torso.color; border.color: root.accent; border.width: 1
        }
        Rectangle {
            x: torso.x + torso.width - (compact ? 4 : 10); y: torso.y + (compact ? 4 : 12)
            width: compact ? 8 : 25; height: compact ? 4 : 8; radius: height / 2
            rotation: 22; color: torso.color; border.color: root.accent; border.width: 1
        }

        // Head and top knot.
        Rectangle {
            id: head
            anchors.horizontalCenter: parent.horizontalCenter
            y: compact ? 6 : 25
            width: compact ? 11 : 31
            height: width
            radius: width / 2
            color: root.unknown ? "#667289" : root.skinColor
            border.color: root.player ? "#f2d47b" : "#b6c1d3"
            border.width: 1
        }
        Rectangle {
            anchors.horizontalCenter: head.horizontalCenter
            y: head.y - (compact ? 3 : 8)
            width: compact ? 5 : 12
            height: compact ? 5 : 12
            radius: width / 2
            color: "#192033"
        }

        // Sword path visual cue.
        Rectangle {
            visible: root.showSword
            x: compact ? 23 : 70
            y: compact ? 9 : 29
            width: compact ? 2 : 4
            height: compact ? 26 : 86
            radius: width / 2
            rotation: 18
            color: root.player ? "#f0cf72" : "#b7c7dd"
            opacity: 0.92
        }

        // Activity glyph gives the player model a readable current state.
        Rectangle {
            visible: root.player && !root.compact
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            width: 64; height: 22; radius: 11
            color: "#cc0c1628"; border.color: root.accent
            Text {
                anchors.centerIn: parent
                text: root.activity === "explore" ? "➜ explore" : (root.activity === "rest" ? "◌ rest" : "☯ cultivate")
                color: "#dce7f5"; font.pixelSize: 8; font.bold: true
            }
        }
    }
}
