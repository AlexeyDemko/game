import QtQuick

// Противник остаётся обезличенным: школа задаёт правила боя, а этот слой —
// только читаемый силуэт человека или зверя поверх тех же событий повтора.
Item {
    id: fighter

    property string pose: "idle"
    property string kind: "shadow"
    property bool facingLeft: true
    property real faded: 1.0
    property color accent: "#4f8f86"
    property bool showMarker: true

    readonly property var poseIndex: ({
        "idle": 0,
        "step": 1,
        "palm": 2,
        "heavy": 3,
        "hurt": 4,
        "down": 5
    })
    readonly property bool palmSequence: fighter.pose.indexOf("palm_") === 0
    readonly property int palmFrame: fighter.palmSequence
                                       ? Math.max(0, Math.min(5,
                                           Number(fighter.pose.substring(5))))
                                       : 0
    readonly property var palmPoseMap: [0, 1, 2, 2, 3, 0]
    readonly property int frame: fighter.palmSequence
                                 ? fighter.palmPoseMap[fighter.palmFrame]
                                 : (fighter.poseIndex[fighter.pose] === undefined
                                    ? 0 : fighter.poseIndex[fighter.pose])
    // Lowest opaque row in each pose, measured after the import key.
    // The crouching cast/hurt frames do not share the standing foot baseline.
    readonly property real groundFraction: [482, 482, 482, 427, 436, 433][frame] / 512

    Image {
        anchors.fill: parent
        source: "image://combat-prototype/opponent/" + fighter.kind
                + "/" + fighter.frame
        sourceSize: Qt.size(512, 512)
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        opacity: fighter.faded
        transform: Scale {
            origin.x: fighter.width / 2
            origin.y: fighter.height / 2
            xScale: fighter.facingLeft ? -1 : 1
        }
    }

    Rectangle {
        visible: fighter.showMarker
        width: Math.min(parent.width * 0.55, Math.max(3, parent.width * 0.12))
        height: Math.min(3, Math.max(1, parent.width * 0.018))
        radius: 2
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: parent.height * 0.035
        color: fighter.accent
        opacity: 0.82
    }
}
