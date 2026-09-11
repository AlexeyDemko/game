import QtQuick

// Первый production-like VFX: кадры рисуются один раз в атласе, а QML
// Scene Graph отвечает только за перемещение и прозрачность небольшого Item.
// Полноэкранный Canvas для Нефритовой иглы больше не перерисовывается.
Item {
    id: effect

    property real fromX: 0
    property real toX: 0
    property real centreY: 0
    property real travel: 0
    property real visualScale: 1
    property int direction: 1

    visible: false
    opacity: 0
    width: Math.max(118, 230 * effect.visualScale)
    height: width
    x: effect.fromX + (effect.toX - effect.fromX) * effect.travel - width / 2
    y: effect.centreY - height / 2

    transform: Scale {
        origin.x: effect.width / 2
        origin.y: effect.height / 2
        xScale: effect.direction < 0 ? -1 : 1
    }

    AnimatedSprite {
        id: frames
        anchors.fill: parent
        source: "../../assets/combat/vfx/jade_needle/jade_needle_v1.png"
        frameWidth: 512
        frameHeight: 512
        frameCount: 6
        frameRate: 11
        loops: 1
        interpolate: false
        running: false
    }

    SequentialAnimation {
        id: flight

        PauseAnimation { duration: 90 }
        NumberAnimation {
            target: effect
            property: "travel"
            from: 0
            to: 1
            duration: 300
            easing.type: Easing.InCubic
        }
        PauseAnimation { duration: 110 }
        NumberAnimation {
            target: effect
            property: "opacity"
            from: 1
            to: 0
            duration: 70
        }
        ScriptAction {
            script: {
                frames.stop()
                effect.visible = false
            }
        }
    }

    function play(startX, finishX, y, scale, facing) {
        flight.stop()
        frames.stop()
        effect.fromX = startX
        effect.toX = finishX
        effect.centreY = y
        effect.visualScale = scale
        effect.direction = facing
        effect.travel = 0
        effect.opacity = 1
        effect.visible = true
        frames.restart()
        flight.restart()
    }

    function cancel() {
        flight.stop()
        frames.stop()
        effect.visible = false
        effect.opacity = 0
        effect.travel = 0
    }
}
