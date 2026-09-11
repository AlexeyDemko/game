import QtQuick

Item {
    id: field
    property real shieldPoints: 0
    property bool alive: true
    property int facing: 1
    property real lastPoints: 0
    property real pulse: 0
    property bool gaining: true
    property real breathe: 0
    property real strength: Math.min(1, Math.max(0, shieldPoints) / 28)
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"
    opacity: shieldPoints > 0 && alive ? 1 : 0
    visible: opacity > 0.001
    Behavior on opacity { NumberAnimation { duration: 220 } }
    Behavior on strength { NumberAnimation { duration: 180 } }

    onShieldPointsChanged: {
        if (Math.abs(shieldPoints - lastPoints) > 0.05) {
            gaining = shieldPoints > lastPoints
            pulse = 1
            feedback.restart()
        }
        lastPoints = shieldPoints
    }
    NumberAnimation {
        id: feedback
        target: field; property: "pulse"; from: 1; to: 0; duration: 400
    }
    SequentialAnimation on breathe {
        running: field.visible && field.shieldPoints > 0 && field.alive
        loops: Animation.Infinite
        NumberAnimation { to: 1; duration: 1900; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: 1900; easing.type: Easing.InOutSine }
    }

    Image {
        anchors.fill: parent
        source: field.artRoot + "barrier_shell.svg"
        opacity: 0.42 + field.strength * 0.46 + field.breathe * 0.08
        scale: 0.99 + field.breathe * 0.012
    }
    Image {
        anchors.fill: parent
        source: field.artRoot + "barrier_shell.svg"
        opacity: field.gaining ? field.pulse * 0.56 : field.pulse * 0.16
        scale: field.gaining ? 0.82 + (1 - field.pulse) * 0.26 : 1 + (1 - field.pulse) * 0.05
    }
    Image {
        width: parent.width * 0.88; height: width
        x: (field.facing > 0 ? parent.width * 0.8 : parent.width * 0.2) - width / 2
        y: parent.height * 0.48 - height / 2
        source: field.artRoot + "halo.svg"
        opacity: field.gaining ? 0 : field.pulse * 0.68
    }
    Rectangle {
        width: parent.width * (0.12 + (1 - field.pulse) * 0.44)
        height: width * 1.3
        x: (field.facing > 0 ? parent.width * 0.78 : parent.width * 0.22) - width / 2
        y: parent.height * 0.48 - height / 2
        radius: width / 2
        color: "transparent"
        border.color: "#b5fff0"; border.width: 1
        opacity: field.gaining ? 0 : field.pulse * 0.45
    }
}
