import QtQuick
import QtQuick.Controls

// Reusable production replay stage. It reads immutable resolver events and
// never calculates damage, advances turns, or writes campaign state.
Item {
    id: stage
    objectName: "mecultivateCombatStage"

    property var record: ({})
    property var event: ({})
    property int eventSerial: -1
    property real pace: 1
    property bool soundEnabled: true
    property string backgroundKind: record.backgroundId || "bamboo"
    property string heroAppearance: record.heroAppearanceId || "fighter"
    property string enemyAppearance: record.enemyAppearanceId || "shadow"

    property real leftHp: 0
    property real rightHp: 0
    property real leftBreath: 0
    property real rightBreath: 0
    property real leftGuard: 0
    property real rightGuard: 0
    property real leftResource: 0
    property real rightResource: 0
    property string leftPose: "idle"
    property string rightPose: "idle"
    property bool leftDown: false
    property bool rightDown: false
    property bool leftBarrierActive: false
    property bool rightBarrierActive: false
    property string leftReaction: ""
    property string rightReaction: ""
    property real leftReactionAmount: 0
    property real rightReactionAmount: 0
    property real clock: 0
    property string techniqueName: ""
    property real techniqueOpacity: 0
    property real shakeAmount: 0

    readonly property var leftData: record.left || ({})
    readonly property var rightData: record.right || ({})
    readonly property bool darkScene: ["gorge", "bamboo", "temple"].indexOf(backgroundKind) >= 0
    readonly property real fighterSize: Math.max(150, Math.min(height * 0.70, width * 0.31))
    readonly property real floorY: height * 0.74
    readonly property real leftX: width * 0.25
    readonly property real rightX: width * 0.75
    readonly property string backgroundFile: backgroundKind === "paper" ? ""
                                                : (backgroundKind === "courtyard" ? "mountain_courtyard_v1.png"
                                                : (backgroundKind === "gorge" ? "moon_gorge_v1.png"
                                                   : (backgroundKind === "bamboo" ? "bamboo_road_v1.png"
                                                      : (backgroundKind === "temple" ? "abandoned_temple_v1.png" : ""))))

    function sideOf(actorId) {
        return actorId === "hero" || actorId === "left" ? "left" : "right"
    }

    function visualKind(row) {
        var raw = row.vfx || ""
        var moveId = row.moveId || row.techniqueId || ""
        var map = {
            "palm_wave": "fist", "ward": "shield", "binding": "binding",
            "mountain": "mountain", "sword": "sword", "sword_volley": "sword_fan",
            "spirit_gate": "gate", "blood_claw": "claw", "blood_dash": "blood_dash",
            "blood_lash": "blood_lash", "blood_verdict": "verdict",
            "triple_fist": "triple_fist", "sword_fan": "sword_fan", "bell": "bell"
        }
        if (map[raw] !== undefined) return map[raw]
        var moves = {
            "iron_palm": "fist", "stone_root": "shield", "bone_lock": "binding",
            "mountain_fall": "mountain", "jade_needle": "sword", "still_barrier": "shield",
            "five_step_wind": "sword_fan", "empty_gate": "gate", "red_claw": "claw",
            "boiling_step": "blood_dash", "blood_lash": "blood_lash",
            "crimson_verdict": "verdict", "triple_fist": "triple_fist",
            "sword_fan": "sword_fan", "spirit_bell": "bell"
        }
        return moves[moveId] || "fist"
    }

    function syncSnapshot(row) {
        if (row.leftHp !== undefined) leftHp = Number(row.leftHp)
        if (row.rightHp !== undefined) rightHp = Number(row.rightHp)
        if (row.leftBreath !== undefined) leftBreath = Number(row.leftBreath)
        if (row.rightBreath !== undefined) rightBreath = Number(row.rightBreath)
        if (row.leftGuard !== undefined) leftGuard = Number(row.leftGuard)
        if (row.rightGuard !== undefined) rightGuard = Number(row.rightGuard)
        if (row.leftResource !== undefined) leftResource = Number(row.leftResource)
        if (row.rightResource !== undefined) rightResource = Number(row.rightResource)
    }

    function resetReplay() {
        leftPose = "idle"; rightPose = "idle"
        leftDown = false; rightDown = false
        leftBarrierActive = false; rightBarrierActive = false
        leftReaction = ""; rightReaction = ""
        leftReactionAmount = 0; rightReactionAmount = 0
        techniqueName = ""; techniqueOpacity = 0; shakeAmount = 0
        technique.cancel()
        var first = (record.events || []).length ? record.events[0] : ({})
        leftHp = Number(first.leftHp !== undefined ? first.leftHp : (leftData.maxHp || 1))
        rightHp = Number(first.rightHp !== undefined ? first.rightHp : (rightData.maxHp || 1))
        leftBreath = Number(first.leftBreath !== undefined ? first.leftBreath : (leftData.maxBreath || 100))
        rightBreath = Number(first.rightBreath !== undefined ? first.rightBreath : (rightData.maxBreath || 100))
        leftGuard = Number(first.leftGuard !== undefined ? first.leftGuard : (leftData.baseGuard || 0))
        rightGuard = Number(first.rightGuard !== undefined ? first.rightGuard : (rightData.baseGuard || 0))
    }

    function pulseReaction(side, kind) {
        if (side === "left") {
            leftReaction = kind; leftReactionAmount = 1
            leftReactionAnimation.restart()
        } else {
            rightReaction = kind; rightReactionAmount = 1
            rightReactionAnimation.restart()
        }
    }

    function applyEvent(row) {
        if (!row || row.type === undefined) return
        syncSnapshot(row)
        soundBank.handle(row)
        var actor = sideOf(row.actorId || row.actor || "")
        var target = sideOf(row.targetId || row.target || (actor === "left" ? "enemy" : "hero"))
        var kind = visualKind(row)
        if (row.type === "move_start" || row.type === "counter_start") {
            techniqueName = row.name || row.text || ""
            techniqueOpacity = 1
            techniqueLabel.restart()
            if (actor === "left") leftPose = (row.animation === "fall" || row.animation === "verdict") ? "heavy" : "attack"
            else rightPose = (row.animation === "fall" || row.animation === "verdict") ? "heavy" : "attack"
            var from = actor === "left" ? leftX : rightX
            var to = actor === "left" ? rightX : leftX
            technique.play(kind, from, to, floorY - fighterSize * 0.42,
                           fighterSize * 0.44, actor === "left" ? 1 : -1,
                           Math.max(0.5, pace), false)
        } else if (row.type === "hit" || row.type === "block" || row.type === "dodge") {
            technique.contact(row.hitIndex || 1, row.type)
            if (row.type === "block") pulseReaction(target, "blockHit")
            else if (row.type === "dodge") pulseReaction(target, "dodgeHit")
            else pulseReaction(target, "hurtHit")
            if (target === "left") leftPose = row.type === "hit" ? "hurt" : "step"
            else rightPose = row.type === "hit" ? "hurt" : "step"
            shakeAmount = Math.min(9, 2 + Number(row.shake || 0) * 5)
            shake.restart()
        } else if (row.type === "down") {
            if (actor === "left") { leftDown = true; leftPose = "down" }
            else { rightDown = true; rightPose = "down" }
        } else if (row.type === "move_end") {
            if (actor === "left" && !leftDown) leftPose = "idle"
            if (actor === "right" && !rightDown) rightPose = "idle"
        } else if (row.type === "defense_ready") {
            if (actor === "left") leftPose = "step"; else rightPose = "step"
        } else if (row.type === "guard") {
            if (actor === "left") leftBarrierActive = true; else rightBarrierActive = true
        }
        if (leftGuard <= Number(leftData.baseGuard || 0)) leftBarrierActive = false
        if (rightGuard <= Number(rightData.baseGuard || 0)) rightBarrierActive = false
    }

    onEventSerialChanged: applyEvent(event)
    onRecordChanged: resetReplay()
    Component.onCompleted: resetReplay()

    Timer {
        interval: 33
        repeat: true
        running: stage.visible
        onTriggered: stage.clock += 33 * stage.pace
    }
    NumberAnimation { id: leftReactionAnimation; target: stage; property: "leftReactionAmount"; from: 1; to: 0; duration: 330 / stage.pace }
    NumberAnimation { id: rightReactionAnimation; target: stage; property: "rightReactionAmount"; from: 1; to: 0; duration: 330 / stage.pace }
    NumberAnimation { id: shake; target: stage; property: "shakeAmount"; to: 0; duration: 260 / stage.pace }
    NumberAnimation { id: techniqueLabel; target: stage; property: "techniqueOpacity"; from: 1; to: 0; duration: 900 / stage.pace }

    CombatSoundBank { id: soundBank; masterVolume: stage.soundEnabled ? 0.20 : 0 }

    Item {
        id: camera
        anchors.fill: parent
        x: Math.sin(stage.clock / 17) * stage.shakeAmount
        y: Math.cos(stage.clock / 23) * stage.shakeAmount * 0.45

        Rectangle { anchors.fill: parent; color: "#e9dfcc" }
        Image {
            anchors.fill: parent
            visible: stage.backgroundFile !== ""
            source: stage.backgroundFile === "" ? ""
                    : "../../../assets/mecultivate/combat/backgrounds/" + stage.backgroundFile
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            smooth: true
        }
        Rectangle {
            anchors.fill: parent
            color: stage.darkScene ? "#44232926" : "#28f4ead7"
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right
            y: stage.floorY; height: 2
            color: stage.darkScene ? "#adcfbea0" : "#9b8f745b"
        }

        CombatFighter {
            id: leftFighter
            width: stage.fighterSize; height: stage.fighterSize
            x: stage.leftX - width / 2; y: stage.floorY - height
            appearance: stage.heroAppearance; school: stage.leftData.schoolId || "body"
            pose: stage.leftPose; facing: 1; phase: stage.clock
            performing: stage.leftPose === "attack" || stage.leftPose === "heavy"
            down: stage.leftDown; darkScene: stage.darkScene
            shieldPoints: stage.leftBarrierActive ? stage.leftGuard : Number(stage.leftData.baseGuard || 0)
            baseGuard: Number(stage.leftData.baseGuard || 0)
            reactionKind: stage.leftReaction; reactionAmount: stage.leftReactionAmount
        }
        CombatFighter {
            id: rightFighter
            width: stage.fighterSize; height: stage.fighterSize
            x: stage.rightX - width / 2; y: stage.floorY - height
            appearance: stage.enemyAppearance; school: stage.rightData.schoolId || "body"
            pose: stage.rightPose; facing: -1; phase: stage.clock + 310
            performing: stage.rightPose === "attack" || stage.rightPose === "heavy"
            down: stage.rightDown; darkScene: stage.darkScene
            shieldPoints: stage.rightBarrierActive ? stage.rightGuard : Number(stage.rightData.baseGuard || 0)
            baseGuard: Number(stage.rightData.baseGuard || 0)
            reactionKind: stage.rightReaction; reactionAmount: stage.rightReactionAmount
        }

        TechniqueEffect {
            id: technique
            anchors.fill: parent
            pace: stage.pace
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 55; width: Math.min(parent.width - 40, techniqueTitle.implicitWidth + 34); height: 34
            radius: 17; color: stage.darkScene ? "#b0212724" : "#c8f3ead7"
            border.color: stage.darkScene ? "#99d7c69f" : "#88745f42"
            opacity: stage.techniqueOpacity
            Text {
                id: techniqueTitle
                anchors.centerIn: parent
                text: stage.techniqueName
                color: stage.darkScene ? "#f2e5ca" : "#3f4e48"
                font.family: "Georgia"; font.pixelSize: 15
            }
        }

        Row {
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 16; spacing: 16
            FighterStatus {
                width: (parent.width - parent.spacing) / 2
                title: stage.leftData.name || "Ты"; hp: stage.leftHp
                maxHp: Number(stage.leftData.maxHp || 1); breath: stage.leftBreath
                maxBreath: Number(stage.leftData.maxBreath || 100); school: stage.leftData.schoolId || "body"
            }
            FighterStatus {
                width: (parent.width - parent.spacing) / 2
                title: stage.rightData.name || "Противник"; hp: stage.rightHp
                maxHp: Number(stage.rightData.maxHp || 1); breath: stage.rightBreath
                maxBreath: Number(stage.rightData.maxBreath || 100); school: stage.rightData.schoolId || "body"
                alignRight: true
            }
        }
    }

    component FighterStatus: Item {
        property string title: ""
        property real hp: 0
        property real maxHp: 1
        property real breath: 0
        property real maxBreath: 100
        property string school: "body"
        property bool alignRight: false
        height: 42

        Text {
            anchors.left: parent.alignRight ? undefined : parent.left
            anchors.right: parent.alignRight ? parent.right : undefined
            text: parent.title
            color: stage.darkScene ? "#f0e5d2" : "#344a44"
            font.pixelSize: 12; font.bold: true
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; y: 21; height: 7; radius: 3
            color: stage.darkScene ? "#735b5149" : "#b8ab9785"
            Rectangle {
                width: parent.width * Math.max(0, Math.min(1, parent.parent.hp / Math.max(1, parent.parent.maxHp)))
                height: parent.height; radius: parent.radius; color: "#9a4f47"
            }
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; y: 32; height: 4; radius: 2
            color: stage.darkScene ? "#725b5149" : "#b8ab9785"
            Rectangle {
                width: parent.width * Math.max(0, Math.min(1, parent.parent.breath / Math.max(1, parent.parent.maxBreath)))
                height: parent.height; radius: parent.radius; color: "#809496"
            }
        }
    }
}
