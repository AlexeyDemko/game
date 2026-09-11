import QtQuick

// One material shared by single casts and formations; no texture repaint per frame.
Item {
    id: mote
    property real progress: 0
    property real fromX: 0
    property real toX: 0
    property real fromY: 0
    property real toY: 0
    property real size: 150
    property real arc: 0
    property real initialAngle: 0
    property int direction: 1
    property bool fist: false
    property bool showImpact: false
    readonly property real flight: Math.pow(Math.max(0, Math.min(1, (progress - 0.12) / 0.54)), 1.35)
    readonly property real impact: Math.max(0, (progress - 0.66) / 0.34)
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"
    readonly property string halo: fist ? "warm_halo.svg" : "halo.svg"
    readonly property string shape: fist ? "fist.svg" : "sword.svg"
    readonly property string ribbons: fist ? "warm_ribbons.svg" : "ribbons.svg"
    visible: progress > 0 && progress < 1

    Item {
        x: mote.fromX + (mote.toX - mote.fromX) * mote.flight
        y: mote.fromY + (mote.toY - mote.fromY) * mote.flight + Math.sin(mote.flight * Math.PI) * mote.arc
        scale: 0.55 + Math.min(1, mote.progress / 0.12) * 0.45
        opacity: mote.progress < 0.66 ? Math.min(1, mote.progress / 0.1) : Math.max(0, 1 - mote.impact * 5)
        rotation: mote.initialAngle * (1 - mote.flight)
        transform: Scale { xScale: mote.direction }
        Image {
            width: Math.min(310, Math.abs(mote.toX - mote.fromX) * 0.8)
            height: mote.size * 0.60
            x: -width + mote.size * 0.3; y: -height / 2
            source: mote.artRoot + mote.ribbons
            opacity: Math.min(0.86, mote.flight * 4)
            rotation: Math.sin(mote.progress * 17) * 5
        }
        Image {
            width: Math.min(250, Math.abs(mote.toX - mote.fromX) * 0.6)
            height: mote.size * 0.50
            x: -width + mote.size * 0.1; y: -height / 2
            source: mote.artRoot + mote.ribbons
            mirror: true; opacity: Math.min(0.38, mote.flight * 2)
            rotation: -Math.sin(mote.progress * 13 + 1) * 7
        }
        Image {
            width: mote.size * (1.8 + Math.sin(mote.progress * 12) * 0.12); height: width * 0.68
            x: -width / 2; y: -height / 2
            source: mote.artRoot + mote.halo; opacity: 0.48
        }
        Repeater {
            model: 2
            Image {
                required property int index
                width: mote.size; height: width * (mote.fist ? 0.75 : 0.5)
                x: -width / 2 - (index + 1) * mote.size * 0.12
                y: -height / 2 + Math.sin(mote.progress * 8 + index) * 2
                source: mote.artRoot + mote.shape
                opacity: (0.13 - index * 0.045) * Math.min(1, mote.flight * 4)
            }
        }
        Repeater {
            model: 9
            Image {
                required property int index
                readonly property real drift: (mote.progress * 1.8 + index * 0.111) % 1
                width: (index % 3 === 0 ? 17 : 10) * (0.5 + Math.sin(drift * Math.PI)); height: width
                x: -mote.size * (0.1 + drift * 1.3)
                y: Math.sin(index * 2.4 + mote.progress * 9) * mote.size * (0.1 + drift * 0.25) - height / 2
                source: mote.artRoot + mote.halo
                opacity: Math.sin(drift * Math.PI) * 0.54 * Math.min(1, mote.flight * 4)
            }
        }
        Image {
            width: mote.size; height: width * (mote.fist ? 0.75 : 0.5)
            x: -width / 2; y: -height / 2
            source: mote.artRoot + mote.shape
            opacity: mote.fist ? 0.92 : 0.76
        }
    }
    Item {
        visible: mote.showImpact && mote.progress >= 0.66
        x: mote.toX; y: mote.toY
        opacity: 1 - mote.impact
        Image {
            width: mote.size * (0.75 + mote.impact); height: width
            x: -width / 2; y: -height / 2
            source: mote.artRoot + mote.halo
            opacity: 0.65 * (1 - mote.impact)
        }
        Rectangle {
            width: mote.size * (0.14 + mote.impact * 0.85); height: width * 0.72
            x: -width / 2; y: -height / 2
            radius: width / 2; color: "transparent"
            border.color: mote.fist ? "#ffe1a0" : "#b2fff1"; border.width: 1.4
            rotation: -20; opacity: 0.65 * (1 - mote.impact)
        }
    }
}
