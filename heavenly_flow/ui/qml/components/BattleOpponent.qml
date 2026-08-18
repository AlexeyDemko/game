import QtQuick

Item {
    id: root
    property color accent: "#d48a73"
    property string name: "Spirit beast"

    implicitWidth: 105
    implicitHeight: 130

    Item {
        anchors.centerIn: parent
        width: 98
        height: 112

        // Aura and shadow keep the creature readable on the dark arena without
        // reusing the human paper-doll silhouette.
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 82
            width: 88; height: 18; radius: 9
            color: "#65101a28"
            border.color: Qt.darker(root.accent, 1.45)
        }

        Canvas {
            anchors.fill: parent
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.lineJoin = "round"
                ctx.lineCap = "round"

                // Low, four-legged spirit-beast profile with horns and tail.
                ctx.beginPath()
                ctx.moveTo(15, 72)
                ctx.quadraticCurveTo(8, 58, 18, 50)
                ctx.quadraticCurveTo(33, 35, 57, 45)
                ctx.quadraticCurveTo(73, 48, 79, 61)
                ctx.lineTo(88, 70)
                ctx.lineTo(78, 78)
                ctx.lineTo(66, 70)
                ctx.lineTo(52, 79)
                ctx.lineTo(29, 78)
                ctx.closePath()
                ctx.fillStyle = "#432d3d"
                ctx.fill()
                ctx.strokeStyle = root.accent
                ctx.lineWidth = 2
                ctx.stroke()

                ctx.beginPath()
                ctx.moveTo(70, 50); ctx.lineTo(74, 30); ctx.lineTo(80, 49)
                ctx.moveTo(78, 55); ctx.lineTo(89, 38); ctx.lineTo(87, 62)
                ctx.moveTo(19, 54); ctx.quadraticCurveTo(2, 45, 8, 30)
                ctx.stroke()

                ctx.beginPath()
                ctx.moveTo(31, 76); ctx.lineTo(27, 96)
                ctx.moveTo(47, 78); ctx.lineTo(45, 98)
                ctx.moveTo(64, 73); ctx.lineTo(68, 94)
                ctx.strokeStyle = "#b9a4a0"
                ctx.lineWidth = 4
                ctx.stroke()

                ctx.beginPath()
                ctx.arc(72, 58, 2.6, 0, Math.PI * 2)
                ctx.fillStyle = "#f2c863"
                ctx.fill()
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            text: "SPIRIT BEAST"
            color: root.accent
            font.pixelSize: 8
            font.bold: true
            font.letterSpacing: 1.2
        }

        SequentialAnimation on y {
            loops: Animation.Infinite
            NumberAnimation { from: -2; to: 2; duration: 1200; easing.type: Easing.InOutSine }
            NumberAnimation { from: 2; to: -2; duration: 1200; easing.type: Easing.InOutSine }
        }
    }
}
