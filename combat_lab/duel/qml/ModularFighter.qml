import QtQuick

// Один скелет и три независимо заменяемые группы внешности. Рисование здесь
// намеренно векторное: оно проверяет привязки. Production-PNG смогут заменить
// отдельные функции частей, не меняя позы и тайминг приёмов.
Item {
    id: fighter

    property var poseData: ({})
    property var geometry: ({})
    property int headStyle: 0
    property int torsoStyle: 0
    property int legStyle: 0
    property bool facingLeft: false
    property real faded: 1.0
    property color accent: "#4f8f86"
    property bool showMarker: true

    readonly property var fallbackPose: ({
        "lean": 5, "head": -2, "shF": 26, "elF": 34,
        "shB": -18, "elB": 38, "hipF": 17, "knF": 8,
        "hipB": -21, "knB": 13, "slide": 0, "crouch": 0
    })

    onPoseDataChanged: ink.requestPaint()
    onGeometryChanged: ink.requestPaint()
    onHeadStyleChanged: ink.requestPaint()
    onTorsoStyleChanged: ink.requestPaint()
    onLegStyleChanged: ink.requestPaint()
    onFacingLeftChanged: ink.requestPaint()
    onFadedChanged: ink.requestPaint()
    onAccentChanged: ink.requestPaint()
    onWidthChanged: ink.requestPaint()
    onHeightChanged: ink.requestPaint()

    function palette() {
        if (fighter.torsoStyle === 1) {
            return {cloth: "#77634d", clothDark: "#423a31", edge: "#28241f",
                    skin: "#d1ab83", sash: fighter.accent}
        }
        if (fighter.torsoStyle === 2) {
            return {cloth: "#45494a", clothDark: "#292d2e", edge: "#1f2222",
                    skin: "#cda781", sash: fighter.accent}
        }
        return {cloth: "#aaa08f", clothDark: "#5b554c", edge: "#292620",
                skin: "#d2ad86", sash: fighter.accent}
    }

    function pose() {
        return fighter.poseData.lean === undefined ? fighter.fallbackPose
                                                   : fighter.poseData
    }

    function jointsOf(p) {
        var facing = fighter.facingLeft ? -1 : 1
        var rad = Math.PI / 180
        var reach = fighter.geometry.reach || 3.2
        var leg = fighter.geometry.leg || 52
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
        var shF = {x: chest.x + 5 * facing, y: chest.y + 2}
        var shB = {x: chest.x - 5 * facing, y: chest.y + 3}
        var elbowF = down(shF, p.shF, 22)
        var elbowB = down(shB, p.shB, 21)
        var kneeF = down(hip, p.hipF, 26)
        var kneeB = down(hip, p.hipB, 25)
        return {hip: hip, chest: chest, neck: neck, head: head,
                shF: shF, shB: shB,
                elbowF: elbowF, handF: down(elbowF, p.shF + p.elF, 21),
                elbowB: elbowB, handB: down(elbowB, p.shB + p.elB, 20),
                kneeF: kneeF, footF: down(kneeF, p.hipF + p.knF, 26),
                kneeB: kneeB, footB: down(kneeB, p.hipB + p.knB, 26)}
    }

    function segment(ctx, first, second, width, colour) {
        ctx.strokeStyle = colour
        ctx.lineWidth = width
        ctx.lineCap = "round"
        ctx.beginPath()
        ctx.moveTo(first.x, first.y)
        ctx.lineTo(second.x, second.y)
        ctx.stroke()
    }

    function joint(ctx, point, radius, colour) {
        ctx.fillStyle = colour
        ctx.beginPath()
        ctx.arc(point.x, point.y, radius, 0, Math.PI * 2)
        ctx.fill()
    }

    function drawHairBack(ctx, j, colours) {
        var direction = fighter.facingLeft ? -1 : 1
        ctx.strokeStyle = colours.edge
        ctx.fillStyle = colours.edge
        ctx.lineCap = "round"
        if (fighter.headStyle === 2) {
            ctx.lineWidth = 4.5
            for (var strand = 0; strand < 3; strand++) {
                ctx.beginPath()
                ctx.moveTo(j.head.x - direction * (2 + strand * 2), j.head.y - 5)
                ctx.quadraticCurveTo(j.head.x - direction * (15 + strand * 3),
                                     j.head.y + 8 + strand * 4,
                                     j.head.x - direction * (22 + strand * 5),
                                     j.head.y + 24 + strand * 5)
                ctx.stroke()
            }
        } else if (fighter.headStyle === 0) {
            ctx.lineWidth = 3.5
            ctx.beginPath()
            ctx.moveTo(j.head.x - direction * 3, j.head.y - 9)
            ctx.quadraticCurveTo(j.head.x - direction * 14, j.head.y - 19,
                                 j.head.x - direction * 19, j.head.y - 10)
            ctx.stroke()
        }
    }

    function drawLeg(ctx, hip, knee, foot, front, colours) {
        var cloth = front ? colours.clothDark : "#383a38"
        var upper = fighter.legStyle === 1 ? 11 : 8.5
        var lower = fighter.legStyle === 2 ? 7.5 : 6.5
        fighter.segment(ctx, hip, knee, upper, cloth)
        fighter.joint(ctx, knee, upper * 0.47, cloth)
        fighter.segment(ctx, knee, foot, lower, cloth)
        var direction = fighter.facingLeft ? -1 : 1
        if (fighter.legStyle === 0) {
            ctx.strokeStyle = "#b9ae9b"
            ctx.lineWidth = 1.3
            for (var at = 0.58; at < 0.94; at += 0.12) {
                var x = knee.x + (foot.x - knee.x) * at
                var y = knee.y + (foot.y - knee.y) * at
                ctx.beginPath()
                ctx.moveTo(x - 4, y - 1)
                ctx.lineTo(x + 4, y + 1)
                ctx.stroke()
            }
        }
        ctx.strokeStyle = colours.edge
        ctx.lineWidth = fighter.legStyle === 2 ? 5.5 : 4
        ctx.beginPath()
        ctx.moveTo(foot.x - direction * 2, foot.y)
        ctx.lineTo(foot.x + direction * (fighter.legStyle === 2 ? 9 : 7), foot.y + 1)
        ctx.stroke()
    }

    function drawArm(ctx, shoulder, elbow, hand, front, colours) {
        var sleeve = front ? colours.cloth : colours.clothDark
        var width = fighter.torsoStyle === 0 ? 9 : 7
        fighter.segment(ctx, shoulder, elbow, width, sleeve)
        fighter.joint(ctx, elbow, width * 0.48, sleeve)
        fighter.segment(ctx, elbow, hand, fighter.torsoStyle === 1 ? 5 : 6, sleeve)
        fighter.joint(ctx, hand, 3.2, colours.skin)
        ctx.strokeStyle = colours.edge
        ctx.lineWidth = 1.2
        ctx.beginPath()
        ctx.arc(hand.x, hand.y, 3.2, 0, Math.PI * 2)
        ctx.stroke()
    }

    function drawTorso(ctx, j, colours) {
        var direction = fighter.facingLeft ? -1 : 1
        var shoulder = fighter.torsoStyle === 1 ? 11 : 13
        var waist = fighter.torsoStyle === 2 ? 7.5 : 9
        ctx.fillStyle = colours.cloth
        ctx.strokeStyle = colours.edge
        ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(j.chest.x - shoulder, j.chest.y - 2)
        ctx.lineTo(j.chest.x + shoulder, j.chest.y - 2)
        ctx.lineTo(j.hip.x + waist, j.hip.y + 4)
        ctx.lineTo(j.hip.x - waist, j.hip.y + 4)
        ctx.closePath()
        ctx.fill()
        ctx.stroke()

        if (fighter.torsoStyle !== 1) {
            ctx.fillStyle = colours.clothDark
            ctx.beginPath()
            ctx.moveTo(j.chest.x - direction * 2, j.chest.y - 2)
            ctx.lineTo(j.chest.x + direction * 8, j.chest.y + 3)
            ctx.lineTo(j.hip.x - direction * 1, j.hip.y + 1)
            ctx.lineTo(j.hip.x - direction * 6, j.hip.y - 3)
            ctx.closePath()
            ctx.fill()
        }

        ctx.strokeStyle = colours.sash
        ctx.lineWidth = fighter.torsoStyle === 2 ? 3.5 : 4.5
        ctx.beginPath()
        ctx.moveTo(j.hip.x - 10, j.hip.y - 3)
        ctx.lineTo(j.hip.x + 10, j.hip.y - 3)
        ctx.stroke()

        // Два коротких полы делают корпус читаемым как одежду, а не как броню.
        ctx.fillStyle = colours.cloth
        ctx.beginPath()
        ctx.moveTo(j.hip.x - 8, j.hip.y + 1)
        ctx.lineTo(j.hip.x - direction * 13, j.hip.y + 23)
        ctx.lineTo(j.hip.x + direction * 1, j.hip.y + 14)
        ctx.lineTo(j.hip.x + 8, j.hip.y + 1)
        ctx.closePath()
        ctx.fill()
    }

    function drawHead(ctx, j, colours) {
        var direction = fighter.facingLeft ? -1 : 1
        ctx.fillStyle = colours.skin
        ctx.strokeStyle = colours.edge
        ctx.lineWidth = 1.8
        ctx.beginPath()
        ctx.arc(j.head.x, j.head.y, fighter.headStyle === 1 ? 9.5 : 10, 0, Math.PI * 2)
        ctx.fill()
        ctx.stroke()

        ctx.fillStyle = colours.edge
        if (fighter.headStyle === 0) {
            ctx.beginPath()
            ctx.arc(j.head.x - direction * 2, j.head.y - 7, 8.2,
                    Math.PI * 1.02, Math.PI * 1.92)
            ctx.lineTo(j.head.x + direction * 6, j.head.y - 4)
            ctx.closePath()
            ctx.fill()
            ctx.beginPath()
            ctx.arc(j.head.x - direction * 3, j.head.y - 12, 4.2, 0, Math.PI * 2)
            ctx.fill()
        } else if (fighter.headStyle === 2) {
            ctx.beginPath()
            ctx.arc(j.head.x - direction * 1, j.head.y - 5, 9,
                    Math.PI, Math.PI * 2)
            ctx.lineTo(j.head.x + direction * 8, j.head.y - 1)
            ctx.closePath()
            ctx.fill()
        } else {
            ctx.strokeStyle = "#8e745d"
            ctx.lineWidth = 1.2
            ctx.beginPath()
            ctx.arc(j.head.x, j.head.y - 1, 8, Math.PI * 1.12, Math.PI * 1.88)
            ctx.stroke()
        }

        ctx.fillStyle = colours.edge
        ctx.beginPath()
        ctx.arc(j.head.x + direction * 4.2, j.head.y - 1.2, 1.2, 0, Math.PI * 2)
        ctx.fill()
        ctx.strokeStyle = colours.edge
        ctx.lineWidth = 1
        ctx.beginPath()
        ctx.moveTo(j.head.x + direction * 7, j.head.y + 2)
        ctx.lineTo(j.head.x + direction * 10, j.head.y + 3)
        ctx.stroke()
    }

    Canvas {
        id: ink
        anchors.fill: parent

        onPaint: {
            var ctx = getContext("2d")
            if (!ctx) return
            var colours = fighter.palette()
            var j = fighter.jointsOf(fighter.pose())
            var scale = Math.max(0.001, fighter.width / 150)

            ctx.reset()
            ctx.save()
            ctx.globalAlpha = fighter.faded
            ctx.translate(fighter.width / 2, fighter.height * 0.91)
            ctx.scale(scale, scale)

            fighter.drawHairBack(ctx, j, colours)
            fighter.drawLeg(ctx, j.hip, j.kneeB, j.footB, false, colours)
            fighter.drawArm(ctx, j.shB, j.elbowB, j.handB, false, colours)
            fighter.drawTorso(ctx, j, colours)
            fighter.drawLeg(ctx, j.hip, j.kneeF, j.footF, true, colours)
            fighter.drawArm(ctx, j.shF, j.elbowF, j.handF, true, colours)
            fighter.segment(ctx, j.chest, j.neck, 5, colours.skin)
            fighter.drawHead(ctx, j, colours)
            ctx.restore()
        }
    }

    Rectangle {
        visible: fighter.showMarker
        width: Math.min(parent.width * 0.36, Math.max(3, parent.width * 0.11))
        height: Math.min(3, Math.max(1, parent.width * 0.018))
        radius: 2
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: parent.height * 0.035
        color: fighter.accent
        opacity: 0.82
    }
}
