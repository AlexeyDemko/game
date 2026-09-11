import QtQuick
import QtQuick.Controls

// IR4: немодальная подача событий на странице занятия.
//
// Здесь два разных вида содержания, и они намеренно выглядят по-разному.
// Открытая возможность — это предложение с ценой и кнопкой: она ждёт
// объявленное число дней и ничего не отменяет. Короткая запись — это
// наблюдение: у неё нет кнопки, потому что отвечать на неё нечем.
//
// Ничто здесь не открывает окон и не останавливает время.
Column {
    id: root

    property var situations: ({})
    readonly property var offers: situations.offers || []
    readonly property var records: situations.records || []
    readonly property bool hasContent: offers.length > 0 || records.length > 0

    spacing: 12
    visible: root.hasContent

    Label {
        width: parent.width
        visible: root.offers.length > 0
        text: "МОЖНО СЕЙЧАС"
        color: "#8c7751"
        font.pixelSize: 10
        font.letterSpacing: 1.2
    }

    Repeater {
        model: root.offers
        delegate: Rectangle {
            required property var modelData
            width: root.width
            height: offerBody.implicitHeight + 24
            color: "#efe7d4"
            radius: 6
            border.color: "#c5b18a"

            Column {
                id: offerBody
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 12
                spacing: 6

                Label {
                    width: parent.width
                    text: modelData.title || ""
                    color: "#304f46"
                    font.family: "Georgia"
                    font.pixelSize: 16
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    text: modelData.text || ""
                    color: "#665f53"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    text: modelData.hint || ""
                    color: "#80652f"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    text: "Открыто до " + (modelData.until || 0) + "-го дня. Занятие не прервётся."
                    color: "#8c7751"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                NavButton {
                    objectName: "takeOffer_" + (modelData.id || "")
                    text: modelData.label || "Взять"
                    enabled: modelData.available === true
                    onClicked: mecultivateBridge.takeOffer(modelData.id)
                }
            }
        }
    }

    Label {
        width: parent.width
        visible: root.records.length > 0
        text: "ПОСЛЕДНЕЕ"
        color: "#8c7751"
        font.pixelSize: 10
        font.letterSpacing: 1.2
    }

    Repeater {
        model: root.records
        delegate: Column {
            required property var modelData
            width: root.width
            spacing: 2

            Label {
                width: parent.width
                text: "День " + (modelData.day || 0) + " · " + (modelData.title || "")
                color: "#597265"
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
            Label {
                width: parent.width
                text: modelData.note || ""
                color: "#766b58"
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
        }
    }
}
