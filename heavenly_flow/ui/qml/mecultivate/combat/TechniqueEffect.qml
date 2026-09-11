import QtQuick

// Static shapes are cached textures. Only transforms/opacity animate each frame;
// lightning changes its small branch texture at four deliberate discharge beats.
Item {
    id: effect
    objectName: "techniqueEffect"
    property bool active: false
    property string kind: "sword"
    property real progress: 0
    property real fromX: 0
    property real toX: 0
    property real centreY: 0
    property real visualSize: 150
    property int direction: 1
    property real pace: 1
    property bool autoContact: false
    property int pulseIndex: 0
    property int projectileCastMs: 520
    property int deliveredContacts: 0
    property int formationCastMs: 780
    property int formationHitMs: 260
    property var martialCastMs: ({binding: 520, mountain: 720, gate: 680,
                                  claw: 420, blood_dash: 460, blood_lash: 580, verdict: 760})
    property bool missed: false
    property bool contacted: false
    property var misses: ({})
    property real decayFrom: 0.66
    property int decayMs: 240
    property real nextContact: 0.66
    signal previewContact(string visual)
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"
    readonly property bool formation: kind === "triple_fist" || kind === "sword_fan"
    readonly property bool showcase: formation || kind === "bell"
    readonly property bool martial: martialCastMs[kind] !== undefined
    readonly property bool repeatable: kind === "lightning" || kind === "blood_lash"
    readonly property bool blood: ["claw", "blood_dash", "blood_lash", "verdict"].indexOf(kind) >= 0
    readonly property bool warm: kind === "fist" || kind === "binding" || kind === "mountain"
    readonly property int showcaseMs: kind === "bell" ? 1800 : 1600
    readonly property real flight: Math.pow(Math.max(0, Math.min(1, (progress - 0.12) / 0.54)), 1.35)
    readonly property real impact: Math.max(0, (progress - 0.66) / 0.34)
    readonly property real movingX: fromX + (toX - fromX) * flight
    readonly property color tint: blood ? "#ffa8aa" : (warm ? "#ffcd72" : "#b2fff1")
    readonly property string haloFile: blood ? "blood_halo.svg" : (warm ? "warm_halo.svg" : "halo.svg")
    readonly property int topology: Math.min(3, Math.floor(progress * 6))
    visible: active
    onTopologyChanged: lightning.requestPaint()
    onPulseIndexChanged: lightning.requestPaint()
    onProgressChanged: {
        if (!demonstration.running || !autoContact) return
        var first = kind === "bell" ? 0.64 : 0.4884
        var gap = kind === "bell" ? 0.14 : 0.13
        while (deliveredContacts < 3 && progress >= first + deliveredContacts * gap) {
            deliveredContacts++
            previewContact(kind === "triple_fist" ? "fist" : (kind === "bell" ? "bell_wave" : "sword"))
        }
    }

    NumberAnimation {
        id: launch
        target: effect; property: "progress"
        from: 0; to: effect.formation ? 0.4884 : (effect.kind === "bell" ? 0.64 : 0.66)
        duration: (effect.martial ? effect.martialCastMs[effect.kind] : effect.formation ? effect.formationCastMs : (effect.kind === "bell" ? 620
                   : (effect.kind === "lightning" ? 360 : effect.projectileCastMs))) / effect.pace
        onFinished: {
            if (effect.autoContact) effect.contact()
        }
    }
    NumberAnimation {
        id: decay
        target: effect; property: "progress"
        from: effect.decayFrom; to: 1
        duration: effect.decayMs / effect.pace
        onFinished: effect.active = false
    }
    NumberAnimation {
        id: demonstration
        target: effect; property: "progress"; from: 0; to: 1
        duration: effect.showcaseMs / effect.pace
        onFinished: effect.active = false
    }
    NumberAnimation {
        id: formationStep
        target: effect; property: "progress"; to: effect.nextContact
        duration: effect.formationHitMs / effect.pace
    }

    function play(visual, startX, endX, y, size, facing, speed, automatic) {
        cancel()
        kind = visual
        fromX = startX; toX = endX; centreY = y
        visualSize = Math.max(40, Math.min(230, size))
        direction = facing; pace = Math.max(0.25, speed)
        autoContact = automatic
        pulseIndex = 0
        deliveredContacts = 0
        missed = false; misses = ({}); contacted = false
        active = true
        lightning.requestPaint()
        if (showcase && automatic) demonstration.restart()
        else launch.restart()
    }
    function contact(hitIndex, outcome) {
        if (showcase && autoContact) return
        if (formation) {
            launch.stop(); formationStep.stop(); decay.stop()
            var at = Math.max(1, Math.min(3, Number(hitIndex) || 1))
            var missedHits = Object.assign({}, misses)
            missedHits[at - 1] = outcome === "dodge"
            misses = missedHits
            deliveredContacts = at
            progress = 0.4884 + (at - 1) * 0.13
            if (at < 3) {
                nextContact = progress + 0.13
                formationStep.restart()
            } else {
                decayFrom = progress; decayMs = 400
                decay.restart()
            }
            return
        }
        if (decay.running && !repeatable) return
        if (!active && !repeatable) return
        if (repeatable) {
            decay.stop()
            pulseIndex++
        }
        active = true
        launch.stop()
        missed = outcome === "dodge"
        contacted = true
        decayFrom = kind === "bell" ? 0.64 : 0.66
        decayMs = kind === "bell" ? 400 : (martial ? 320 : 240)
        progress = decayFrom
        if (autoContact) previewContact(kind)
        decay.restart()
    }
    function cancel() {
        launch.stop(); decay.stop(); demonstration.stop(); formationStep.stop()
        active = false; progress = 0
    }
    function seek(at) {
        launch.stop(); decay.stop(); demonstration.stop(); formationStep.stop()
        progress = Math.max(0, Math.min(1, at))
        active = progress < 1
        contacted = progress >= 0.66
        lightning.requestPaint()
    }

    Image {
        visible: !effect.showcase && !effect.martial
        width: effect.visualSize * 1.2; height: width
        x: effect.fromX - width / 2; y: effect.centreY - height / 2
        source: effect.artRoot + effect.haloFile
        opacity: effect.progress < 0.25 ? Math.sin(effect.progress / 0.25 * Math.PI) * 0.65 : 0
        scale: 0.35 + effect.progress * 2
    }

    SpiritProjectile {
        visible: effect.kind === "sword" || effect.kind === "fist"
        progress: effect.progress
        fromX: effect.fromX; toX: effect.toX
        fromY: effect.centreY; toY: effect.centreY
        size: effect.visualSize; direction: effect.direction
        fist: effect.kind === "fist"
    }
    SpiritFormation {
        objectName: "spiritFormation"
        visible: effect.formation
        progress: effect.formation ? effect.progress : 0
        kind: effect.kind
        fromX: effect.fromX; toX: effect.toX; centreY: effect.centreY
        visualSize: effect.visualSize; direction: effect.direction
        misses: effect.misses
        resolved: effect.autoContact ? 3 : effect.deliveredContacts
    }
    SpiritBell {
        visible: effect.kind === "bell"
        progress: effect.kind === "bell" ? effect.progress : 0
        fromX: effect.fromX; toX: effect.toX; centreY: effect.centreY
        visualSize: effect.visualSize; direction: effect.direction
        waveCount: effect.autoContact ? 3 : 1
    }

    CultivationEffect {
        visible: effect.martial
        kind: effect.kind; progress: effect.progress
        fromX: effect.fromX; toX: effect.toX; centreY: effect.centreY
        size: effect.visualSize; direction: effect.direction
        pulse: effect.pulseIndex; missed: effect.missed
    }

    Canvas {
        id: lightning
        objectName: "lightningTexture"
        property int paints: 0
        visible: effect.kind === "lightning" && effect.progress >= 0.18
        x: Math.min(effect.fromX, effect.toX) - 18
        y: effect.centreY - height / 2
        width: Math.abs(effect.toX - effect.fromX) + 36
        height: 180
        opacity: effect.progress < 0.66 ? (effect.topology % 2 === 0 ? 0.82 : 1) : 1 - effect.impact
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            if (!ctx || effect.kind !== "lightning") return
            paints++
            ctx.reset()
            var span = width - 36
            var points = []
            for (var i = 0; i <= 52; i++) {
                var t = i / 52
                var phase = effect.topology + effect.pulseIndex * 3
                var hash = Math.sin((i + phase * 7) * 127.1) * 43758.5453
                var jagged = (hash - Math.floor(hash)) * 2 - 1
                var wave = Math.sin(i * 0.73 + phase) * 14 + jagged * 15
                var px = effect.direction > 0 ? 18 + t * span : width - 18 - t * span
                points.push([px, height / 2 + Math.sin(t * Math.PI) * wave])
            }
            function strokePath(rows, thickness, colour) {
                ctx.beginPath()
                ctx.moveTo(rows[0][0], rows[0][1])
                for (var p = 1; p < rows.length; p++) ctx.lineTo(rows[p][0], rows[p][1])
                ctx.lineWidth = thickness; ctx.strokeStyle = colour
                ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.stroke()
            }
            strokePath(points, 17, "#18356ea8")
            strokePath(points, 9, "#386ba6f5")
            strokePath(points, 4.5, "#285677")
            strokePath(points, 3, "#87dfff")
            strokePath(points, 1.6, "#f1fcff")
            for (var b = 5; b < 51; b += 7) {
                var root = points[b]
                var sign = b % 2 === 0 ? -1 : 1
                var branch = [root,
                    [root[0] + effect.direction * 13, root[1] + sign * 19],
                    [root[0] + effect.direction * 6, root[1] + sign * 29],
                    [root[0] + effect.direction * 33, root[1] + sign * (40 + effect.topology * 3)]]
                strokePath(branch, 6, "#225cbeff")
                strokePath(branch, 2, "#366b8c")
                strokePath(branch, 1, "#bdeaff")
            }
        }
    }

    Item {
        visible: !effect.showcase && effect.contacted && !effect.missed && effect.progress >= 0.66
        x: effect.toX; y: effect.centreY
        opacity: 1 - effect.impact
        Image {
            width: effect.visualSize * (0.9 + effect.impact * 1.3); height: width
            x: -width / 2; y: -height / 2
            source: effect.artRoot + effect.haloFile
            opacity: Math.max(0, 1 - effect.impact * 1.8)
        }
        Rectangle {
            width: effect.visualSize * (0.12 + effect.impact * 0.78); height: width
            x: -width / 2; y: -height / 2
            color: "transparent"; radius: width / 2
            border.width: 1.5; border.color: effect.tint
            opacity: 0.72 * (1 - effect.impact)
        }
        Repeater {
            model: 2
            Rectangle {
                required property int index
                width: effect.visualSize * (0.22 + effect.impact * (0.8 + index * 0.2))
                height: width * (index === 0 ? 0.46 : 0.72)
                x: -width / 2; y: -height / 2
                radius: width / 2
                rotation: index === 0 ? 28 : -38
                color: "transparent"
                border.color: effect.tint; border.width: 1
                opacity: (1 - effect.impact) * 0.28
            }
        }
        Repeater {
            model: 7
            Rectangle {
                required property int index
                readonly property real angle: index * 2.399
                readonly property real radiusNow: effect.visualSize * (0.08 + effect.impact * (0.30 + index * 0.035))
                x: Math.cos(angle) * radiusNow; y: Math.sin(angle) * radiusNow
                width: 3 + (1 - effect.impact) * 12; height: 2
                radius: 1; rotation: angle * 180 / Math.PI
                color: effect.tint
            }
        }
    }
}
