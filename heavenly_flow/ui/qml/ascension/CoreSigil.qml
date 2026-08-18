import QtQuick 2.15

// The Golden Core drawn as a procedural seal, one shape per doctrine.
//
// Everything is painted once and then only transformed, so the sigil turns and
// breathes at 60 fps without repainting a Canvas every frame. The pulse period
// is driven by the current activity cycle: the interface breathes in time with
// the game.
Item {
    id: root

    property string kind: ""          // "faceted" | "rings" | "mirror"
    property color tone: "#c99a43"
    property real cycleSeconds: 8     // pulse period, taken from the active bar
    property bool frozen: false

    visible: kind !== ""
    implicitWidth: 96
    implicitHeight: 96

    Item {
        id: pulse
        anchors.fill: parent
        scale: 1
        SequentialAnimation on scale {
            loops: Animation.Infinite
            running: root.visible && !root.frozen
            NumberAnimation { to: 1.045; duration: Math.max(600, root.cycleSeconds * 500); easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.0; duration: Math.max(600, root.cycleSeconds * 500); easing.type: Easing.InOutSine }
        }

        Canvas {
            id: outer
            anchors.fill: parent
            onPaint: root.paint(getContext("2d"), true)
            RotationAnimator on rotation { from: 0; to: 360; duration: 42000; loops: Animation.Infinite; running: root.visible && !root.frozen }
            onWidthChanged: requestPaint()
        }

        Canvas {
            id: inner
            anchors.fill: parent
            onPaint: root.paint(getContext("2d"), false)
            RotationAnimator on rotation { from: 360; to: 0; duration: 27000; loops: Animation.Infinite; running: root.visible && !root.frozen }
            onWidthChanged: requestPaint()
        }
    }

    onKindChanged: { outer.requestPaint(); inner.requestPaint() }
    onToneChanged: { outer.requestPaint(); inner.requestPaint() }

    function paint(ctx, isOuter) {
        ctx.reset()
        ctx.clearRect(0, 0, width, height)
        var cx = width / 2
        var cy = height / 2
        var radius = Math.min(width, height) / 2 - 4
        ctx.strokeStyle = Qt.rgba(tone.r, tone.g, tone.b, isOuter ? 0.85 : 0.55)
        ctx.lineWidth = isOuter ? 1.6 : 1.1
        if (kind === "faceted") paintFaceted(ctx, cx, cy, radius, isOuter)
        else if (kind === "rings") paintRings(ctx, cx, cy, radius, isOuter)
        else if (kind === "mirror") paintMirror(ctx, cx, cy, radius, isOuter)
    }

    function paintFaceted(ctx, cx, cy, radius, isOuter) {
        var sides = isOuter ? 7 : 5
        var r = radius * (isOuter ? 1 : 0.58)
        ctx.beginPath()
        for (var i = 0; i <= sides; ++i) {
            var angle = Math.PI * 2 * i / sides - Math.PI / 2
            var x = cx + Math.cos(angle) * r
            var y = cy + Math.sin(angle) * r
            if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
        }
        ctx.stroke()
        if (!isOuter) return
        // Facet lines from the rim towards the heart of the stone.
        for (var k = 0; k < sides; ++k) {
            var a = Math.PI * 2 * k / sides - Math.PI / 2
            ctx.beginPath()
            ctx.moveTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r)
            ctx.lineTo(cx + Math.cos(a) * r * 0.3, cy + Math.sin(a) * r * 0.3)
            ctx.stroke()
        }
    }

    function paintRings(ctx, cx, cy, radius, isOuter) {
        var count = isOuter ? 3 : 2
        for (var i = 0; i < count; ++i) {
            var r = radius * (isOuter ? 1 - i * 0.17 : 0.5 - i * 0.16)
            var gap = isOuter ? 0.5 + i * 0.35 : 1.1 + i * 0.4
            ctx.beginPath()
            ctx.arc(cx, cy, Math.max(3, r), gap, gap + Math.PI * 1.62)
            ctx.stroke()
        }
    }

    function paintMirror(ctx, cx, cy, radius, isOuter) {
        if (isOuter) {
            ctx.beginPath()
            ctx.arc(cx, cy, radius, 0, Math.PI * 2)
            ctx.stroke()
            return
        }
        // Still water in a bronze mirror: a few ripples of unequal width.
        for (var i = -3; i <= 3; ++i) {
            var y = cy + i * radius * 0.22
            var half = Math.sqrt(Math.max(0, radius * radius * 0.62 - Math.pow(i * radius * 0.22, 2)))
            ctx.globalAlpha = 0.35 + 0.1 * (3 - Math.abs(i))
            ctx.beginPath()
            ctx.moveTo(cx - half, y)
            ctx.lineTo(cx + half, y)
            ctx.stroke()
        }
        ctx.globalAlpha = 1
    }
}
