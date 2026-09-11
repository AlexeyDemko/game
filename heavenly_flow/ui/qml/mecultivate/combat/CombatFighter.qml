import QtQuick

// Production fighter renderer. It consumes pre-keyed frames and exposes only
// semantic poses; all hit points and outcomes remain owned by the combat log.
Item {
    id: fighter

    property string appearance: "fighter"
    property string school: "body"
    property string pose: "idle"
    property int facing: 1
    property real phase: 0
    property real reactionAmount: 0
    property string reactionKind: ""
    property bool performing: false
    property bool down: false
    property bool darkScene: false
    property real shieldPoints: 0
    property real baseGuard: 0

    readonly property string assetRoot: "../../../assets/mecultivate/combat/fighters/"
    readonly property string setName: fighter.appearance === "fighter" ? "hero" : fighter.appearance
    readonly property int attackFrame: Math.max(0, Math.min(5, Math.floor((fighter.phase % 620) / 104)))
    readonly property int frameIndex: fighter.down ? 5
                                      : (fighter.pose === "hurt" ? 4
                                         : (fighter.pose === "heavy" ? 3
                                            : (fighter.pose === "attack" ? 2
                                               : (fighter.pose === "step" ? 1 : 0))))
    readonly property bool paintedAttack: fighter.appearance === "fighter" && fighter.pose === "attack"
    readonly property string frameSet: fighter.paintedAttack ? "hero-palm" : fighter.setName
    readonly property int shownFrame: fighter.paintedAttack ? fighter.attackFrame : fighter.frameIndex
    readonly property real dodgeShift: fighter.reactionKind === "dodgeHit"
                                               ? -fighter.facing * fighter.width * 0.18 * fighter.reactionAmount : 0
    readonly property real hitShift: fighter.reactionKind === "hurtHit"
                                             ? -fighter.facing * fighter.width * 0.045 * fighter.reactionAmount : 0

    SchoolAura {
        anchors.fill: parent
        school: fighter.school
        phase: fighter.phase
        performing: fighter.performing
        down: fighter.down
        darkScene: fighter.darkScene
    }

    Item {
        anchors.fill: parent
        x: fighter.dodgeShift + fighter.hitShift
        y: fighter.down ? fighter.height * 0.015 : 0

        Image {
            id: body
            anchors.fill: parent
            source: fighter.assetRoot + fighter.frameSet + "/" + fighter.shownFrame + ".png"
            fillMode: Image.PreserveAspectFit
            asynchronous: false
            smooth: true
            mipmap: true
            mirror: fighter.facing < 0
            opacity: fighter.reactionKind === "dodgeHit"
                     ? 0.58 + 0.42 * (1 - fighter.reactionAmount) : 1
            scale: fighter.pose === "heavy" ? 1.025 : 1
        }

        Rectangle {
            anchors.fill: body
            color: "#fff6df"
            opacity: fighter.reactionKind === "hurtHit" ? fighter.reactionAmount * 0.20 : 0
        }
    }

    BarrierField {
        width: parent.width * 0.82
        height: parent.height * 0.94
        anchors.centerIn: parent
        shieldPoints: Math.max(0, fighter.shieldPoints - fighter.baseGuard)
        alive: !fighter.down
        facing: fighter.facing
    }

    DefenseReaction {
        anchors.centerIn: parent
        kind: fighter.reactionKind
        amount: fighter.reactionAmount
        size: Math.min(parent.width, parent.height) * 0.72
        direction: fighter.facing
        darkScene: fighter.darkScene
    }
}
