import QtQuick 2.15

// A single expanding ring of light plus twelve characters scattering along an
// arc. Fired on breakthroughs and, more quietly, on discoveries.
Item {
    id: root

    property color tone: "#c99a43"
    property real spread: 220
    property int glyphCount: 12

    readonly property var glyphs: ["道", "氣", "丹", "元", "神", "雷", "玉", "鏡", "骨", "火", "月", "空"]

    function play(scale) {
        spread = 220 * (scale === undefined ? 1 : scale)
        ring.width = 10
        ring.height = 10
        ring.opacity = .9
        ringAnimation.restart()
        for (var i = 0; i < glyphLayer.children.length; ++i) {
            var item = glyphLayer.children[i]
            if (item.resetGlyph) item.resetGlyph()
        }
    }

    Rectangle {
        id: ring
        anchors.centerIn: parent
        width: 10; height: 10; radius: width / 2
        color: "transparent"
        border.width: 2
        border.color: root.tone
        opacity: 0
    }

    ParallelAnimation {
        id: ringAnimation
        NumberAnimation { target: ring; property: "width"; to: root.spread; duration: 900; easing.type: Easing.OutCubic }
        NumberAnimation { target: ring; property: "height"; to: root.spread; duration: 900; easing.type: Easing.OutCubic }
        NumberAnimation { target: ring; property: "opacity"; to: 0; duration: 1000; easing.type: Easing.InQuad }
    }

    Item {
        id: glyphLayer
        anchors.fill: parent

        Repeater {
            model: root.glyphCount
            delegate: Item {
                id: carrier
                required property int index
                anchors.centerIn: parent
                width: 1; height: 1
                readonly property real angle: Math.PI * 2 * index / root.glyphCount

                function resetGlyph() {
                    character.opacity = .95
                    character.x = 0
                    character.y = 0
                    flight.restart()
                }

                Text {
                    id: character
                    text: root.glyphs[carrier.index % root.glyphs.length]
                    color: root.tone
                    font.pixelSize: 13
                    font.family: "Microsoft YaHei"
                    opacity: 0
                }

                ParallelAnimation {
                    id: flight
                    NumberAnimation { target: character; property: "x"; to: Math.cos(carrier.angle) * root.spread * .48; duration: 1100; easing.type: Easing.OutCubic }
                    NumberAnimation { target: character; property: "y"; to: Math.sin(carrier.angle) * root.spread * .48; duration: 1100; easing.type: Easing.OutCubic }
                    NumberAnimation { target: character; property: "opacity"; to: 0; duration: 1200; easing.type: Easing.InQuad }
                }
            }
        }
    }
}
