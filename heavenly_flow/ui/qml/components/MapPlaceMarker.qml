import QtQuick
import QtQuick.Controls

Item {
    id: root
    property string kind: "settlement"
    property string label: "Place"
    property bool selected: false
    property bool locked: false
    property bool playerHere: false
    property bool questTarget: false
    property int danger: 0
    signal clicked()

    width: 116
    height: 58

    Rectangle {
        id: badge
        anchors.horizontalCenter: parent.horizontalCenter
        width: root.selected ? 34 : 30
        height: width
        radius: width / 2
        color: root.playerHere ? "#fff0aa" : (root.kind === "danger" ? "#f3c1a8" : "#f7f0ce")
        border.width: root.selected || root.playerHere || root.questTarget ? 3 : 1
        border.color: root.questTarget ? "#d0942e" : (root.locked ? "#827a70" : (root.kind === "danger" ? "#9c3f32" : "#4c654e"))

        Canvas {
            anchors.fill: parent
            anchors.margins: 5
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = root.locked ? "#81796d" : (root.kind === "danger" ? "#91372f" : "#355945")
                ctx.fillStyle = ctx.strokeStyle
                ctx.lineWidth = 1.8
                ctx.lineJoin = "round"
                if (root.kind === "city") {
                    ctx.strokeRect(2, 9, 20, 12)
                    ctx.strokeRect(5, 4, 5, 17); ctx.strokeRect(15, 2, 5, 19)
                    ctx.fillRect(11, 14, 3, 7)
                } else if (root.kind === "settlement") {
                    ctx.beginPath(); ctx.moveTo(2, 12); ctx.lineTo(8, 6); ctx.lineTo(14, 12); ctx.lineTo(21, 5); ctx.lineTo(26, 11); ctx.stroke()
                    ctx.strokeRect(4, 12, 9, 9); ctx.strokeRect(17, 11, 8, 10)
                } else if (root.kind === "sect") {
                    ctx.beginPath(); ctx.moveTo(1, 21); ctx.lineTo(10, 8); ctx.lineTo(14, 14); ctx.lineTo(22, 3); ctx.lineTo(27, 21); ctx.stroke()
                    ctx.fillRect(8, 16, 13, 2); ctx.fillRect(11, 12, 7, 2)
                } else if (root.kind === "danger") {
                    ctx.beginPath(); ctx.moveTo(4, 22); ctx.lineTo(11, 4); ctx.lineTo(16, 15); ctx.lineTo(22, 3); ctx.lineTo(27, 22); ctx.stroke()
                    ctx.beginPath(); ctx.arc(16, 18, 2.5, 0, Math.PI * 2); ctx.fill()
                } else {
                    ctx.beginPath(); ctx.moveTo(2, 22); ctx.lineTo(12, 5); ctx.lineTo(18, 14); ctx.lineTo(25, 4); ctx.lineTo(28, 22); ctx.stroke()
                    ctx.beginPath(); ctx.arc(21, 6, 2, 0, Math.PI * 2); ctx.fill()
                }
            }
        }

        SequentialAnimation on scale {
            running: root.playerHere || root.questTarget
            loops: Animation.Infinite
            NumberAnimation { from: 0.96; to: 1.10; duration: 900; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.10; to: 0.96; duration: 900; easing.type: Easing.InOutSine }
        }
    }

    Rectangle {
        visible: root.selected || root.playerHere || root.kind === "city" || root.kind === "settlement" || root.kind === "sect" || markerMouse.containsMouse
        anchors.horizontalCenter: parent.horizontalCenter
        y: 33
        width: Math.min(112, placeLabel.implicitWidth + 12)
        height: 20
        radius: 4
        color: root.selected ? "#f4e5ad" : "#dff7f1dd"
        border.color: root.selected ? "#9c7834" : "#729484"
        Text {
            id: placeLabel
            anchors.centerIn: parent
            width: Math.min(102, implicitWidth)
            text: (root.locked ? "Locked · " : "") + root.label
            color: root.kind === "danger" ? "#7d2f2b" : "#263f38"
            font.pixelSize: 8
            font.bold: root.selected
            elide: Text.ElideRight
        }
    }

    MouseArea {
        id: markerMouse
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        hoverEnabled: true
        onClicked: root.clicked()
        ToolTip.visible: containsMouse
        ToolTip.text: root.label
    }
}
