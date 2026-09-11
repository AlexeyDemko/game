import QtQuick

Item {
    id: bell
    property real progress: 0
    property real fromX: 0
    property real toX: 0
    property real centreY: 0
    property real visualSize: 150
    property int direction: 1
    property int waveCount: 3
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"
    readonly property real envelope: Math.min(1, progress / 0.18) * Math.min(1, (1 - progress) / 0.24)
    Item {
        x: bell.fromX
        y: bell.centreY - bell.visualSize * 0.82
        scale: 0.72 + Math.min(1, bell.progress / 0.22) * 0.28
        rotation: Math.sin(Math.max(0, bell.progress - 0.2) * 35) * 3 * bell.envelope
        opacity: bell.envelope
        Image {
            width: bell.visualSize * 1.8; height: width
            x: -width / 2; y: -height / 2
            source: bell.artRoot + "warm_halo.svg"; opacity: 0.36
        }
        Image {
            width: bell.visualSize * 0.95; height: width * 1.25
            x: -width / 2; y: -height / 2
            source: bell.artRoot + "bell.svg"
        }
    }
    Repeater {
        model: bell.waveCount
        Image {
            required property int index
            readonly property real wave: Math.max(0, Math.min(1, (bell.progress - 0.24 - index * 0.14) / 0.40))
            visible: wave > 0 && wave < 1
            height: bell.visualSize * (0.72 + wave * 1.20)
            width: height * 0.50
            x: bell.fromX + (bell.toX - bell.fromX) * Math.pow(wave, 0.9) - width / 2
            y: bell.centreY - bell.visualSize * 0.25 * (1 - wave) - height / 2
            source: bell.artRoot + "resonance.svg"
            mirror: bell.direction < 0
            opacity: Math.min(1, wave * 6) * Math.min(1, (1 - wave) * 5)
        }
    }
}
