import QtQuick

// Один лист из шести ключевых поз. Пока это не финальная покадровая анимация:
// компонент проверяет масштаб, читаемость и заменяемость растрового персонажа.
Item {
    id: fighter

    property string pose: "idle"
    property bool facingLeft: false
    property real faded: 1.0
    property color accent: "#4f8f86"
    property bool showMarker: true
    property bool hybrid: false
    property int headStyle: 0

    readonly property var poseIndex: ({
        "idle": 0,
        "step": 1,
        "palm": 2,
        "heavy": 3,
        "hurt": 4,
        "down": 5
    })
    readonly property bool palmSequence: fighter.pose.indexOf("palm_") === 0
    readonly property int frame: fighter.palmSequence
                                 ? Math.max(0, Math.min(5,
                                     Number(fighter.pose.substring(5))))
                                 : (fighter.poseIndex[fighter.pose] === undefined
                                    ? 0 : fighter.poseIndex[fighter.pose])
    readonly property string frameGroup: fighter.palmSequence ? "palm" : "pose"
    readonly property int cellWidth: 512
    readonly property int cellHeight: 512

    Image {
        anchors.fill: parent
        source: fighter.hybrid
                ? "image://combat-prototype/hybrid/" + fighter.frameGroup
                  + "/" + fighter.headStyle + "/" + fighter.frame
                : "image://combat-prototype/" + fighter.frameGroup + "/" + fighter.frame
        sourceSize: Qt.size(fighter.cellWidth, fighter.cellHeight)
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
