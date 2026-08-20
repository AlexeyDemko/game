import QtQuick 2.15

// The Golden Core drawn as a procedural seal, one shape per doctrine.
//
// Everything is painted once and then only transformed, so the sigil turns and
// breathes at 60 fps without repainting a Canvas every frame. The pulse period
// is driven by the current activity cycle: the interface breathes in time with
// the game.
Item {
    id: root

    property string kind: ""          // "faceted" | "rings" | "mirror" — от пути
    // Ремесло дорисовывает поверх формы: угли алхимии, знаки письмен, разрывы
    // Инь. Форма говорит, каким путём шёл, знак — чем за это платил.
    property string mark: ""          // "" | "embers" | "glyphs" | "broken"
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
    onMarkChanged: { outer.requestPaint(); inner.requestPaint() }
    onToneChanged: { outer.requestPaint(); inner.requestPaint() }

    function paint(ctx, isOuter) {
        ctx.reset()
        ctx.clearRect(0, 0, width, height)
        var cx = width / 2
        var cy = height / 2
        var radius = Math.min(width, height) / 2 - 4
        var faded = mark === "broken" ? 0.72 : 1.0
        ctx.strokeStyle = Qt.rgba(tone.r, tone.g, tone.b, (isOuter ? 0.85 : 0.55) * faded)
        ctx.lineWidth = (isOuter ? 1.6 : 1.1) * (mark === "broken" ? 0.85 : 1.0)
        // Обод Инь рвётся, но только если сборка Canvas это умеет: без проверки
        // печать не нарисовалась бы вовсе.
        var dashed = mark === "broken" && typeof ctx.setLineDash === "function"
        if (dashed) ctx.setLineDash([5, 4])
        if (kind === "faceted") paintFaceted(ctx, cx, cy, radius, isOuter)
        else if (kind === "rings") paintRings(ctx, cx, cy, radius, isOuter)
        else if (kind === "mirror") paintMirror(ctx, cx, cy, radius, isOuter)
        if (dashed) ctx.setLineDash([])
        if (isOuter) paintCraft(ctx, cx, cy, radius)
    }

    // Знак ремесла живёт на ободе печати и никогда не спорит с её сердцевиной.
    function paintCraft(ctx, cx, cy, radius) {
        if (mark === "embers") {
            // Угли по кромке: печь не гаснет, пока Ядро держит.
            ctx.fillStyle = Qt.rgba(tone.r, tone.g, tone.b, 0.75)
            for (var i = 0; i < 9; ++i) {
                var a = Math.PI * 2 * i / 9 + Math.PI / 18
                var r = radius * (i % 2 === 0 ? 1.02 : 0.9)
                ctx.beginPath()
                ctx.arc(cx + Math.cos(a) * r, cy + Math.sin(a) * r, i % 2 === 0 ? 2.4 : 1.5, 0, Math.PI * 2)
                ctx.fill()
            }
        } else if (mark === "glyphs") {
            // Короткие штрихи разметки: то, чем формация держит землю.
            ctx.lineWidth = 1.1
            for (var k = 0; k < 16; ++k) {
                var g = Math.PI * 2 * k / 16
                var length = k % 4 === 0 ? 7 : 4
                ctx.beginPath()
                ctx.moveTo(cx + Math.cos(g) * (radius + 1), cy + Math.sin(g) * (radius + 1))
                ctx.lineTo(cx + Math.cos(g) * (radius + 1 + length), cy + Math.sin(g) * (radius + 1 + length))
                ctx.stroke()
            }
        } else if (mark === "broken") {
            // Инь ничего не добавляет — она забирает: обод оборван, и в разрыв
            // уходит тонкая нить вниз.
            ctx.globalAlpha = 0.5
            ctx.beginPath()
            ctx.moveTo(cx, cy + radius * 0.72)
            ctx.lineTo(cx, cy + radius * 1.25)
            ctx.stroke()
            ctx.globalAlpha = 1
        }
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
