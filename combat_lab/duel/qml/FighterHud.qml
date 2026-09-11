import QtQuick
import QtQuick.Controls

Rectangle {
    id: hud
    property var info: ({})
    property real hp: 0
    property real breath: 0
    property real resource: 0
    property real shieldPoints: 0
    property bool preview: false
    property bool darkScene: false
    property string defense: ""
    property int defenseCharges: 0
    width: 202; height: 84
    radius: 6
    color: darkScene ? "#dc172d36" : "#deeee5d3"
    border.color: darkScene ? "#507184" : "#b7ae97"
    readonly property color textInk: darkScene ? "#edf6f1" : "#383e37"
    readonly property color mutedInk: darkScene ? "#adc6c8" : "#67726b"

    function share(value, maximum) { return Math.max(0, Math.min(1, value / Math.max(1, maximum || 1))) }
    Text {
        x: 10; y: -17
        visible: hud.defenseCharges > 0 && !hud.preview
        text: (hud.defense === "block" ? "Блок ×" : "Уворот ×") + hud.defenseCharges
        color: hud.darkScene ? "#eef8eb" : "#354c4d"; font.pixelSize: 11
    }

    component Bar: Rectangle {
        property real fraction: 0
        property color fill: "#b97261"
        height: 5; radius: 2
        color: hud.darkScene ? "#4c6270" : "#c4c4b4"
        Rectangle {
            width: parent.width * parent.fraction; height: parent.height
            radius: parent.radius; color: parent.fill
            Behavior on width { NumberAnimation { duration: 120 } }
        }
    }
    Text {
        x: 10; y: 7; width: parent.width * 0.56
        text: hud.info.name || ""
        color: hud.textInk; font.pixelSize: 11; elide: Text.ElideRight
    }
    Text {
        anchors.right: parent.right; anchors.rightMargin: 10; y: 8
        text: Math.max(0, hud.hp).toFixed(0) + " / " + (hud.info.hp || 0)
        color: hud.textInk; font.pixelSize: 10
    }
    Bar {
        x: 10; y: 24; width: parent.width - 20; height: 6
        fraction: hud.share(hud.hp, hud.info.hp)
        fill: "#bb7160"
    }
    Text {
        x: 10; y: 35; width: (parent.width - 26) / 2
        text: "Дых. " + Math.max(0, hud.breath).toFixed(0)
        color: hud.mutedInk; font.pixelSize: 9; elide: Text.ElideRight
    }
    Text {
        x: parent.width / 2 + 3; y: 35; width: (parent.width - 26) / 2
        text: (hud.info.resourceName || "Ресурс") + " " + Math.max(0, hud.resource).toFixed(0)
        color: hud.mutedInk; font.pixelSize: 9; elide: Text.ElideRight
    }
    Bar {
        x: 10; y: 50; width: (parent.width - 26) / 2; height: 3
        fraction: hud.share(hud.breath, hud.info.breath); fill: "#82b5c4"
    }
    Bar {
        x: parent.width / 2 + 3; y: 50; width: (parent.width - 26) / 2; height: 3
        fraction: hud.share(hud.resource, hud.info.resourceCap); fill: "#d3b267"
    }
    Text {
        x: 10; y: 62
        text: hud.preview ? "Щит · проба" : "Щит"
        color: hud.shieldPoints > 0 ? hud.textInk : hud.mutedInk
        font.pixelSize: 9
    }
    Bar {
        x: 76; y: 66; width: parent.width - 118; height: 4
        fraction: hud.share(hud.shieldPoints, Math.max(28, hud.shieldPoints))
        fill: "#77cbb5"
    }
    Text {
        anchors.right: parent.right; anchors.rightMargin: 10; y: 61
        text: hud.shieldPoints > 0 ? hud.shieldPoints.toFixed(1) : "—"
        color: hud.shieldPoints > 0 ? hud.textInk : hud.mutedInk
        font.pixelSize: 10
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.NoButton
        hoverEnabled: true
        ToolTip.visible: containsMouse
        ToolTip.text: "Щит — добавочная защита от приёмов. Снижает часть урона; расходуется при ударах и между обменами. Базовая защита тела в эти очки не входит."
    }
}
