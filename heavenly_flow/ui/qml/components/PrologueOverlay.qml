import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property var prologue: ({})
    signal choiceSelected(string choiceId)
    signal skipSelected(string factId)

    color: "#dd171712"

    MouseArea { anchors.fill: parent }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 90, 880)
        height: Math.min(parent.height - 80, 690)
        radius: 5
        color: "#f1e7d1"
        border.width: 2
        border.color: "#806d50"

        Rectangle { anchors.fill: parent; anchors.margins: 8; color: "transparent"; border.color: "#b7a27c"; border.width: 1 }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 34
            spacing: 13

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: root.prologue.subtitle || ""
                color: "#8c6447"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.3
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: root.prologue.title || ""
                color: "#302d27"; font.pixelSize: 28; font.family: "Georgia"; font.weight: Font.DemiBold
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#b8a582" }
            Text {
                Layout.fillWidth: true
                Layout.preferredHeight: 88
                text: root.prologue.body || ""
                color: "#514b3f"; font.pixelSize: 14; font.family: "Georgia"
                wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            }

            Repeater {
                model: root.prologue.choices || []
                delegate: Button {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: 72
                    background: Rectangle {
                        radius: 3
                        color: parent.hovered ? "#e1d1ae" : "#eae0c9"
                        border.color: parent.hovered ? "#8b6d3d" : "#ad9974"
                    }
                    contentItem: Column {
                        leftPadding: 16; rightPadding: 16; spacing: 5
                        Text { width: parent.width - 32; text: modelData.label; color: "#3d382f"; font.pixelSize: 13; font.bold: true; elide: Text.ElideRight }
                        Text { width: parent.width - 32; text: modelData.description; color: "#746956"; font.pixelSize: 10; wrapMode: Text.WordWrap }
                    }
                    onClicked: root.choiceSelected(modelData.id)
                }
            }

            Item { Layout.fillHeight: true }

            ColumnLayout {
                visible: root.prologue.canSkip === true
                Layout.fillWidth: true
                spacing: 5
                Text { Layout.alignment: Qt.AlignHCenter; text: "Пропустить сцену, но явно выбрать, что пережило разлом:"; color: "#80735f"; font.pixelSize: 9 }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; spacing: 8
                    Button { text: "Пластина"; onClicked: root.skipSelected("save_slate") }
                    Button { text: "Травница"; onClicked: root.skipSelected("save_herbalist") }
                    Button { text: "Распорка"; onClicked: root.skipSelected("save_brace") }
                }
            }

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "Сцена " + (Number(root.prologue.stage || 0) + 1) + " / 4  ·  выбор изменяет мир, а не выдаёт бонус характеристики"
                color: "#8d806a"; font.pixelSize: 8
            }
        }
    }
}
