import QtQuick
import QtQuick.Controls

// Четыре экипированных приёма всегда видны, текущий приём выделяется.
// Пиктограммы обозначают роль, а не конкретную школу: их можно позже заменить
// готовым атласом, не меняя состояние боя или интерфейс ленты.
Item {
    id: ribbon

    property var info: ({})
    property string activeMoveId: ""
    property string activeMoveName: ""
    property bool performing: false
    property bool alignRight: false
    property bool darkScene: false
    property color accent: "#8a7f6d"

    readonly property var equipped: {
        var result = []
        var source = ribbon.info.moves || []
        for (var i = 0; i < source.length; i++) {
            if (source[i].used === true && result.length < 4) {
                result.push(source[i])
            }
        }
        return result
    }

    height: 68
    width: 230

    Label {
        id: moveName
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 22
        visible: ribbon.performing && ribbon.activeMoveName !== ""
        text: ribbon.activeMoveName
        color: ribbon.darkScene ? "#edf6f1" : "#2c2924"
        font.pixelSize: 12
        font.weight: Font.DemiBold
        horizontalAlignment: ribbon.alignRight ? Text.AlignRight : Text.AlignLeft
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    Row {
        anchors.top: moveName.bottom
        anchors.topMargin: 3
        anchors.left: ribbon.alignRight ? undefined : parent.left
        anchors.right: ribbon.alignRight ? parent.right : undefined
        spacing: 5
        layoutDirection: ribbon.alignRight ? Qt.RightToLeft : Qt.LeftToRight

        Repeater {
            model: ribbon.equipped

            Rectangle {
                id: badge
                required property var modelData
                readonly property bool active: ribbon.performing
                                               && modelData.id === ribbon.activeMoveId
                width: 38
                height: 38
                radius: 5
                color: active ? "#f8f1e4" : "#e8decc"
                border.color: active ? ribbon.accent : "#bcae97"
                border.width: active ? 2 : 1
                scale: active ? 1.09 : 1
                Behavior on scale { NumberAnimation { duration: 90 } }

                Canvas {
                    id: glyph
                    anchors.fill: parent
                    anchors.margins: 6
                    property var move: badge.modelData
                    property color ink: badge.active ? ribbon.accent : "#706657"

                    onMoveChanged: requestPaint()
                    onInkChanged: requestPaint()
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.reset()
                        ctx.strokeStyle = glyph.ink
                        ctx.fillStyle = glyph.ink
                        ctx.lineWidth = badge.active ? 2.4 : 1.8
                        ctx.lineCap = "round"
                        ctx.lineJoin = "round"
                        var row = glyph.move || ({})

                        if (row.rest === true) {
                            ctx.beginPath()
                            ctx.arc(width / 2, height / 2, 8, -2.5, 2.25)
                            ctx.stroke()
                            ctx.beginPath()
                            ctx.moveTo(6, 18)
                            ctx.lineTo(10, 17)
                            ctx.lineTo(9, 21)
                            ctx.stroke()
                        } else if (row.defense === "dodge") {
                            ctx.beginPath()
                            ctx.moveTo(4, 21)
                            ctx.quadraticCurveTo(5, 7, 22, 7)
                            ctx.moveTo(17, 3)
                            ctx.lineTo(23, 7)
                            ctx.lineTo(18, 12)
                            ctx.stroke()
                        } else if (row.id === "spirit_bell") {
                            ctx.beginPath()
                            ctx.moveTo(5, 21)
                            ctx.lineTo(7, 18)
                            ctx.lineTo(8, 9)
                            ctx.quadraticCurveTo(13, 0, 18, 9)
                            ctx.lineTo(19, 18)
                            ctx.lineTo(22, 21)
                            ctx.closePath()
                            ctx.moveTo(11, 24); ctx.lineTo(16, 24)
                            ctx.stroke()
                        } else if ((row.power || 0) <= 0) {
                            ctx.beginPath()
                            ctx.moveTo(width / 2, 3)
                            ctx.lineTo(width - 5, 7)
                            ctx.lineTo(width - 7, 17)
                            ctx.quadraticCurveTo(width / 2, height - 3, 7, 17)
                            ctx.lineTo(5, 7)
                            ctx.closePath()
                            ctx.stroke()
                            if (row.defense === "block") {
                                ctx.beginPath()
                                ctx.moveTo(9, 12); ctx.lineTo(18, 12)
                                ctx.moveTo(13, 8); ctx.lineTo(13, 17)
                                ctx.stroke()
                            }
                        } else if ((row.hits || 1) > 1) {
                            for (var i = 0; i < 3; i++) {
                                ctx.beginPath()
                                ctx.moveTo(5 + i * 6, 20)
                                ctx.lineTo(12 + i * 6, 5)
                                ctx.stroke()
                            }
                        } else if ((row.power || 0) >= 35) {
                            ctx.beginPath()
                            ctx.moveTo(width / 2, 3)
                            ctx.lineTo(width / 2, 18)
                            ctx.moveTo(7, 13)
                            ctx.lineTo(width / 2, 20)
                            ctx.lineTo(width - 7, 13)
                            ctx.moveTo(5, 23)
                            ctx.lineTo(width - 5, 23)
                            ctx.stroke()
                        } else {
                            ctx.beginPath()
                            ctx.arc(15, 11, 5, 0, Math.PI * 2)
                            ctx.moveTo(4, 20)
                            ctx.lineTo(11, 14)
                            ctx.moveTo(19, 8)
                            ctx.lineTo(24, 5)
                            ctx.moveTo(20, 12)
                            ctx.lineTo(25, 12)
                            ctx.stroke()
                        }
                    }
                }

                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 3
                    width: badge.active ? parent.width - 10 : 0
                    height: 2
                    radius: 1
                    color: ribbon.accent
                    Behavior on width { NumberAnimation { duration: 100 } }
                }

                MouseArea {
                    id: hover
                    anchors.fill: parent
                    hoverEnabled: true
                }
                ToolTip.visible: hover.containsMouse
                ToolTip.text: badge.modelData.name + "\n" + (badge.modelData.effect || "")
                ToolTip.delay: 300
            }
        }
    }
}
