import QtQuick

// Полоса боя. Рисует то же самое, что страница показа, и по тем же данным:
// позы, ключевые кадры и длительности приходят из combat_lab/duel/replay.py.
// Векторные позы остаются запасным вариантом; отдельные техники могут
// использовать подготовленные покадровые эффекты поверх арены.
Canvas {
    id: arena

    property var art: ({})            // раскадровка из replay.as_dict()
    property var fight: ({})          // запись боя
    property var anim: ({})           // текущая анимация каждой стороны
    property var shownLeft: ({})
    property var shownRight: ({})
    property var leftInfo: ({})
    property var rightInfo: ({})
    property real leftGuard: 0
    property real rightGuard: 0
    property real leftBaseGuard: 0
    property real rightBaseGuard: 0
    property bool previewActive: false
    property real previewLeftShield: 0
    property real previewRightShield: 0
    readonly property real leftShieldPoints: previewActive ? previewLeftShield : Math.max(0, leftGuard - leftBaseGuard)
    readonly property real rightShieldPoints: previewActive ? previewRightShield : Math.max(0, rightGuard - rightBaseGuard)
    property var effects: []
    property real shakeAmount: 0
    property string finishText: ""
    property bool usePrototypeSprites: true
    property bool useHybridFighters: false
    property bool useModularFighters: false
    property real fighterScale: 0.50
    property real fighterDistance: 1.35
    property string backgroundKind: "courtyard"
    readonly property var scene: {
        var rows = arena.art.backgrounds || []
        for (var i = 0; i < rows.length; i++) {
            if (rows[i].id === arena.backgroundKind) return rows[i]
        }
        return ({file: "mountain_courtyard_v1.png", dark: false})
    }
    property real pace: 1
    property string lastTechniqueMove: ""
    property string lastTechniqueActor: ""
    property string effectActor: "left"
    signal previewContact(string kind)
    property int leftHead: 0
    property int leftTorso: 0
    property int leftLegs: 0
    property int rightHead: 2
    property int rightTorso: 2
    property int rightLegs: 2
    property string rightOpponentKind: "shadow"
    property real headPartScale: 0.94
    property real headPartYOffset: 1.5
    property real torsoPartScale: 1.04
    property real armPartScale: 1.08
    property real legPartScale: 1.05
    property real partOverlap: 2.5
    property real animationClock: 0
    property real lastWallTick: 0
    property real hitStopUntil: 0
    property real impactFlash: 0
    property string leftVisualPose: "idle"
    property string rightVisualPose: "idle"
    property real leftVisualOffset: 0
    property real rightVisualOffset: 0
    property bool leftVisualAttacking: false
    property bool rightVisualAttacking: false
    property bool clockRunning: false
    property bool overlayWasActive: false
    property bool surfaceWasActive: false
    property real lastOverlayPaintClock: -1000
    property real lastSurfacePaintClock: -1000

    readonly property var geo: arena.art.geometry || ({})
    readonly property var ink: arena.art.colours || ({})
    readonly property real ground: Math.min(height - 118,
                                            height * (backgroundKind === "paper" ? 0.68 : 0.78))
    readonly property real spriteSize: Math.min(430, Math.max(310, height * 0.82))
                                       * Math.max(0.05, Math.min(1.15, arena.fighterScale))
    readonly property real centreGap: Math.min(Math.max(24, width - spriteSize * 0.95 - 56),
                                      arena.spriteSize * Math.max(0.45, Math.min(4.0, arena.fighterDistance)))
    onBackgroundKindChanged: requestPaint()
    onFighterDistanceChanged: requestPaint()
    onFighterScaleChanged: requestPaint()
    onCentreGapChanged: syncTechniqueGeometry()
    onGroundChanged: syncTechniqueGeometry()
    onSpriteSizeChanged: syncTechniqueGeometry()
    onWidthChanged: syncTechniqueGeometry()

    function syncTechniqueGeometry() {
        if (!technique || !technique.active) return
        var dir = arena.effectActor === "left" ? 1 : -1
        var other = dir === 1 ? "right" : "left"
        technique.fromX = arena.placeOf(arena.effectActor) + dir * arena.spriteSize * 0.12
        technique.toX = arena.placeOf(other) - dir * arena.spriteSize * 0.08
        technique.centreY = arena.chestY()
        technique.visualSize = Math.max(42, Math.min(230, arena.spriteSize * 0.72))
    }

    Image {
        z: -2
        anchors.fill: parent
        visible: arena.backgroundKind !== "paper"
        objectName: "arenaBackground"
        source: arena.scene.file ? "../../assets/combat/backgrounds/" + arena.scene.file : ""
        fillMode: Image.Stretch
        sourceSize.width: 1536
        sourceSize.height: 1024
    }

    Timer {
        interval: 16
        running: arena.clockRunning
        repeat: true
        onTriggered: {
            var wall = Date.now()
            if (arena.lastWallTick <= 0) {
                arena.lastWallTick = wall
            }
            var elapsed = Math.min(50, Math.max(0, wall - arena.lastWallTick))
            arena.lastWallTick = wall
            if (wall >= arena.hitStopUntil) {
                arena.animationClock += elapsed
            }
            arena.leftVisualPose = arena.spritePose("left")
            arena.rightVisualPose = arena.spritePose("right")
            arena.leftVisualOffset = arena.spriteOffset("left")
            arena.rightVisualOffset = arena.spriteOffset("right")
            arena.leftVisualAttacking = arena.isAttacking("left")
            arena.rightVisualAttacking = arena.isAttacking("right")
            arena.impactFlash *= 0.72

            var poseActive = arena.isAttacking("left")
                             || arena.isAttacking("right")
            var overlayActive = false
            var surfaceActive = false
            for (var index = 0; index < arena.effects.length; index++) {
                var effect = arena.effects[index]
                if (arena.animationClock - effect.born >= effect.life) continue
                if (effect.kind === "cast_visual"
                        || effect.kind === "technique_sign") {
                    overlayActive = true
                } else {
                    surfaceActive = true
                }
            }
            var vectorFighters = !arena.usePrototypeSprites
                                 && !arena.useHybridFighters
                                 && !arena.useModularFighters
            var shakeActive = arena.shakeAmount > 0.05
            var surfaceDue = arena.animationClock - arena.lastSurfacePaintClock >= 32
            var overlayDue = arena.animationClock - arena.lastOverlayPaintClock >= 32
            if (((surfaceActive || (vectorFighters && poseActive) || shakeActive)
                    && surfaceDue) || (!surfaceActive && arena.surfaceWasActive)) {
                arena.requestPaint()
                arena.lastSurfacePaintClock = arena.animationClock
            }
            if ((overlayActive && overlayDue)
                    || (!overlayActive && arena.overlayWasActive)) {
                techniqueOverlay.requestPaint()
                arena.lastOverlayPaintClock = arena.animationClock
            }
            arena.surfaceWasActive = surfaceActive
            arena.overlayWasActive = overlayActive
            if (!poseActive && !overlayActive && !surfaceActive
                    && arena.impactFlash <= 0.005 && !shakeActive) {
                arena.clockRunning = false
            }
        }
    }

    // ------------------------------------------------------------- состояние

    function resetFor(record) {
        arena.previewActive = false
        arena.previewLeftShield = 0
        arena.previewRightShield = 0
        arena.leftBaseGuard = record.left.baseGuard || 0
        arena.rightBaseGuard = record.right.baseGuard || 0
        arena.leftGuard = arena.leftBaseGuard
        arena.rightGuard = arena.rightBaseGuard
        arena.fight = record
        arena.anim = ({})
        arena.effects = []
        arena.shakeAmount = 0
        arena.finishText = ""
        arena.animationClock = 0
        arena.lastWallTick = Date.now()
        arena.hitStopUntil = 0
        arena.impactFlash = 0
        arena.leftVisualPose = "idle"
        arena.rightVisualPose = "idle"
        arena.leftVisualOffset = 0
        arena.rightVisualOffset = 0
        arena.leftVisualAttacking = false
        arena.rightVisualAttacking = false
        arena.clockRunning = false
        arena.overlayWasActive = false
        arena.surfaceWasActive = false
        arena.lastOverlayPaintClock = -1000
        arena.lastSurfacePaintClock = -1000
        technique.cancel()
        arena.lastTechniqueMove = ""
        arena.lastTechniqueActor = ""
        arena.shownLeft = ({hp: record.left.maxHp, breath: record.left.maxBreath,
                            resource: arena.leftInfo.startResource || 0, down: false})
        arena.shownRight = ({hp: record.right.maxHp, breath: record.right.maxBreath,
                             resource: arena.rightInfo.startResource || 0, down: false})
        arena.requestPaint()
    }

    function shownOf(side) {
        return side === "left" ? arena.shownLeft : arena.shownRight
    }

    function applyEvent(event) {
        if (arena.previewActive) {
            arena.previewActive = false
            arena.previewLeftShield = 0
            arena.previewRightShield = 0
            technique.cancel()
            arena.anim = ({})
        }
        if (!arena.clockRunning) {
            arena.lastWallTick = Date.now()
        }
        arena.clockRunning = true
        var left = Object.assign({}, arena.shownLeft)
        var right = Object.assign({}, arena.shownRight)
        left.hp = event.leftHp; right.hp = event.rightHp
        left.breath = event.leftBreath; right.breath = event.rightBreath
        left.resource = event.leftResource; right.resource = event.rightResource
        left.defense = event.leftDefense || ""; right.defense = event.rightDefense || ""
        left.defenseCharges = event.leftDefenseCharges || 0; right.defenseCharges = event.rightDefenseCharges || 0
        left.bell = event.leftBell || 0; right.bell = event.rightBell || 0
        if (event.leftGuard !== undefined) arena.leftGuard = event.leftGuard
        if (event.rightGuard !== undefined) arena.rightGuard = event.rightGuard

        var actor = event.actor || ""
        var other = actor === "left" ? "right" : "left"
        var dir = actor === "left" ? 1 : -1
        var now = arena.animationClock
        // A new object notifies QML bindings (reaction labels and body lean).
        var poses = Object.assign({}, arena.anim)

        if ((event.type === "move_start" || event.type === "counter_start") && actor !== "") {
            var projectile = event.moveId === "iron_palm" || event.moveId === "jade_needle"
            var formation = event.moveId === "triple_fist" || event.moveId === "sword_fan"
            var martialMs = (arena.art.martialCastMs || ({}))[arena.compactVisual(event.moveId)] || 0
            poses[actor] = ({animation: event.animation || "strike",
                             started: now, span: (martialMs ? martialMs + 240 : formation ? 1600 : (projectile ? (arena.art.projectileCastMs || 520) + 100
                                                            : (arena.art.moveSpan || 620))) / arena.pace})
            arena.addMoveVisual(event.vfx || "", event.moveId || "",
                                event.animation || "strike", actor,
                                event.tint || "#c8d5e8", event.type === "counter_start")
        }
        if (event.type === "hit" || event.type === "block" || event.type === "dodge") {
            if (arena.compactVisual(event.moveId || "") !== "") {
                if (arena.lastTechniqueMove === event.moveId && arena.lastTechniqueActor === actor) {
                    technique.contact(event.hitIndex || 1, event.type)
                }
            } else {
                if (event.type !== "dodge") arena.addEffect(event.animation || "strike", arena.contactX(dir),
                                                           arena.chestY(), dir, event.tint || "#c8d5e8")
            }
            arena.shakeAmount = Math.max(arena.shakeAmount, event.type === "dodge" ? 0 : (event.shake || 0.4) * 7.5)
            if (event.type !== "dodge") arena.impactFlash = Math.max(arena.impactFlash,
                                         0.015 + Math.min(1.2, event.shake || 0.4) * 0.025)
            // Несколько десятков миллисекунд неподвижного контакта дают удару вес.
            var stop = Math.round(42 + Math.min(1.2, event.shake || 0.4) * 26)
            if (event.type !== "dodge") arena.hitStopUntil = Math.max(arena.hitStopUntil, Date.now() + stop)
            var response = event.type === "block" ? "blockHit" : (event.type === "dodge" ? "dodgeHit" : "hurtFlash")
            poses[other] = ({animation: response, started: now,
                             span: (response === "hurtFlash" ? (arena.art.hurtSpan || 300) : 450) / arena.pace})
        }
        if (event.type === "move_end" && (event.moveId === "triple_fist" || event.moveId === "sword_fan")
                && event.resolved < 3) technique.cancel()
        if ((event.type === "guard" || event.type === "guard_break")
                && arena.compactVisual(event.moveId || "") === "") {
            arena.addEffect(event.type === "guard" ? "barrier" : "strike",
                            arena.placeOf(actor) + dir * 34, arena.chestY(), dir, "#8fa39b")
        }
        if (event.type === "burn") {
            arena.addEffect("burn", arena.placeOf(actor),
                            arena.ground - 62 * (arena.geo.scale || 1.55), 1, "#e2603f")
            arena.shakeAmount = Math.max(arena.shakeAmount, 2)
        }
        if (event.type === "recoil") {
            arena.addEffect("burn", arena.placeOf(actor),
                            arena.ground - 70 * (arena.geo.scale || 1.55), 1, "#a83a33")
        }
        if (event.type === "down" && actor !== "") {
            if (actor === "left") left.down = true
            else right.down = true
        }
        if (event.type === "finish") {
            arena.finishText = event.text || ""
        }
        arena.shownLeft = left
        arena.shownRight = right
        arena.anim = poses
        arena.requestPaint()
    }

    function addEffect(kind, x, y, dir, tint) {
        var rows = arena.effects
        rows.push({kind: kind, x: x, y: y, dir: dir, tint: tint,
                   born: arena.animationClock, life: 380,
                   size: Math.max(0.25, arena.fighterScale / 0.82)})
        arena.effects = rows
    }

    function addTechniqueSign(moveId, animation, actor, tint) {
        if (animation === "rest") return
        var body = ["palm", "root", "lock", "fall"]
        var qi = ["needle", "barrier", "wind", "gate"]
        var variant = body.indexOf(animation) >= 0 ? "body"
                    : (qi.indexOf(animation) >= 0 ? "qi" : "blood")
        var direction = actor === "left" ? 1 : -1
        var scale = Math.max(0.25, arena.fighterScale / 0.82)
        var rows = arena.effects
        rows.push({kind: "technique_sign", variant: variant, moveId: moveId,
                   x: arena.placeOf(actor) + direction * arena.centreGap * 0.48,
                   y: arena.chestY(), dir: direction, tint: tint,
                   born: arena.animationClock,
                   life: Math.max(520, arena.art.moveSpan || 520), size: scale})
        arena.effects = rows
    }

    function visualKind(moveId, animation) {
        if (moveId === "iron_palm") return "palm_wave"
        if (moveId === "jade_needle") return "sword"
        if (moveId === "five_step_wind") return "sword_volley"
        if (moveId === "still_barrier" || moveId === "stone_root") return "ward"
        if (moveId === "bone_lock") return "binding"
        if (moveId === "mountain_fall") return "mountain"
        if (moveId === "empty_gate") return "spirit_gate"
        if (moveId === "red_claw") return "blood_claw"
        if (moveId === "blood_lash") return "blood_lash"
        if (moveId === "crimson_verdict") return "blood_verdict"
        if (moveId === "boiling_step") return "blood_dash"
        if (animation === "needle" || animation === "wind") return "sword"
        if (animation === "barrier" || animation === "root") return "ward"
        return "palm_wave"
    }

    function addMoveVisual(vfx, moveId, animation, actor, tint, counter) {
        technique.cancel()
        if (animation === "rest") return
        var direction = actor === "left" ? 1 : -1
        var other = actor === "left" ? "right" : "left"
        var who = actor === "left" ? arena.fight.left : arena.fight.right
        var school = (who || ({})).schoolId || "body"
        var scale = Math.max(0.35, arena.fighterScale / 0.82)
        var kind = vfx === "" ? arena.visualKind(moveId, animation) : vfx
        var heavy = ["mountain", "spirit_gate", "blood_verdict"].indexOf(kind) >= 0
        // Автобой проигрывает решения последовательно. На экране также
        // остаётся одна главная техника: предыдущий каст не смешивается со
        // следующим, а короткие следы попаданий и жара могут догореть.
        var rows = []
        for (var effectIndex = 0; effectIndex < arena.effects.length; effectIndex++) {
            var existing = arena.effects[effectIndex]
            if (existing.kind !== "cast_visual"
                    && existing.kind !== "technique_sign") {
                rows.push(existing)
            }
        }
        arena.effects = rows
        var compact = arena.compactVisual(moveId)
        if (compact === "shield" || moveId === "block" || moveId === "dodge"
                || (moveId === "spirit_bell" && !counter)) return
        if (compact !== "") {
            arena.effectActor = actor
            arena.lastTechniqueMove = moveId
            arena.lastTechniqueActor = actor
            technique.play(compact,
                arena.placeOf(actor) + direction * arena.spriteSize * 0.12,
                arena.placeOf(other) - direction * arena.spriteSize * 0.08,
                arena.chestY(), Math.max(42, arena.spriteSize * 0.72), direction,
                arena.pace, false
            )
            return
        }
        rows.push({kind: "cast_visual", visual: kind, moveId: moveId,
                   fromX: arena.placeOf(actor) + direction * arena.spriteSize * 0.16,
                   toX: arena.placeOf(other) - direction * arena.spriteSize * 0.12,
                   y: arena.chestY(), ground: arena.ground,
                   dir: direction, tint: arena.schoolCore(school), school: school,
                   born: arena.animationClock,
                   life: heavy ? 620 : 520, size: scale})
        arena.effects = rows
    }

    function compactVisual(moveId) {
        return (arena.art.techniqueVisuals || ({}))[moveId] || ""
    }

    function previewTechnique(kind, side) {
        var choices = arena.art.vfxPreviews || []
        if (!choices.some(function(row) { return row.kind === kind })) return
        var dir = side === "right" ? -1 : 1
        arena.effectActor = side
        var target = side === "right" ? "left" : "right"
        arena.beginPreview()
        arena.anim = ({})
        arena.effects = []
        arena.finishText = ""
        arena.hitStopUntil = 0
        arena.lastWallTick = Date.now()
        var formation = kind === "triple_fist" || kind === "sword_fan"
        var pose = ({fist: "palm", shield: "barrier", bell: "barrier", binding: "lock",
                     mountain: "fall", gate: "gate", claw: "claw", blood_dash: "dash",
                     blood_lash: "lash", verdict: "verdict"})[kind] || "needle"
        var castMs = (arena.art.martialCastMs || ({}))[kind] || 520
        arena.anim[side] = ({animation: pose, started: arena.animationClock,
                            span: (formation || kind === "bell" ? 1400 : castMs + 240) / arena.pace})
        arena.clockRunning = true
        if (kind === "shield") {
            technique.cancel()
            arena.adjustPreviewShield(side, 14)
        } else {
            technique.play(kind, arena.placeOf(side) + dir * arena.spriteSize * 0.12,
                           arena.placeOf(target) - dir * arena.spriteSize * 0.08,
                           arena.chestY(), Math.max(42, arena.spriteSize * 0.72), dir, arena.pace, true)
        }
        arena.requestPaint()
        techniqueOverlay.requestPaint()
    }

    function beginPreview() {
        if (arena.previewActive) return
        arena.previewLeftShield = arena.leftShieldPoints
        arena.previewRightShield = arena.rightShieldPoints
        arena.previewActive = true
    }

    function adjustPreviewShield(side, delta) {
        arena.beginPreview()
        if (side === "left") arena.previewLeftShield = Math.max(0, arena.previewLeftShield + delta)
        else arena.previewRightShield = Math.max(0, arena.previewRightShield + delta)
    }

    function clearPreviewShield() {
        arena.beginPreview()
        arena.previewLeftShield = 0
        arena.previewRightShield = 0
    }

    // ---------------------------------------------------------------- позы

    function placeOf(side) {
        return arena.width / 2 + (side === "left" ? -1 : 1) * arena.centreGap / 2
    }

    function spriteTop(side, kind) {
        // У цельных листов разные нижние точки кадра. В лежачей позе ноги
        // больше не задают край изображения, поэтому прежние 91% поднимали
        // тело над землёй. Коэффициенты взяты из alpha-границ самих атласов.
        var anchor = kind === "beast" ? 0.86 : 0.91
        if (kind === "stranger") anchor = rightOpponent.groundFraction
        if (kind !== "stranger" && arena.shownOf(side).down === true && !arena.previewActive) {
            anchor = kind === "beast" ? 0.80 : 0.85
        }
        return arena.ground - arena.spriteSize * anchor
               + Math.cos(arena.animationClock / 23) * arena.shakeAmount * 0.45
    }

    function chestY() {
        if (arena.usePrototypeSprites || arena.useHybridFighters
                || arena.useModularFighters) {
            return arena.ground - arena.spriteSize * 0.57
        }
        return arena.ground - 92 * (arena.geo.scale || 1.55)
    }

    function contactX(dir) {
        var scale = Math.max(0.20, arena.fighterScale / 0.82)
        return (arena.placeOf("left") + arena.placeOf("right")) / 2 + dir * 12 * scale
    }

    function easeOut(t) { return 1 - Math.pow(1 - t, 3) }

    function blendPose(first, second, t) {
        var out = {}
        var base = arena.art.idle
        for (var key in base) {
            out[key] = first[key] + (second[key] - first[key]) * t
        }
        return out
    }

    function framesFor(animation, t) {
        var table = arena.art.frames
        var rows = table[animation] !== undefined ? table[animation] : table["strike"]
        for (var i = 0; i < rows.length - 1; i++) {
            var startAt = rows[i][0]
            var endAt = rows[i + 1][0]
            if (t <= endAt || i === rows.length - 2) {
                var span = Math.max(0.0001, endAt - startAt)
                var local = Math.min(1, Math.max(0, (t - startAt) / span))
                return arena.blendPose(arena.art.poses[rows[i][1]],
                                       arena.art.poses[rows[i + 1][1]],
                                       arena.easeOut(local))
            }
        }
        return arena.art.poses["idle"]
    }

    function currentPose(side) {
        if (arena.shownOf(side).down === true && !arena.previewActive) {
            return arena.art.poses["down"]
        }
        var row = arena.anim[side]
        if (row === undefined || row === null) {
            var wave = (Math.sin(arena.animationClock / 430
                                 + (side === "left" ? 0 : 2.2)) + 1) * 0.08
            return arena.blendPose(arena.art.poses["idle"], arena.art.poses["breathe"], wave)
        }
        var t = arena.progressOf(row)
        if (t >= 1) {
            var breathWave = (Math.sin(arena.animationClock / 430
                                       + (side === "left" ? 0 : 2.2)) + 1) * 0.08
            return arena.blendPose(arena.art.poses["idle"], arena.art.poses["breathe"], breathWave)
        }
        if (row.animation === "hurtFlash") {
            return arena.blendPose(arena.art.poses["hurt"], arena.art.poses["idle"],
                                   arena.easeOut(t))
        }
        if (row.animation === "blockHit" || row.animation === "dodgeHit") {
            return arena.blendPose(arena.art.poses[row.animation === "blockHit" ? "barrier" : "hurt"],
                                   arena.art.poses["idle"], arena.easeOut(t))
        }
        return arena.framesFor(row.animation, t)
    }

    function progressOf(row) {
        return Math.max(0, (arena.animationClock - row.started) / Math.max(1, row.span))
    }

    function palmFrame(t) {
        if (t < 0.13) return "palm_0"
        if (t < 0.27) return "palm_1"
        if (t < 0.42) return "palm_2"
        if (t < 0.57) return "palm_3"
        if (t < 0.76) return "palm_4"
        if (t < 0.92) return "palm_5"
        return "idle"
    }

    function previousPalmFrame(pose) {
        if (pose.indexOf("palm_") !== 0) return "idle"
        var at = Math.max(0, Number(pose.substring(5)) - 1)
        return "palm_" + at
    }

    // Общие позы задают замах; характер приёма передаёт отдельная форма VFX.
    function spritePose(side) {
        if (arena.shownOf(side).down === true && !arena.previewActive) {
            return "down"
        }
        var row = arena.anim[side]
        if (row === undefined || row === null) {
            return "idle"
        }
        var t = arena.progressOf(row)
        if (row.animation === "blockHit" || row.animation === "dodgeHit") return t < 0.7 ? "step" : "idle"
        if (row.animation === "block" || row.animation === "dodge") return t < 0.8 ? "step" : "idle"
        if (t >= 1) {
            return "idle"
        }
        if (row.animation === "hurtFlash") {
            return t < 0.72 ? "hurt" : "idle"
        }
        if (["root", "barrier", "rest"].indexOf(row.animation) >= 0) {
            return t < 0.28 ? "step" : "idle"
        }
        if (["fall", "gate", "verdict"].indexOf(row.animation) >= 0) {
            if (t < 0.27) return "step"
            return t < 0.82 ? "heavy" : "idle"
        }
        return arena.palmFrame(t)
    }

    function spriteOffset(side) {
        var row = arena.anim[side]
        if (row === undefined || row === null || (arena.shownOf(side).down === true && !arena.previewActive)) {
            return 0
        }
        var t = Math.min(1, arena.progressOf(row))
        var facing = side === "left" ? 1 : -1
        var scale = arena.fighterScale / 0.82
        if (row.animation === "blockHit") return -facing * 12 * scale * Math.sin(Math.PI * t)
        if (row.animation === "dodgeHit") return -facing * 65 * scale * Math.sin(Math.PI * t)
        if (row.animation === "block" || row.animation === "dodge") return -facing * 5 * scale * Math.sin(Math.PI * t)
        if (row.animation === "hurtFlash") {
            return -facing * 13 * scale * (1 - t)
        }
        if (["root", "barrier", "rest"].indexOf(row.animation) >= 0) {
            return 0
        }
        return facing * Math.sin(Math.PI * t) * 48 * scale
    }

    function defenseAmount(side) {
        var row = arena.anim[side]
        if (!row || (row.animation !== "blockHit" && row.animation !== "dodgeHit")) return 0
        return Math.max(0, 1 - arena.progressOf(row))
    }

    function defenseKind(side) { return (arena.anim[side] || {}).animation || "" }

    function defenseLean(side) {
        var weight = Math.sin(arena.defenseAmount(side) * Math.PI)
        return (side === "left" ? -1 : 1) * weight * (arena.defenseKind(side) === "dodgeHit" ? 9 : 5)
    }

    function isAttacking(side) {
        var row = arena.anim[side]
        return row !== undefined && row !== null
                && row.animation !== "hurtFlash"
                && arena.progressOf(row) < 1
    }

    function jointsOf(p, facing) {
        var rad = Math.PI / 180
        var reach = arena.geo.reach || 2.4
        var leg = arena.geo.leg || 52
        var hip = {x: p.slide * reach * facing, y: -leg + p.crouch}
        function up(o, deg, len) {
            return {x: o.x + Math.sin(deg * rad) * len * facing,
                    y: o.y - Math.cos(deg * rad) * len}
        }
        function down(o, deg, len) {
            return {x: o.x + Math.sin(deg * rad) * len * facing,
                    y: o.y + Math.cos(deg * rad) * len}
        }
        var chest = up(hip, p.lean, 40)
        var neck = up(chest, p.lean, 8)
        var head = up(neck, p.lean + p.head, 13)
        var shF = {x: chest.x + 4 * facing, y: chest.y + 2}
        var shB = {x: chest.x - 4 * facing, y: chest.y + 3}
        var elbowF = down(shF, p.shF, 22)
        var elbowB = down(shB, p.shB, 21)
        var kneeF = down(hip, p.hipF, 26)
        var kneeB = down(hip, p.hipB, 25)
        return {hip: hip, chest: chest, neck: neck, head: head, shF: shF, shB: shB,
                elbowF: elbowF, handF: down(elbowF, p.shF + p.elF, 21),
                elbowB: elbowB, handB: down(elbowB, p.shB + p.elB, 20),
                kneeF: kneeF, footF: down(kneeF, p.hipF + p.knF, 26),
                kneeB: kneeB, footB: down(kneeB, p.hipB + p.knB, 26)}
    }

    // ------------------------------------------------------------- рисование

    function seg(ctx, a, b, wide, colour) {
        ctx.strokeStyle = colour
        ctx.lineCap = "round"
        ctx.lineWidth = wide
        ctx.beginPath()
        ctx.moveTo(a.x, a.y)
        ctx.lineTo(b.x, b.y)
        ctx.stroke()
    }

    function drawFighter(ctx, originX, p, facing, tint, faded) {
        var j = arena.jointsOf(p, facing)
        var dark = arena.ink.ink || "#221f1b"
        var back = arena.ink.inkBack || "#514a41"
        ctx.save()
        ctx.translate(originX, arena.ground)
        ctx.scale(arena.geo.scale || 1.55, arena.geo.scale || 1.55)
        ctx.globalAlpha = faded ? 0.45 : 1

        // Задние конечности темнее, чтобы поза читалась даже при пересечении.
        arena.seg(ctx, j.shB, j.elbowB, 6, back)
        arena.seg(ctx, j.elbowB, j.handB, 5, back)
        arena.seg(ctx, j.hip, j.kneeB, 8, back)
        arena.seg(ctx, j.kneeB, j.footB, 6.5, back)

        // Корпус — силуэт, а не ещё одна палка.
        ctx.fillStyle = dark
        ctx.beginPath()
        ctx.moveTo(j.chest.x - 9, j.chest.y + 1)
        ctx.lineTo(j.chest.x + 9, j.chest.y + 1)
        ctx.lineTo(j.hip.x + 8, j.hip.y + 3)
        ctx.lineTo(j.hip.x - 8, j.hip.y + 3)
        ctx.closePath()
        ctx.fill()
        arena.seg(ctx, j.chest, j.neck, 7, dark)

        arena.seg(ctx, j.hip, j.kneeF, 9, dark)
        arena.seg(ctx, j.kneeF, j.footF, 7, dark)
        arena.seg(ctx, j.shF, j.elbowF, 7, dark)
        arena.seg(ctx, j.elbowF, j.handF, 6, dark)

        // Светлое лицо и пояс направления дают фигуре объём и принадлежность.
        ctx.fillStyle = arena.ink.paperTop || "#f7f2e8"
        ctx.strokeStyle = dark
        ctx.lineWidth = 3
        ctx.beginPath()
        ctx.arc(j.head.x, j.head.y, 10, 0, Math.PI * 2)
        ctx.fill()
        ctx.stroke()
        ctx.fillStyle = dark
        ctx.beginPath()
        ctx.arc(j.head.x + 4 * facing, j.head.y - 1, 1.4, 0, Math.PI * 2)
        ctx.fill()
        ctx.strokeStyle = tint
        ctx.lineWidth = 5
        ctx.beginPath()
        ctx.moveTo(j.hip.x - 8, j.hip.y - 3)
        ctx.lineTo(j.hip.x + 8, j.hip.y - 3)
        ctx.stroke()
        ctx.fillStyle = tint
        ctx.beginPath()
        ctx.arc(j.handF.x, j.handF.y, 3, 0, Math.PI * 2)
        ctx.fill()
        ctx.restore()
    }

    function drawTechniqueSign(ctx, fx, t) {
        var reveal = Math.min(1, t / 0.34)
        var vanish = Math.min(1, (1 - t) / 0.22)
        var alpha = Math.max(0, Math.min(reveal, vanish))
        var travelAt = Math.max(0, (t - 0.30) / 0.70)
        var travel = arena.centreGap * 0.27 * travelAt * travelAt
        var radius = 36 * (fx.size || 1) * (0.68 + 0.32 * reveal)
        var pulse = 1 + Math.sin(t * Math.PI * 5) * 0.035

        ctx.save()
        ctx.translate(fx.x + fx.dir * travel, fx.y)
        ctx.rotate(fx.dir * (t - 0.2) * 0.42)
        ctx.scale(pulse, pulse)
        ctx.globalAlpha = alpha * 0.86
        ctx.strokeStyle = fx.tint
        ctx.fillStyle = fx.tint
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        ctx.lineWidth = Math.max(1.2, radius * 0.075)

        // Общая незамкнутая окружность воспринимается как создаваемая печать,
        // а не как готовая иконка интерфейса.
        ctx.beginPath()
        ctx.arc(0, 0, radius, -Math.PI * 0.92,
                -Math.PI * 0.92 + Math.PI * 1.84 * reveal)
        ctx.stroke()

        if (fx.variant === "qi") {
            ctx.beginPath()
            ctx.arc(-radius * 0.18, 0, radius * 0.46,
                    -Math.PI * 0.65, Math.PI * 0.66)
            ctx.arc(radius * 0.18, 0, radius * 0.46,
                    Math.PI * 0.35, Math.PI * 1.66)
            ctx.stroke()
            for (var qiMark = 0; qiMark < 8; qiMark++) {
                var qa = qiMark * Math.PI / 4 + t * 0.9
                ctx.beginPath()
                ctx.moveTo(Math.cos(qa) * radius * 1.12,
                           Math.sin(qa) * radius * 1.12)
                ctx.lineTo(Math.cos(qa) * radius * 1.34,
                           Math.sin(qa) * radius * 1.34)
                ctx.stroke()
            }
        } else if (fx.variant === "blood") {
            ctx.beginPath()
            ctx.moveTo(0, -radius * 0.78)
            ctx.lineTo(radius * 0.70, radius * 0.48)
            ctx.lineTo(-radius * 0.70, radius * 0.48)
            ctx.closePath()
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(-radius * 0.52, -radius * 0.15)
            ctx.quadraticCurveTo(0, radius * 0.06, radius * 0.48, -radius * 0.28)
            ctx.moveTo(-radius * 0.28, radius * 0.48)
            ctx.quadraticCurveTo(0, radius * 0.10, radius * 0.29, radius * 0.47)
            ctx.stroke()
        } else {
            ctx.save()
            ctx.rotate(Math.PI / 4)
            ctx.strokeRect(-radius * 0.50, -radius * 0.50, radius, radius)
            ctx.restore()
            for (var bodyMark = -1; bodyMark <= 1; bodyMark++) {
                var y = bodyMark * radius * 0.28
                ctx.beginPath()
                ctx.moveTo(-radius * 0.48, y)
                ctx.lineTo(-radius * 0.10, y)
                ctx.moveTo(radius * 0.10, y)
                ctx.lineTo(radius * 0.48, y)
                ctx.stroke()
            }
        }

        // Две точки на орбите дают печати явное движение даже в маленьком
        // масштабе, где внутренние штрихи почти не видны.
        for (var dot = 0; dot < 2; dot++) {
            var angle = t * Math.PI * 3 + dot * Math.PI
            ctx.beginPath()
            ctx.arc(Math.cos(angle) * radius * 1.28,
                    Math.sin(angle) * radius * 1.28,
                    Math.max(1.4, radius * 0.075), 0, Math.PI * 2)
            ctx.fill()
        }
        ctx.restore()
    }

    function clamp01(value) {
        return Math.max(0, Math.min(1, value))
    }

    function schoolCore(school) {
        var tints = arena.art.tint || ({})
        return tints[school] || "#a8732e"
    }

    function schoolInk(school) {
        if (school === "qi") return "#174f4d"
        if (school === "blood") return "#68262c"
        return "#60451f"
    }

    function castEase(value) {
        var point = arena.clamp01(value)
        return point * point * (3 - 2 * point)
    }

    function drawSwordGlyph(ctx, x, y, angle, size, alpha, tint, ink) {
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(angle)
        ctx.globalAlpha = alpha
        ctx.strokeStyle = ink
        ctx.fillStyle = ink
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        ctx.lineWidth = Math.max(1.8, 3.1 * size)

        ctx.beginPath()
        ctx.moveTo(-27 * size, 0)
        ctx.lineTo(17 * size, -4.2 * size)
        ctx.lineTo(32 * size, 0)
        ctx.lineTo(17 * size, 4.2 * size)
        ctx.closePath()
        ctx.globalAlpha = alpha * 0.82
        ctx.fill()
        ctx.globalAlpha = alpha
        ctx.stroke()
        ctx.beginPath()
        ctx.moveTo(-20 * size, -7 * size)
        ctx.lineTo(-20 * size, 7 * size)
        ctx.moveTo(-27 * size, 0)
        ctx.lineTo(-36 * size, 0)
        ctx.stroke()
        ctx.globalAlpha = alpha * 0.95
        ctx.strokeStyle = tint
        ctx.lineWidth = Math.max(0.9, 1.25 * size)
        ctx.beginPath()
        ctx.moveTo(-18 * size, -0.6 * size)
        ctx.lineTo(23 * size, -0.6 * size)
        ctx.stroke()
        ctx.restore()
    }

    function drawPalmGlyph(ctx, x, y, direction, size, alpha, tint, ink) {
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(direction, 1)
        ctx.globalAlpha = alpha
        ctx.strokeStyle = ink
        ctx.fillStyle = tint
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        ctx.lineWidth = Math.max(1.8, 3.5 * size)

        ctx.save()
        ctx.scale(1.0, 0.78)
        ctx.beginPath()
        ctx.arc(0, 0, 12 * size, 0, Math.PI * 2)
        ctx.globalAlpha = alpha * 0.24
        ctx.fill()
        ctx.globalAlpha = alpha
        ctx.stroke()
        ctx.restore()
        for (var finger = -2; finger <= 2; finger++) {
            var fy = finger * 5.0 * size
            var reach = (finger === 0 ? 25 : (Math.abs(finger) === 1 ? 22 : 18)) * size
            ctx.beginPath()
            ctx.moveTo(7 * size, fy * 0.62)
            ctx.quadraticCurveTo(reach * 0.58, fy * 1.15, reach, fy)
            ctx.stroke()
        }
        // Тонкая цветная кромка внутри тёмного контура остаётся заметной на
        // светлом фоне, но не превращает ладонь в неоновую пиктограмму.
        ctx.strokeStyle = tint
        ctx.lineWidth = Math.max(0.8, 1.2 * size)
        ctx.beginPath()
        ctx.arc(0, 0, 8.5 * size, -Math.PI * 0.72, Math.PI * 0.72)
        ctx.stroke()
        ctx.beginPath()
        ctx.moveTo(-9 * size, -7 * size)
        ctx.lineTo(-24 * size, -14 * size)
        ctx.moveTo(-9 * size, 7 * size)
        ctx.lineTo(-24 * size, 14 * size)
        ctx.stroke()
        ctx.restore()
    }

    function drawWardGlyph(ctx, x, y, radius, alpha, tint, ink, turn) {
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(turn)
        ctx.globalAlpha = alpha
        ctx.strokeStyle = ink
        ctx.fillStyle = tint
        ctx.lineWidth = Math.max(1.8, radius * 0.075)
        ctx.lineCap = "round"
        ctx.beginPath()
        ctx.arc(0, 0, radius, -Math.PI * 0.92, Math.PI * 0.82)
        ctx.stroke()
        ctx.beginPath()
        ctx.arc(0, 0, radius * 0.66, Math.PI * 0.08, Math.PI * 1.78)
        ctx.stroke()
        for (var mark = 0; mark < 6; mark++) {
            var angle = mark * Math.PI / 3
            ctx.beginPath()
            ctx.moveTo(Math.cos(angle) * radius * 0.78,
                       Math.sin(angle) * radius * 0.78)
            ctx.lineTo(Math.cos(angle) * radius * 1.08,
                       Math.sin(angle) * radius * 1.08)
            ctx.stroke()
        }
        ctx.globalAlpha = alpha * 0.9
        ctx.strokeStyle = tint
        ctx.lineWidth = Math.max(0.8, radius * 0.022)
        ctx.beginPath()
        ctx.arc(0, 0, radius * 0.83, -Math.PI * 0.55, Math.PI * 0.92)
        ctx.stroke()
        ctx.restore()
    }

    function drawCastVisual(ctx, fx, t) {
        var scale = fx.size || 1
        var reveal = arena.castEase(t / 0.22)
        var vanish = arena.castEase((1 - t) / 0.18)
        var alpha = Math.min(reveal, vanish)
        var release = arena.castEase((t - 0.20) / 0.58)
        var travelX = fx.fromX + (fx.toX - fx.fromX) * release
        var direction = fx.dir
        var school = fx.school || "body"
        var tint = arena.schoolCore(school)
        var ink = arena.schoolInk(school)

        if (fx.visual === "sword" || fx.visual === "sword_volley") {
            // Три отчётливых клинка читаются лучше пяти светлых полос.
            var count = fx.visual === "sword_volley" ? 3 : 1
            for (var sword = 0; sword < count; sword++) {
                var centre = (count - 1) / 2
                var delay = sword * 0.055
                var local = arena.castEase((t - 0.16 - delay) / 0.58)
                var sx = fx.fromX + (fx.toX - fx.fromX) * local
                var arc = (sword - centre) * 24 * scale
                var sy = fx.y + arc - Math.sin(local * Math.PI) * (18 + Math.abs(arc) * 0.22)
                var tail = (24 + local * 12) * scale
                for (var swordPass = 0; swordPass < 2; swordPass++) {
                    ctx.save()
                    ctx.globalAlpha = alpha * (swordPass === 0 ? 0.54 : 0.90)
                    ctx.strokeStyle = swordPass === 0 ? ink : tint
                    ctx.lineWidth = Math.max(1, (swordPass === 0 ? 4.4 : 1.25) * scale)
                    ctx.lineCap = "round"
                    ctx.beginPath()
                    ctx.moveTo(sx - direction * tail, sy + 5 * scale)
                    ctx.quadraticCurveTo(sx - direction * tail * 0.42,
                                         sy - 8 * scale,
                                         sx - direction * 14 * scale, sy)
                    ctx.stroke()
                    ctx.restore()
                }
                var tilt = (sword - centre) * 0.035
                arena.drawSwordGlyph(ctx, sx, sy,
                                     (direction > 0 ? 0 : Math.PI) + tilt,
                                     scale * (0.94 + sword * 0.035), alpha, tint, ink)
            }
            return
        }

        if (fx.visual === "palm_wave") {
            var palmScale = scale * (0.72 + release * 0.52)
            ctx.save()
            ctx.translate(travelX - direction * 9 * scale, fx.y)
            ctx.scale(direction, 1)
            ctx.lineCap = "round"
            for (var palmArc = 0; palmArc < 2; palmArc++) {
                ctx.globalAlpha = alpha * (palmArc === 0 ? 0.55 : 0.82)
                ctx.strokeStyle = palmArc === 0 ? ink : tint
                ctx.lineWidth = Math.max(1, (palmArc === 0 ? 4.6 : 1.25) * scale)
                ctx.beginPath()
                ctx.arc(-8 * scale, 0, (19 + release * 13) * scale,
                        -Math.PI * 0.52, Math.PI * 0.52)
                ctx.stroke()
            }
            ctx.restore()
            arena.drawPalmGlyph(ctx, travelX, fx.y, direction, palmScale,
                                alpha * 0.92, tint, ink)
            return
        }

        if (fx.visual === "ward") {
            var wardX = fx.fromX - direction * 12 * scale
            var wardRadius = (18 + reveal * 30) * scale
            arena.drawWardGlyph(ctx, wardX, fx.y, wardRadius,
                                alpha * 0.88, tint, ink, t * direction * 0.38)
            return
        }

        if (fx.visual === "binding") {
            ctx.save()
            ctx.translate(fx.toX, fx.y)
            for (var loop = 0; loop < 2; loop++) {
                var radiusX = (22 + loop * 8) * scale * reveal
                var radiusY = (10 + loop * 5) * scale
                for (var bindPass = 0; bindPass < 2; bindPass++) {
                    ctx.save()
                    ctx.globalAlpha = alpha * (bindPass === 0 ? 0.72 : 0.96)
                    ctx.strokeStyle = bindPass === 0 ? ink : tint
                    ctx.lineWidth = Math.max(1, (bindPass === 0 ? 4.5 : 1.25) * scale)
                    ctx.scale(1, radiusY / Math.max(1, radiusX))
                    ctx.beginPath()
                    ctx.arc(0, (loop - 0.5) * 18 * scale * radiusX / radiusY,
                            radiusX, 0, Math.PI * (1.35 + reveal * 0.65))
                    ctx.stroke()
                    ctx.restore()
                }
            }
            ctx.restore()
            return
        }

        if (fx.visual === "mountain") {
            var drop = arena.castEase((t - 0.18) / 0.54)
            var rockY = fx.y - (145 - 125 * drop) * scale
            ctx.save()
            ctx.translate(fx.toX, rockY)
            ctx.globalAlpha = alpha * 0.92
            ctx.strokeStyle = ink
            ctx.fillStyle = ink
            ctx.lineWidth = Math.max(1.8, 3.8 * scale)
            ctx.beginPath()
            ctx.moveTo(-34 * scale, 18 * scale)
            ctx.lineTo(-16 * scale, -21 * scale)
            ctx.lineTo(2 * scale, -7 * scale)
            ctx.lineTo(17 * scale, -28 * scale)
            ctx.lineTo(36 * scale, 18 * scale)
            ctx.closePath()
            ctx.globalAlpha = alpha * 0.48
            ctx.fill()
            ctx.globalAlpha = alpha
            ctx.stroke()
            ctx.strokeStyle = tint
            ctx.lineWidth = Math.max(0.9, 1.2 * scale)
            ctx.beginPath()
            ctx.moveTo(-24 * scale, 9 * scale)
            ctx.lineTo(-10 * scale, -10 * scale)
            ctx.lineTo(1 * scale, 1 * scale)
            ctx.lineTo(14 * scale, -13 * scale)
            ctx.stroke()
            ctx.restore()
            return
        }

        if (fx.visual === "spirit_gate") {
            var gateRadius = (12 + reveal * 55) * scale
            arena.drawWardGlyph(ctx, fx.toX, fx.y, gateRadius,
                                alpha * 0.94, tint, ink, -t * direction * 0.26)
            ctx.save()
            ctx.globalAlpha = alpha * (0.06 + release * 0.13)
            ctx.fillStyle = ink
            ctx.fillRect(fx.toX - gateRadius * 0.62, fx.y - gateRadius,
                         gateRadius * 1.24, gateRadius * 2)
            ctx.restore()
            return
        }

        if (fx.visual === "blood_dash") {
            ctx.save()
            ctx.lineCap = "round"
            for (var dashPass = 0; dashPass < 2; dashPass++) {
                ctx.globalAlpha = alpha * (dashPass === 0 ? 0.56 : 0.92)
                ctx.strokeStyle = dashPass === 0 ? ink : tint
                ctx.lineWidth = Math.max(1, (dashPass === 0 ? 6 : 1.5) * scale)
                ctx.beginPath()
                ctx.moveTo(fx.fromX - direction * 20 * scale, fx.y + 8 * scale)
                ctx.bezierCurveTo((fx.fromX + travelX) / 2, fx.y - 18 * scale,
                                  travelX - direction * 18 * scale,
                                  fx.y + 5 * scale, travelX, fx.y)
                ctx.stroke()
            }
            ctx.restore()
            return
        }

        if (["blood_claw", "blood_lash", "blood_verdict"].indexOf(fx.visual) >= 0) {
            var strokes = fx.visual === "blood_lash" ? 1
                        : (fx.visual === "blood_verdict" ? 2 : 3)
            var reach = fx.visual === "blood_verdict" ? 78
                      : (fx.visual === "blood_lash" ? 70 : 46)
            ctx.save()
            ctx.translate(travelX, fx.y)
            ctx.scale(direction, 1)
            ctx.lineCap = "round"
            for (var bloodPass = 0; bloodPass < 2; bloodPass++) {
                ctx.globalAlpha = alpha * (bloodPass === 0 ? 0.64 : 0.96)
                ctx.strokeStyle = bloodPass === 0 ? ink : tint
                ctx.lineWidth = Math.max(1, (bloodPass === 0 ? 6.2 : 1.45) * scale)
                for (var slash = 0; slash < strokes; slash++) {
                    var offset = (slash - (strokes - 1) / 2) * 13 * scale
                    ctx.beginPath()
                    if (fx.visual === "blood_lash") {
                        ctx.moveTo(-reach * 0.62 * scale, -16 * scale)
                        ctx.bezierCurveTo(-reach * 0.18 * scale, 24 * scale,
                                        reach * 0.18 * scale, -26 * scale,
                                        reach * 0.58 * scale, 7 * scale)
                    } else if (fx.visual === "blood_verdict") {
                        ctx.moveTo((-reach * 0.42 + slash * 18) * scale,
                                   -reach * 0.52 * scale)
                        ctx.quadraticCurveTo(0, offset,
                                            (reach * 0.44 - slash * 7) * scale,
                                            reach * 0.46 * scale)
                    } else {
                        ctx.moveTo(-reach * 0.58 * scale, offset - 13 * scale)
                        ctx.quadraticCurveTo(0, offset + 8 * scale,
                                             reach * 0.54 * scale, offset - 3 * scale)
                    }
                    ctx.stroke()
                }
            }
            ctx.restore()
        }
    }

    function drawEffects(ctx, now) {
        var alive = []
        for (var n = 0; n < arena.effects.length; n++) {
            if (now - arena.effects[n].born < arena.effects[n].life) {
                alive.push(arena.effects[n])
            }
        }
        arena.effects = alive
        for (var k = 0; k < alive.length; k++) {
            var fx = alive[k]
            var t = (now - fx.born) / fx.life
            var fade = 1 - t
            var d = fx.dir
            var i = 0
            var s = fx.size || 1
            ctx.save()
            ctx.globalAlpha = fade
            ctx.strokeStyle = fx.tint
            ctx.fillStyle = fx.tint
            ctx.lineCap = "round"
            if (fx.kind === "technique_sign") {
                ctx.restore()
                continue
            } else if (["palm", "strike", "fall", "dash", "verdict"].indexOf(fx.kind) >= 0) {
                ctx.globalAlpha = fade * 0.24
                ctx.beginPath()
                ctx.arc(fx.x, fx.y, (12 + t * 24) * s, 0, Math.PI * 2)
                ctx.fill()
                ctx.globalAlpha = fade
                ctx.lineWidth = Math.max(1, (3 + 3 * fade) * s)
                ctx.beginPath()
                ctx.arc(fx.x, fx.y, (8 + t * 34) * s, 0, Math.PI * 2)
                ctx.stroke()
                for (i = 0; i < 6; i++) {
                    var a = -1.15 + i * 0.46
                    ctx.beginPath()
                    ctx.moveTo(fx.x + Math.cos(a) * 8 * s,
                               fx.y + Math.sin(a) * 8 * s)
                    ctx.lineTo(fx.x + Math.cos(a) * (25 + t * 34) * s,
                               fx.y + Math.sin(a) * (25 + t * 34) * s)
                    ctx.stroke()
                }
                // Две короткие линии продолжают направление самого удара.
                for (i = 0; i < 2; i++) {
                    ctx.globalAlpha = fade * (0.75 - i * 0.2)
                    ctx.beginPath()
                    ctx.moveTo(fx.x - d * (18 + i * 11) * s, fx.y - (8 + i * 8) * s)
                    ctx.lineTo(fx.x - d * (54 + i * 16) * s, fx.y - (8 + i * 8) * s)
                    ctx.stroke()
                }
            } else if (fx.kind === "claw") {
                ctx.lineWidth = 4 * fade + 1
                for (i = 0; i < 2; i++) {
                    ctx.beginPath()
                    ctx.moveTo(fx.x - d * 22, fx.y - 18 + i * 20)
                    ctx.lineTo(fx.x + d * (20 + t * 24), fx.y - 5 + i * 20)
                    ctx.stroke()
                }
            } else if (fx.kind === "needle") {
                ctx.lineWidth = 2.5
                ctx.beginPath()
                ctx.moveTo(fx.x - d * (15 + t * 55), fx.y)
                ctx.lineTo(fx.x + d * 28, fx.y)
                ctx.stroke()
                ctx.beginPath()
                ctx.arc(fx.x + d * 28, fx.y, 4 + t * 10, 0, Math.PI * 2)
                ctx.stroke()
            } else if (fx.kind === "gate") {
                ctx.lineWidth = 3 + 2 * fade
                ctx.beginPath()
                ctx.arc(fx.x, fx.y, 10 + t * 52, 0, Math.PI * 2)
                ctx.stroke()
            } else if (fx.kind === "barrier" || fx.kind === "root") {
                ctx.lineWidth = 3 + 2 * fade
                ctx.beginPath()
                ctx.arc(fx.x, fx.y, 38, -1.15 + (d > 0 ? 0 : Math.PI),
                        1.15 + (d > 0 ? 0 : Math.PI))
                ctx.stroke()
            } else if (fx.kind === "burn") {
                for (i = 0; i < 4; i++) {
                    var e = i * 1.5 + t * 3
                    ctx.globalAlpha = fade * 0.8
                    ctx.beginPath()
                    ctx.arc(fx.x + Math.sin(e) * 12, fx.y - t * 38 - i * 5,
                            2 + (1 - t) * 1.5, 0, Math.PI * 2)
                    ctx.fill()
				}
            }
            ctx.restore()
        }
    }

    PaintedFighter {
        z: 1.5
        visible: arena.useModularFighters && arena.leftVisualAttacking
        width: arena.spriteSize
        height: width
        x: arena.placeOf("left") - width / 2 + arena.leftVisualOffset
           - 10 * arena.fighterScale / 0.82
        y: arena.ground - height * 0.91
        poseData: arena.currentPose("left")
        geometry: arena.geo
        headStyle: arena.leftHead
        torsoStyle: arena.leftTorso
        legStyle: arena.leftLegs
        headScale: arena.headPartScale
        headYOffset: arena.headPartYOffset
        torsoScale: arena.torsoPartScale
        armScale: arena.armPartScale
        legScale: arena.legPartScale
        jointOverlap: arena.partOverlap
        faded: 0.13
        showMarker: false
        accent: leftModular.accent
    }

    PaintedFighter {
        z: 1.5
        visible: arena.rightOpponentKind === "fighter"
                 && arena.useModularFighters && arena.rightVisualAttacking
        width: arena.spriteSize
        height: width
        x: arena.placeOf("right") - width / 2 + arena.rightVisualOffset
           + 10 * arena.fighterScale / 0.82
        y: arena.ground - height * 0.91
        poseData: arena.currentPose("right")
        geometry: arena.geo
        headStyle: arena.rightHead
        torsoStyle: arena.rightTorso
        legStyle: arena.rightLegs
        headScale: arena.headPartScale
        headYOffset: arena.headPartYOffset
        torsoScale: arena.torsoPartScale
        armScale: arena.armPartScale
        legScale: arena.legPartScale
        jointOverlap: arena.partOverlap
        facingLeft: true
        faded: 0.13
        showMarker: false
        accent: rightModular.accent
    }

    PaintedFighter {
        id: leftModular
        objectName: "leftModularFighter"
        z: arena.leftVisualAttacking ? 2 : 1
        visible: arena.useModularFighters && arena.fight.left !== undefined
        width: arena.spriteSize
        height: width
        x: arena.placeOf("left") - width / 2 + arena.leftVisualOffset
           + Math.sin(arena.animationClock / 17) * arena.shakeAmount
        y: arena.ground - height * 0.91
           + Math.cos(arena.animationClock / 23) * arena.shakeAmount * 0.45
        poseData: arena.currentPose("left")
        geometry: arena.geo
        headStyle: arena.leftHead
        torsoStyle: arena.leftTorso
        legStyle: arena.leftLegs
        headScale: arena.headPartScale
        headYOffset: arena.headPartYOffset
        torsoScale: arena.torsoPartScale
        armScale: arena.armPartScale
        legScale: arena.legPartScale
        jointOverlap: arena.partOverlap
        faded: arena.shownLeft.down === true && !arena.previewActive ? 0.62 : 1.0
        accent: {
            var tints = arena.art.tint || ({})
            var who = arena.fight.left || ({})
            return tints[who.schoolId] || "#b9834a"
        }
    }

    PaintedFighter {
        id: rightModular
        objectName: "rightModularFighter"
        z: arena.rightVisualAttacking ? 2 : 1
        visible: arena.rightOpponentKind === "fighter"
                 && arena.useModularFighters && arena.fight.right !== undefined
        width: arena.spriteSize
        height: width
        x: arena.placeOf("right") - width / 2 + arena.rightVisualOffset
           + Math.sin(arena.animationClock / 17) * arena.shakeAmount
        y: arena.ground - height * 0.91
           + Math.cos(arena.animationClock / 23) * arena.shakeAmount * 0.45
        poseData: arena.currentPose("right")
        geometry: arena.geo
        headStyle: arena.rightHead
        torsoStyle: arena.rightTorso
        legStyle: arena.rightLegs
        headScale: arena.headPartScale
        headYOffset: arena.headPartYOffset
        torsoScale: arena.torsoPartScale
        armScale: arena.armPartScale
        legScale: arena.legPartScale
        jointOverlap: arena.partOverlap
        facingLeft: true
        faded: arena.shownRight.down === true && !arena.previewActive ? 0.62 : 1.0
        accent: {
            var tints = arena.art.tint || ({})
            var who = arena.fight.right || ({})
            return tints[who.schoolId] || "#4f8f86"
        }
    }

    SchoolAura {
        id: leftSchoolAura
        objectName: "leftSchoolAura"
        z: 0.6
        width: arena.spriteSize * 1.25; height: width
        x: arena.placeOf("left") + arena.leftVisualOffset * 0.35 - width / 2
        y: arena.ground - height * 0.91
        school: (arena.fight.left || ({})).schoolId || "body"
        phase: arena.animationClock
        performing: arena.leftVisualAttacking || arena.defenseAmount("left") > 0
        down: arena.fight.left === undefined || (arena.shownLeft.down === true && !arena.previewActive)
        darkScene: arena.scene.dark || false
    }

    SchoolAura {
        id: rightSchoolAura
        objectName: "rightSchoolAura"
        z: 0.6
        width: arena.spriteSize * (arena.rightOpponentKind === "beast" ? 1.48 : 1.25)
        height: width
        x: arena.placeOf("right") + arena.rightVisualOffset * 0.35 - width / 2
        y: arena.ground - height * (arena.rightOpponentKind === "beast" ? 0.72 : 0.91)
        school: (arena.fight.right || ({})).schoolId || "body"
        phase: arena.animationClock + 310
        performing: arena.rightVisualAttacking || arena.defenseAmount("right") > 0
        down: arena.fight.right === undefined || (arena.shownRight.down === true && !arena.previewActive)
        darkScene: arena.scene.dark || false
    }

    SpriteFighter {
        id: leftGhost
        z: 1.6
        visible: (arena.usePrototypeSprites || arena.useHybridFighters)
                 && arena.leftVisualAttacking
                 && arena.leftVisualPose.indexOf("palm_") === 0
        width: arena.spriteSize
        height: width
        x: arena.placeOf("left") - width / 2 + arena.leftVisualOffset
           - 12 * arena.fighterScale / 0.82
        y: arena.ground - height * 0.91
        pose: arena.previousPalmFrame(arena.leftVisualPose)
        hybrid: arena.useHybridFighters
        headStyle: arena.leftHead
        facingLeft: false
        faded: 0.16
        showMarker: false
        accent: leftSprite.accent
    }

    SpriteFighter {
        id: rightGhost
        z: 1.6
        visible: arena.rightOpponentKind === "fighter"
                 && (arena.usePrototypeSprites || arena.useHybridFighters)
                 && arena.rightVisualAttacking
                 && arena.rightVisualPose.indexOf("palm_") === 0
        width: arena.spriteSize
        height: width
        x: arena.placeOf("right") - width / 2 + arena.rightVisualOffset
           + 12 * arena.fighterScale / 0.82
        y: arena.ground - height * 0.91
        pose: arena.previousPalmFrame(arena.rightVisualPose)
        hybrid: arena.useHybridFighters
        headStyle: arena.rightHead
        facingLeft: true
        faded: 0.16
        showMarker: false
        accent: rightSprite.accent
    }

    SpriteFighter {
        id: leftSprite
        rotation: arena.defenseLean("left")
        transformOrigin: Item.Bottom
        objectName: "leftPrototypeSprite"
        z: arena.leftVisualAttacking ? 2 : 1
        visible: (arena.usePrototypeSprites || arena.useHybridFighters)
                 && arena.fight.left !== undefined
        width: arena.spriteSize
        height: width
        x: arena.placeOf("left") - width / 2 + arena.leftVisualOffset
           + Math.sin(arena.animationClock / 17) * arena.shakeAmount
        y: arena.spriteTop("left", "fighter")
        pose: arena.leftVisualPose
        hybrid: arena.useHybridFighters
        headStyle: arena.leftHead
        facingLeft: false
        faded: arena.shownLeft.down === true && !arena.previewActive ? 0.62 : 1.0
        accent: {
            var tints = arena.art.tint || ({})
            var who = arena.fight.left || ({})
            return tints[who.schoolId] || "#b9834a"
        }
    }

    SpriteFighter {
        id: rightSprite
        rotation: arena.defenseLean("right")
        transformOrigin: Item.Bottom
        objectName: "rightPrototypeSprite"
        z: arena.rightVisualAttacking ? 2 : 1
        visible: arena.rightOpponentKind === "fighter"
                 && (arena.usePrototypeSprites || arena.useHybridFighters)
                 && arena.fight.right !== undefined
        width: arena.spriteSize
        height: width
        x: arena.placeOf("right") - width / 2 + arena.rightVisualOffset
           + Math.sin(arena.animationClock / 17) * arena.shakeAmount
        y: arena.spriteTop("right", "fighter")
        pose: arena.rightVisualPose
        hybrid: arena.useHybridFighters
        headStyle: arena.rightHead
        facingLeft: true
        faded: arena.shownRight.down === true && !arena.previewActive ? 0.62 : 1.0
        accent: {
            var tints = arena.art.tint || ({})
            var who = arena.fight.right || ({})
            return tints[who.schoolId] || "#4f8f86"
        }
    }

    OpponentSprite {
        id: rightOpponent
        rotation: arena.defenseLean("right")
        transformOrigin: Item.Bottom
        objectName: "rightShadowOpponent"
        z: arena.rightVisualAttacking ? 2 : 1
        visible: arena.rightOpponentKind !== "fighter"
                 && arena.fight.right !== undefined
        width: arena.spriteSize
        height: width
        x: arena.placeOf("right") - width / 2 + arena.rightVisualOffset
           + Math.sin(arena.animationClock / 17) * arena.shakeAmount
        y: arena.spriteTop("right", arena.rightOpponentKind)
        pose: arena.rightVisualPose
        kind: arena.rightOpponentKind
        facingLeft: true
        faded: arena.shownRight.down === true && !arena.previewActive ? 0.62 : 1.0
        accent: {
            var tints = arena.art.tint || ({})
            var who = arena.fight.right || ({})
            return tints[who.schoolId] || "#4f8f86"
        }
    }

    BarrierField {
        objectName: "leftBarrier"
        z: 3
        width: arena.spriteSize * 1.05
        height: arena.spriteSize * 1.13
        x: arena.placeOf("left") + arena.leftVisualOffset * 0.4 - width / 2
        y: arena.ground - height * 0.94
        shieldPoints: arena.leftShieldPoints
        alive: arena.previewActive || arena.shownLeft.down !== true
        facing: 1
    }

    BarrierField {
        objectName: "rightBarrier"
        z: 3
        width: arena.spriteSize * (arena.rightOpponentKind === "beast" ? 1.27 : 1.05)
        height: arena.spriteSize * (arena.rightOpponentKind === "beast" ? 0.85 : 1.13)
        x: arena.placeOf("right") + arena.rightVisualOffset * 0.4 - width / 2
        y: arena.ground - height * 0.94
        shieldPoints: arena.rightShieldPoints
        alive: arena.previewActive || arena.shownRight.down !== true
        facing: -1
    }

    FighterHud {
        id: leftHud
        defense: arena.shownLeft.defense || ""
        defenseCharges: arena.shownLeft.defenseCharges || 0
        objectName: "leftFighterHud"
        z: 6
        width: Math.min(210, (arena.width - 44) / 2)
        x: Math.max(10, Math.min(arena.placeOf("left") - width / 2, arena.width / 2 - width - 8))
        y: Math.min(arena.height - height - 8, arena.ground + 22)
        info: arena.leftInfo
        hp: arena.shownLeft.hp === undefined ? (leftHud.info.hp || 0) : arena.shownLeft.hp
        breath: arena.shownLeft.breath === undefined ? (leftHud.info.breath || 0) : arena.shownLeft.breath
        resource: arena.shownLeft.resource === undefined ? (leftHud.info.startResource || 0) : arena.shownLeft.resource
        shieldPoints: arena.leftShieldPoints
        preview: arena.previewActive
        darkScene: arena.scene.dark || false
    }
    FighterHud {
        id: rightHud
        defense: arena.shownRight.defense || ""
        defenseCharges: arena.shownRight.defenseCharges || 0
        objectName: "rightFighterHud"
        z: 6
        width: Math.min(210, (arena.width - 44) / 2)
        x: Math.min(arena.width - width - 10, Math.max(arena.placeOf("right") - width / 2, arena.width / 2 + 8))
        y: Math.min(arena.height - height - 8, arena.ground + 22)
        info: arena.rightInfo
        hp: arena.shownRight.hp === undefined ? (rightHud.info.hp || 0) : arena.shownRight.hp
        breath: arena.shownRight.breath === undefined ? (rightHud.info.breath || 0) : arena.shownRight.breath
        resource: arena.shownRight.resource === undefined ? (rightHud.info.startResource || 0) : arena.shownRight.resource
        shieldPoints: arena.rightShieldPoints
        preview: arena.previewActive
        darkScene: arena.scene.dark || false
    }

    TechniqueEffect {
        id: technique
        projectileCastMs: arena.art.projectileCastMs || 520
        formationCastMs: arena.art.formationCastMs || 780
        formationHitMs: arena.art.formationHitMs || 260
        martialCastMs: arena.art.martialCastMs || ({})
        anchors.fill: parent
        z: 4
        onPreviewContact: function(visual) {
            if (arena.previewActive) {
                var target = arena.effectActor === "left" ? "right" : "left"
                var poses = Object.assign({}, arena.anim)
                poses[target] = ({animation: "hurtFlash", started: arena.animationClock, span: 200 / arena.pace})
                arena.anim = poses
                arena.lastWallTick = Date.now()
                arena.clockRunning = true
            }
            arena.previewContact(visual)
        }
    }

    Repeater {
        model: ["left", "right"]
        Item {
            required property string modelData
            z: 3
            DefenseReaction {
                objectName: parent.modelData + "DefenseReaction"
                x: arena.placeOf(parent.modelData) + (parent.modelData === "left" ? arena.leftVisualOffset : arena.rightVisualOffset)
                y: arena.chestY()
                size: arena.spriteSize
                direction: parent.modelData === "left" ? 1 : -1
                kind: arena.defenseKind(parent.modelData)
                amount: arena.defenseAmount(parent.modelData)
                darkScene: arena.scene.dark || false
            }
            SpiritBell {
                objectName: parent.modelData + "PreparedBell"
                visible: (arena.shownOf(parent.modelData).bell || 0) > 0
                         && arena.shownOf(parent.modelData).down !== true && !arena.previewActive
                progress: 0.20; waveCount: 0
                fromX: arena.placeOf(parent.modelData)
                toX: fromX; centreY: arena.chestY()
                visualSize: arena.spriteSize * 0.6
            }
        }
    }

    Canvas {
        id: techniqueOverlay
        z: 4
        anchors.fill: parent

        onPaint: {
            var ctx = getContext("2d")
            if (!ctx) return
            ctx.reset()
            var now = arena.animationClock
            for (var index = 0; index < arena.effects.length; index++) {
                var effect = arena.effects[index]
                var age = now - effect.born
                if (age < 0 || age >= effect.life) continue
                if (effect.kind === "technique_sign") {
                    arena.drawTechniqueSign(ctx, effect, age / effect.life)
                } else if (effect.kind === "cast_visual") {
                    arena.drawCastVisual(ctx, effect, age / effect.life)
                }
            }
        }
    }

    Rectangle {
        z: 5
        anchors.fill: parent
        color: "#fff4d6"
        opacity: arena.impactFlash
        visible: opacity > 0.005
    }

    onPaint: {
        var ctx = arena.getContext("2d")
        if (!ctx || arena.art.poses === undefined) {
            return
        }
        var now = arena.animationClock
        arena.shakeAmount = arena.shakeAmount * 0.86

        ctx.reset()
        ctx.save()
        if (arena.backgroundKind === "paper") {
            var sky = ctx.createLinearGradient(0, 0, 0, arena.height)
            sky.addColorStop(0, arena.ink.paperTop || "#f7f2e8")
            sky.addColorStop(1, arena.ink.paperBottom || "#e9e0cf")
            ctx.fillStyle = sky
            ctx.fillRect(0, 0, arena.width, arena.height)
        }

        ctx.translate(Math.sin(now / 17) * arena.shakeAmount,
                      Math.cos(now / 23) * arena.shakeAmount * 0.45)

        ctx.strokeStyle = arena.backgroundKind === "paper" ? (arena.ink.ground || "#c6b99f") : "transparent"
        ctx.lineWidth = 2
        ctx.beginPath()
        ctx.moveTo(40, arena.ground + 3)
        ctx.lineTo(arena.width - 40, arena.ground + 3)
        ctx.stroke()
        ctx.globalAlpha = 0.32
        for (var i = 0; i < 18; i++) {
            var x = 56 + i * ((arena.width - 112) / 17)
            ctx.beginPath()
            ctx.moveTo(x, arena.ground + 7)
            ctx.lineTo(x - 8, arena.ground + 15)
            ctx.stroke()
        }
        ctx.globalAlpha = 1

        if (arena.fight.left !== undefined) {
            var tints = arena.art.tint || ({})
            var sides = ["left", "right"]
            for (var n = 0; n < 2; n++) {
                var side = sides[n]
                var who = side === "left" ? arena.fight.left : arena.fight.right
                var replacedOpponent = side === "right"
                                       && arena.rightOpponentKind !== "fighter"
                if (!replacedOpponent && !arena.usePrototypeSprites
                        && !arena.useHybridFighters && !arena.useModularFighters) {
                    arena.drawFighter(ctx, arena.placeOf(side), arena.currentPose(side),
                                      side === "left" ? 1 : -1,
                                      tints[who.schoolId] || "#8a7f6d",
                                      arena.shownOf(side).down === true)
                }
            }
        }

        arena.drawEffects(ctx, now)
        ctx.restore()

        if (arena.finishText !== "") {
            ctx.save()
            if (arena.backgroundKind !== "paper") {
                ctx.fillStyle = "#dceee6d3"
                ctx.fillRect(0, 24, arena.width, 46)
            }
            ctx.globalAlpha = 0.88
            ctx.fillStyle = arena.ink.ink || "#221f1b"
            ctx.font = "28px serif"
            ctx.textAlign = "center"
            ctx.fillText(arena.finishText, arena.width / 2, 56)
            ctx.restore()
        }
    }
}
