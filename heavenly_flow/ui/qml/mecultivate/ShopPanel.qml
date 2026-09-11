import QtQuick
import QtQuick.Controls

// Лавка: полка, строка «что это делает», цена. Больше ничего.
//
// Раньше одна и та же мысль «отдать припасы и получить вещь» была рассказана
// тремя интерфейсами: руководства — занятиями, сырьё — кнопкой в досье
// хозяйства, короба — подработкой на двадцать шесть дней. Здесь одна полка и
// одна строка на товар.
Item {
    id: shop

    property var shelfData: ({})
    readonly property var shelves: shop.shelfData.shelves || []
    readonly property var goods: shop.shelfData.goods || []
    property int shelf: 0

    readonly property string currentShelf: shop.shelves.length > shop.shelf
                                           ? shop.shelves[shop.shelf] : ""

    implicitHeight: body.height
    visible: (shop.shelfData.placeId || "") !== ""

    function onShelf() {
        var rows = [];
        for (var i = 0; i < shop.goods.length; ++i) {
            if (shop.goods[i].shelf === shop.currentShelf)
                rows.push(shop.goods[i]);
        }
        return rows;
    }

    Column {
        id: body
        width: parent.width
        spacing: 7

        Label {
            width: parent.width
            text: shop.shelfData.line || ""
            color: "#6d6455"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }

        Row {
            spacing: 5
            visible: shop.shelves.length > 1
            Repeater {
                model: shop.shelves
                delegate: Button {
                    required property int index
                    required property string modelData
                    text: modelData
                    checkable: true
                    checked: shop.shelf === index
                    onClicked: shop.shelf = index
                }
            }
        }

        Repeater {
            model: shop.onShelf()
            delegate: Rectangle {
                required property var modelData
                width: body.width
                implicitHeight: goodBody.height + 16
                radius: 3
                color: modelData.bought ? "#e6e2d3" : "#f6f1e5"
                border.color: "#cabfa9"
                border.width: 1
                opacity: modelData.bought ? 0.6 : 1.0

                // Цена и кнопка прибиты к правому краю, имя и строка занимают
                // остаток. Ручной распорке всегда не хватало ширины, и кнопка
                // уезжала за край карточки.
                Column {
                    id: goodBody
                    x: 10
                    y: 8
                    width: parent.width - 20 - priceBlock.width - 10
                    spacing: 3

                    Label {
                        width: parent.width
                        text: modelData.name
                        color: "#30453f"
                        font.pixelSize: 13
                        font.family: "Georgia"
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        text: modelData.line
                        color: "#6d6455"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }
                }

                Row {
                    id: priceBlock
                    anchors.right: parent.right
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8

                    Label {
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData.bought ? "куплено"
                                               : modelData.price + " прип."
                        color: modelData.bought ? "#8a7f6d"
                               : (modelData.afford ? "#6c6252" : "#8c3a2f")
                        font.pixelSize: 11
                    }
                    Button {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !modelData.bought
                        width: 76
                        height: 30
                        text: "ВЗЯТЬ"
                        enabled: modelData.afford
                        onClicked: mecultivateBridge.buyGood(modelData.id)
                    }
                }
            }
        }
    }
}
