import QtQuick

// Художественные детали на том же скелете, что и технический риг. Голова
// выбирает один атлас, рука и корпус — другой, ноги — третий.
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
    property real headScale: 0.94
    property real headYOffset: 1.5
    property real torsoScale: 1.04
    property real armScale: 1.08
    property real legScale: 1.05
    property real jointOverlap: 2.5

    readonly property real unit: Math.max(0.001, width / 150)
    readonly property var fallbackPose: ({
        "lean": 5, "head": -2, "shF": 26, "elF": 34,
        "shB": -18, "elB": 38, "hipF": 17, "knF": 8,
        "hipB": -21, "knB": 13, "slide": 0, "crouch": 0
    })
    readonly property var activePose: poseData.lean === undefined
                                      ? fallbackPose : poseData
    readonly property var joints: jointsOf(activePose)

    opacity: faded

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
        // Художественный корпус шире технического манекена: плечи должны
        // садиться в нарисованные проймы, а не выходить из центра груди.
        var shF = {x: chest.x + 11 * facing, y: chest.y + 2}
        var shB = {x: chest.x - 11 * facing, y: chest.y + 3}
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

    function screen(point) {
        return Qt.point(fighter.width / 2 + point.x * fighter.unit,
                        fighter.height * 0.91 + point.y * fighter.unit)
    }

    component BonePiece: Item {
        id: bone
        required property point startPoint
        required property point endPoint
        required property string partName
        required property int styleIndex
        property real breadth: 12
        property real shade: 1.0
        property real endOverlap: 0

        readonly property real span: Math.max(1, Math.sqrt(
            Math.pow(bone.endPoint.x - bone.startPoint.x, 2)
            + Math.pow(bone.endPoint.y - bone.startPoint.y, 2)))
        readonly property real turn: Math.atan2(bone.endPoint.y - bone.startPoint.y,
                                                bone.endPoint.x - bone.startPoint.x)
                                     * 180 / Math.PI - 90

        x: bone.startPoint.x - width / 2
        y: bone.startPoint.y
        width: breadth
        height: span + endOverlap
        opacity: shade
        transform: Rotation {
            origin.x: bone.width / 2
            origin.y: 0
            angle: bone.turn
        }

        Image {
            anchors.fill: parent
            source: "image://combat-prototype/part/" + bone.partName
                    + "/" + bone.styleIndex
            fillMode: Image.Stretch
            smooth: true
            mipmap: true
            mirror: fighter.facingLeft
        }
    }

    // Задняя сторона чуть темнее и собирается до корпуса.
    BonePiece {
        z: 1
        startPoint: fighter.screen(fighter.joints.hip)
        endPoint: fighter.screen(fighter.joints.kneeB)
        partName: "thigh"
        styleIndex: fighter.legStyle
        breadth: 19 * fighter.unit * fighter.legScale
        endOverlap: fighter.jointOverlap * fighter.unit
        shade: 0.74
    }
    BonePiece {
        z: 1
        startPoint: fighter.screen(fighter.joints.kneeB)
        endPoint: fighter.screen(fighter.joints.footB)
        partName: "shin"
        styleIndex: fighter.legStyle
        breadth: 17 * fighter.unit * fighter.legScale
        shade: 0.74
    }
    BonePiece {
        z: 2
        startPoint: fighter.screen(fighter.joints.shB)
        endPoint: fighter.screen(fighter.joints.elbowB)
        partName: "upper_arm"
        styleIndex: fighter.torsoStyle
        breadth: 17 * fighter.unit * fighter.armScale
        endOverlap: fighter.jointOverlap * fighter.unit
        shade: 0.76
    }
    BonePiece {
        z: 2
        startPoint: fighter.screen(fighter.joints.elbowB)
        endPoint: fighter.screen(fighter.joints.handB)
        partName: "forearm"
        styleIndex: fighter.torsoStyle
        breadth: 12 * fighter.unit * fighter.armScale
        shade: 0.76
    }

    BonePiece {
        z: 3
        startPoint: fighter.screen(fighter.joints.neck)
        endPoint: fighter.screen(fighter.joints.hip)
        partName: "torso"
        styleIndex: fighter.torsoStyle
        breadth: 38 * fighter.unit * fighter.torsoScale
        endOverlap: fighter.jointOverlap * fighter.unit
    }

    BonePiece {
        z: 4
        startPoint: fighter.screen(fighter.joints.hip)
        endPoint: fighter.screen(fighter.joints.kneeF)
        partName: "thigh"
        styleIndex: fighter.legStyle
        breadth: 19 * fighter.unit * fighter.legScale
        endOverlap: fighter.jointOverlap * fighter.unit
    }
    BonePiece {
        z: 4
        startPoint: fighter.screen(fighter.joints.kneeF)
        endPoint: fighter.screen(fighter.joints.footF)
        partName: "shin"
        styleIndex: fighter.legStyle
        breadth: 17 * fighter.unit * fighter.legScale
    }
    BonePiece {
        z: 5
        startPoint: fighter.screen(fighter.joints.shF)
        endPoint: fighter.screen(fighter.joints.elbowF)
        partName: "upper_arm"
        styleIndex: fighter.torsoStyle
        breadth: 17 * fighter.unit * fighter.armScale
        endOverlap: fighter.jointOverlap * fighter.unit
    }
    BonePiece {
        z: 5
        startPoint: fighter.screen(fighter.joints.elbowF)
        endPoint: fighter.screen(fighter.joints.handF)
        partName: "forearm"
        styleIndex: fighter.torsoStyle
        breadth: 12 * fighter.unit * fighter.armScale
    }

    Item {
        id: headPiece
        z: 6
        readonly property point anchor: fighter.screen(fighter.joints.head)
        width: 43 * fighter.unit * fighter.headScale
        height: 35 * fighter.unit * fighter.headScale
        x: anchor.x - width * 0.50
        y: anchor.y - height * 0.45 + fighter.headYOffset * fighter.unit
        transform: Rotation {
            origin.x: headPiece.width / 2
            origin.y: headPiece.height / 2
            angle: (fighter.facingLeft ? -1 : 1)
                   * (fighter.activePose.lean + fighter.activePose.head) * 0.42
        }
        Image {
            anchors.fill: parent
            source: "image://combat-prototype/part/head/" + fighter.headStyle
            fillMode: Image.Stretch
            smooth: true
            mipmap: true
            mirror: fighter.facingLeft
        }
    }

    Rectangle {
        z: 7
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
