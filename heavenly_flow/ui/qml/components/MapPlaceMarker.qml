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

    width: 132
    height: 72

    Rectangle {
        anchors.centerIn: inkIcon
        width: 46; height: 30; radius: 15
        visible: root.selected || root.playerHere || root.questTarget
        color: root.playerHere ? "#e9c45b55" : "transparent"
        border.width: 1
        border.color: root.questTarget ? "#b47628" : "#668f7b"
        SequentialAnimation on opacity {
            running: root.playerHere || root.questTarget
            loops: Animation.Infinite
            NumberAnimation { from: 0.35; to: 0.9; duration: 1000 }
            NumberAnimation { from: 0.9; to: 0.35; duration: 1000 }
        }
    }

    Canvas {
        id: inkIcon
        anchors.horizontalCenter: parent.horizontalCenter
        y: 0
        width: 42; height: 38
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.strokeStyle = root.locked ? "#756f65" : (root.kind === "danger" ? "#73392e" : "#304b3d")
            ctx.fillStyle = ctx.strokeStyle
            ctx.lineWidth = root.selected ? 2.4 : 1.7
            ctx.lineJoin = "round"
            if (root.kind === "city") {
                ctx.beginPath(); ctx.moveTo(2,31); ctx.lineTo(40,31); ctx.stroke()
                ctx.strokeRect(5,19,32,12); ctx.strokeRect(9,13,7,18); ctx.strokeRect(26,10,7,21)
                ctx.beginPath(); ctx.moveTo(5,19); ctx.lineTo(13,12); ctx.lineTo(20,19); ctx.lineTo(29,9); ctx.lineTo(38,19); ctx.stroke()
            } else if (root.kind === "settlement") {
                ctx.beginPath(); ctx.moveTo(2,24); ctx.lineTo(10,16); ctx.lineTo(18,24); ctx.lineTo(29,13); ctx.lineTo(40,23); ctx.stroke()
                ctx.strokeRect(5,24,13,8); ctx.strokeRect(24,22,13,10)
                ctx.beginPath(); ctx.moveTo(1,34); ctx.quadraticCurveTo(15,30,41,34); ctx.stroke()
            } else if (root.kind === "sect") {
                ctx.beginPath(); ctx.moveTo(1,32); ctx.lineTo(12,16); ctx.lineTo(18,23); ctx.lineTo(30,5); ctx.lineTo(41,32); ctx.stroke()
                ctx.fillRect(12,26,18,2); ctx.fillRect(16,21,10,2); ctx.fillRect(19,16,5,2)
            } else if (root.kind === "danger") {
                ctx.beginPath(); ctx.moveTo(1,33); ctx.lineTo(10,11); ctx.lineTo(18,25); ctx.lineTo(29,7); ctx.lineTo(41,33); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(8,30); ctx.quadraticCurveTo(20,24,35,31); ctx.stroke()
                ctx.beginPath(); ctx.arc(25,28,3,0,Math.PI*2); ctx.fill()
            } else {
                ctx.beginPath(); ctx.ellipse(21,22,16,10,0,0,Math.PI*2); ctx.stroke()
                ctx.beginPath(); ctx.ellipse(21,22,9,5,0,0,Math.PI*2); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(21,5); ctx.lineTo(21,34); ctx.stroke()
            }
        }
    }

    Rectangle {
        id: banner
        anchors.horizontalCenter: parent.horizontalCenter
        y: 38
        width: Math.min(128, placeLabel.implicitWidth + 18)
        height: 25
        radius: 2
        color: root.selected ? "#f3e5bded" : "#f5eddaDD"
        border.width: root.selected || root.playerHere || root.questTarget ? 1.5 : 1
        border.color: root.questTarget ? "#a96f25" : (root.kind === "danger" ? "#8b5548" : "#806f55")
        Text {
            id: placeLabel
            anchors.centerIn: parent
            width: Math.min(116, implicitWidth)
            text: (root.locked ? "◆ " : "") + root.label
            color: root.kind === "danger" ? "#68372f" : "#283c33"
            font.pixelSize: 9
            font.bold: root.selected || root.playerHere
            elide: Text.ElideRight
        }
    }

    Text {
        visible: root.playerHere
        anchors.horizontalCenter: parent.horizontalCenter
        y: 61
        text: "YOU"
        color: "#8b5c14"
        font.pixelSize: 7
        font.bold: true
    }

    MouseArea {
        id: markerMouse
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        hoverEnabled: true
        onClicked: root.clicked()
        ToolTip.visible: containsMouse
        ToolTip.text: root.label + " · T" + Math.max(0, root.danger)
    }
}
