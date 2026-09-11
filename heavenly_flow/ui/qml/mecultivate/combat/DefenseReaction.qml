import QtQuick

Item {
    id: reaction
    property string kind: ""
    property real amount: 0
    property real size: 150
    property int direction: 1
    property bool darkScene: false
    visible: amount > 0 && (kind === "blockHit" || kind === "dodgeHit")
    Image {
        visible: reaction.kind === "blockHit"
        x: reaction.direction * reaction.size * 0.19 - width / 2
        y: -height / 2
        width: reaction.size * 0.34; height: reaction.size * 0.48
        source: "../../../assets/mecultivate/combat/vfx/shapes/shield.svg"
        opacity: reaction.amount * 0.82
        scale: 0.85 + (1 - reaction.amount) * 0.22
    }
    Image {
        visible: reaction.kind === "blockHit"
        width: reaction.size * 0.66; height: width
        x: reaction.direction * reaction.size * 0.2 - width / 2; y: -height / 2
        source: "../../../assets/mecultivate/combat/vfx/shapes/warm_halo.svg"
        opacity: reaction.amount * 0.56
    }
    Text {
        x: -width / 2; y: -reaction.size * 0.63 - (1 - reaction.amount) * 10
        text: reaction.kind === "blockHit" ? "Блок" : "Уворот"
        color: reaction.darkScene ? "#eef8eb" : "#354c4d"
        font.pixelSize: 12; font.bold: true
        opacity: Math.min(1, reaction.amount * 2)
    }
}
