import QtQuick 2.15

// Two soft ink blooms in the colour of the chosen path, drifting on different
// periods behind the portrait. Total opacity stays under a quarter so it reads
// as breath rather than as a neon glow.
Item {
    id: root

    property color primary: "#5d8e82"
    property color secondary: "#c6bda6"
    property real intensity: 1.0     // rises while the path's own practice runs
    property bool alarmed: false     // resource shortage: the breath goes grey
    property bool frozen: false      // paused
    // Ремесло меняет не цвет, а поведение дыхания: печь дышит чаще и ярче,
    // Инь — реже и тусклее. Цвет приходит уже смешанным из модели.
    property real breath: 1.0
    property real drift: 1.0

    opacity: alarmed ? 0.14 : Math.min(0.30, 0.20 * intensity / Math.max(.5, breath))
    Behavior on opacity { NumberAnimation { duration: 1400; easing.type: Easing.InOutQuad } }

    Canvas {
        id: bloomA
        anchors.fill: parent
        onPaint: paintBloom(getContext("2d"), root.alarmed ? "#9c6a5f" : root.primary, 0.40, 0.36, 0.62)
        RotationAnimator on rotation { from: 0; to: 360; duration: 26000 / Math.max(.4, root.drift); loops: Animation.Infinite; running: !root.frozen }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    Canvas {
        id: bloomB
        anchors.fill: parent
        onPaint: paintBloom(getContext("2d"), root.alarmed ? "#7d6a63" : root.secondary, 0.62, 0.56, 0.48)
        RotationAnimator on rotation { from: 360; to: 0; duration: 18000 / Math.max(.4, root.drift); loops: Animation.Infinite; running: !root.frozen }
        SequentialAnimation on scale {
            loops: Animation.Infinite
            running: !root.frozen
            NumberAnimation { to: 1.08; duration: 3200 * root.breath; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.0; duration: 3200 * root.breath; easing.type: Easing.InOutSine }
        }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    function paintBloom(ctx, tone, cx, cy, radius) {
        ctx.clearRect(0, 0, width, height)
        var r = Math.max(width, height) * radius
        var gradient = ctx.createRadialGradient(width * cx, height * cy, r * 0.05, width * cx, height * cy, r)
        gradient.addColorStop(0, Qt.rgba(tone.r, tone.g, tone.b, 0.85))
        gradient.addColorStop(0.55, Qt.rgba(tone.r, tone.g, tone.b, 0.28))
        gradient.addColorStop(1, Qt.rgba(tone.r, tone.g, tone.b, 0))
        ctx.fillStyle = gradient
        ctx.fillRect(0, 0, width, height)
    }

    onPrimaryChanged: { bloomA.requestPaint(); bloomB.requestPaint() }
    onSecondaryChanged: { bloomA.requestPaint(); bloomB.requestPaint() }
    onAlarmedChanged: { bloomA.requestPaint(); bloomB.requestPaint() }
}
