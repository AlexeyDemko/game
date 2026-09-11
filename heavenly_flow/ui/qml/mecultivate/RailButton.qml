import QtQuick
import QtQuick.Controls

// Кнопка рельса: название, клавиша и счётчик нового. Ширина задаётся рельсом,
// поэтому длинное слово не может вытолкнуть соседей за край экрана.
Item {
    id: root

    property string label: ""
    property string hotkey: ""
    property bool active: false
    property int badge: 0

    signal triggered()

    // Ширину задаёт рельс через Column — свои горизонтальные якоря здесь только
    // мешали бы ему считать раскладку.
    width: parent ? parent.width : 130
    height: 34

    Rectangle {
        anchors.fill: parent
        radius: 3
        color: !root.enabled ? "#ddd4c2"
               : (root.active ? "#d3c6a9" : (railArea.containsMouse ? "#ded3bd" : "#eee5d3"))
        border.color: root.active ? "#a89065" : "#c9bda4"
        border.width: 1

        Label {
            anchors.left: parent.left
            anchors.leftMargin: 10
            anchors.verticalCenter: parent.verticalCenter
            text: root.label
            color: !root.enabled ? "#a09582" : (root.active ? "#4c412c" : "#5d584d")
            font.pixelSize: 11
            font.letterSpacing: 0.8
        }

        Label {
            anchors.right: parent.right
            anchors.rightMargin: 10
            anchors.verticalCenter: parent.verticalCenter
            visible: root.badge === 0 && root.hotkey !== ""
            text: root.hotkey
            color: "#9a8f7a"
            font.pixelSize: 9
        }

        Rectangle {
            anchors.right: parent.right
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            visible: root.badge > 0
            width: badgeLabel.width + 10
            height: 15
            radius: 7
            color: "#b58f48"

            Label {
                id: badgeLabel
                anchors.centerIn: parent
                text: root.badge
                color: "#fff4d7"
                font.pixelSize: 9
            }
        }

        MouseArea {
            id: railArea
            anchors.fill: parent
            hoverEnabled: true
            enabled: root.enabled
            onClicked: root.triggered()
        }
    }
}
