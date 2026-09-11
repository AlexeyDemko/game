import QtQuick

// Each technique has one readable form. Cached SVG materials move, close or fall;
// no scene-sized repaint, glyph labels or new character frames are required.
Item {
    id: cast
    objectName: "cultivationEffect"
    property string kind: "binding"
    property real progress: 0
    property real fromX: 0
    property real toX: 0
    property real centreY: 0
    property real size: 150
    property int direction: 1
    property int pulse: 0
    property bool missed: false
    readonly property real charge: Math.min(1, progress / 0.22)
    readonly property real travel: Math.pow(Math.max(0, Math.min(1, (progress - 0.16) / 0.50)), 1.35)
    readonly property real fall: Math.pow(Math.max(0, Math.min(1, (progress - 0.32) / 0.34)), 2)
    readonly property real tail: Math.max(0, (progress - 0.66) / 0.34)
    readonly property real envelope: Math.min(1, progress / 0.12) * Math.max(0, 1 - tail)
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"
    opacity: envelope

    Item {
        visible: cast.kind === "binding"
        x: cast.fromX + (cast.toX - cast.fromX) * cast.travel
        y: cast.centreY
        Image {
            width: cast.size * 1.55; height: width
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "warm_halo.svg"
            opacity: 0.20 + cast.travel * 0.18
        }
        Repeater {
            model: 3
            Image {
                required property int index
                width: cast.size * (1.0 - cast.travel * 0.36 + cast.tail * 0.28)
                height: width * 0.50
                x: -width / 2
                y: (index - 1) * cast.size * 0.24 - height / 2
                rotation: (index - 1) * (24 - cast.travel * 16)
                scale: 0.6 + cast.charge * 0.4
                source: cast.artRoot + "binding_ring.svg"
                opacity: 0.92 - index * 0.1
            }
        }
    }

    Item {
        visible: cast.kind === "mountain"
        x: cast.toX
        y: cast.centreY - cast.size * (1.36 - cast.fall * 1.52)
        scale: 0.66 + cast.charge * 0.34 + cast.tail * 0.12
        Image {
            width: cast.size * 2.2; height: width
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "warm_halo.svg"; opacity: 0.42
        }
        Repeater {
            model: 2
            Image {
                required property int index
                width: cast.size * 1.10; height: width * 1.17
                x: -width / 2; y: -height / 2 - (index + 1) * cast.size * cast.fall * 0.24
                source: cast.artRoot + "mountain_seal.svg"
                opacity: (0.16 - index * 0.05) * cast.fall
            }
        }
        Image {
            width: cast.size * 1.10; height: width * 1.17
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "mountain_seal.svg"; opacity: 0.87
        }
    }

    Item {
        visible: cast.kind === "gate"
        x: cast.toX; y: cast.centreY
        transform: Scale { xScale: 0.60 + cast.charge * 0.40 - cast.travel * 0.66 }
        Image {
            width: cast.size * 1.6; height: cast.size * 2.4
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "halo.svg"; opacity: 0.48
        }
        Image {
            width: cast.size * 1.02; height: width * 1.6
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "gate_frame.svg"
            opacity: 0.65 + cast.travel * 0.3
        }
        Repeater {
            model: 6
            Image {
                required property int index
                readonly property real drift: (cast.progress * 1.6 + index / 6) % 1
                width: 12; height: width
                x: Math.sin(index * 2.4) * cast.size * 0.4 * (1 - drift) - width / 2
                y: cast.size * (0.65 - drift * 1.3) - height / 2
                source: cast.artRoot + "halo.svg"
                opacity: Math.sin(drift * Math.PI) * 0.7
            }
        }
    }

    Item {
        visible: cast.kind === "claw"
        x: cast.fromX + (cast.toX - cast.fromX) * cast.travel
        y: cast.centreY
        transform: Scale { xScale: cast.direction }
        Image {
            width: cast.size * 1.8; height: width
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "blood_halo.svg"; opacity: 0.48
        }
        Repeater {
            model: 3
            Image {
                required property int index
                width: cast.size * (1.05 - index * 0.12); height: width
                x: -width / 2 + (index - 1) * cast.size * 0.11
                y: -height / 2 + (index - 1) * cast.size * 0.12
                rotation: -36 + index * 13 + cast.travel * 58
                scale: 0.5 + cast.charge * 0.5 + cast.tail * 0.25
                source: cast.artRoot + "blood_crescent.svg"; opacity: 0.88 - index * 0.12
            }
        }
    }

    Item {
        visible: cast.kind === "blood_lash"
        x: cast.fromX; y: cast.centreY
        transform: Scale { xScale: cast.direction }
        readonly property real span: Math.abs(cast.toX - cast.fromX)
        Item {
            width: parent.span * Math.min(1, cast.travel * 1.04)
            height: cast.size * 1.5
            y: -height / 2
            clip: true
            Repeater {
                model: 2
                Image {
                    required property int index
                    width: Math.abs(cast.toX - cast.fromX) + 12; height: cast.size * 1.35
                    y: (parent.height - height) / 2 + index * 8
                    source: cast.artRoot + "blood_ribbon.svg"
                    mirror: false
                    transform: Scale { origin.y: cast.size * 0.67; yScale: (cast.pulse % 2 === 0 ? 1 : -1) * (0.75 + cast.charge * 0.25 - cast.tail * 0.22) }
                    opacity: index === 0 ? 0.96 : 0.22
                }
            }
        }
        Image {
            width: cast.size * 0.65; height: width
            x: parent.span * cast.travel - width / 2; y: -height / 2
            source: cast.artRoot + "blood_halo.svg"; opacity: 0.58
        }
    }

    Item {
        visible: cast.kind === "blood_dash"
        x: cast.fromX + (cast.toX - cast.fromX) * cast.travel
        y: cast.centreY
        transform: Scale { xScale: cast.direction }
        Image {
            width: cast.size * 1.9; height: cast.size * 0.65
            x: -width * 0.7; y: -height / 2
            source: cast.artRoot + "blood_halo.svg"; opacity: 0.64
        }
        Repeater {
            model: 3
            Image {
                required property int index
                width: cast.size * (1.15 - index * 0.15); height: width * 0.4
                x: -width / 2 - index * cast.size * 0.28
                y: -height / 2
                source: cast.artRoot + "blood_spear.svg"
                opacity: index === 0 ? 0.95 : 0.25 / index
            }
        }
    }

    Item {
        visible: cast.kind === "verdict"
        x: cast.toX + cast.direction * cast.size * 0.18 * (1 - cast.fall)
        y: cast.centreY - cast.size * (1.30 - cast.fall * 1.25)
        rotation: 90 + cast.direction * (12 - cast.fall * 12)
        scale: 0.6 + cast.charge * 0.4
        Image {
            width: cast.size * 2.1; height: width * 0.65
            x: -width / 2; y: -height / 2
            source: cast.artRoot + "blood_halo.svg"; opacity: 0.64
        }
        Repeater {
            model: 3
            Image {
                required property int index
                width: cast.size * 1.7; height: width * 0.4
                x: -width / 2 - index * cast.size * cast.fall * 0.22
                y: -height / 2 + (index === 1 ? -1 : 1) * index * cast.size * 0.04
                source: cast.artRoot + "blood_spear.svg"
                opacity: index === 0 ? 0.95 : 0.18 / index
            }
        }
    }
}
