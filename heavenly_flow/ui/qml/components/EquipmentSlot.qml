import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property var itemData: ({})
    signal unequipRequested(string slot)

    implicitHeight: 82
    radius: 11
    color: "#111c32"
    border.color: itemData.empty ? "#33415f" : (itemData.color || "#6f7894")
    border.width: itemData.empty ? 1 : 2

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 11
        spacing: 3

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Text {
                text: itemData.label || "Equipment"
                color: "#8190af"
                font.pixelSize: 10
                font.letterSpacing: 0.8
                Layout.fillWidth: true
            }

            Rectangle {
                id: unequipButton
                visible: !itemData.empty
                implicitWidth: 62
                implicitHeight: 23
                radius: 6
                color: unequipMouse.containsMouse ? "#35496f" : "#263858"
                border.color: "#40557d"

                Text {
                    anchors.centerIn: parent
                    text: "Unequip"
                    color: "#d9e1f2"
                    font.pixelSize: 9
                    font.weight: Font.DemiBold
                }

                MouseArea {
                    id: unequipMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.unequipRequested(itemData.slot || "")
                }
            }
        }

        Text {
            text: itemData.name || "Empty"
            color: itemData.empty ? "#66728e" : (itemData.color || "#ffffff")
            font.pixelSize: 12
            font.weight: Font.DemiBold
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Text {
            text: itemData.effect || ""
            color: "#8f9ab5"
            font.pixelSize: 9
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
    }
}
