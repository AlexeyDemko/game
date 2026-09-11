import QtQuick

Item {
    id: formation
    property real progress: 0
    property string kind: "triple_fist"
    property real fromX: 0
    property real toX: 0
    property real centreY: 0
    property real visualSize: 150
    property int direction: 1
    property var misses: ({})
    property int resolved: 3
    readonly property bool fists: kind === "triple_fist"
    Repeater {
        model: 3
        SpiritProjectile {
            required property int index
            objectName: "formationProjectile" + index
            progress: Math.max(0, Math.min(1, (formation.progress - index * 0.13) / 0.74))
            fromX: formation.fromX - (formation.fists ? index * formation.direction * 13 : 0)
            toX: formation.toX
            fromY: formation.centreY + (formation.fists ? (index - 1) * formation.visualSize * 0.34
                                                       : -formation.visualSize * (0.22 + index * 0.38))
            toY: formation.centreY + (index - 1) * formation.visualSize * 0.10
            size: formation.visualSize * (formation.fists ? (index === 2 ? 0.92 : 0.78) : 0.90)
            arc: formation.fists ? (index - 1) * formation.visualSize * 0.12
                                 : -formation.visualSize * (0.12 + index * 0.14)
            initialAngle: formation.fists ? 0 : (-22 + index * 18) * formation.direction
            direction: formation.direction
            fist: formation.fists
            showImpact: index < formation.resolved && !formation.misses[index]
        }
    }
}
