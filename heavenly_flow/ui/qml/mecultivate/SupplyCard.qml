import QtQuick
import QtQuick.Controls

// Хозяйственная карточка одного места. Не таблица рынка: здесь видно только
// то, что лежит под рукой, чьё оно и почему стоит столько.
Item {
    id: card

    property var economy: ({})
    readonly property var rows: card.economy.rows || []
    readonly property var order: card.economy.order || ({})
    readonly property var offer: card.economy.orderOffer || ({})
    readonly property bool hasEconomy: (card.economy.placeId || "") !== ""
    property bool open: true

    implicitHeight: shell.height
    visible: card.hasEconomy

    function reasonLine(reasons) {
        // «Спрашивают больше, чем лежит +31%» — это строка отчёта, а не речь
        // человека за прилавком. Сначала что с ценой, потом почему.
        var parts = [];
        for (var i = 0; i < reasons.length; ++i) {
            var row = reasons[i];
            if (row.delta === 0)
                continue;
            var word = row.delta > 0 ? "дороже на " : "дешевле на ";
            parts.push(word + Math.abs(row.delta) + "% — " + row.text);
        }
        return parts.join(";  ");
    }

    Rectangle {
        id: shell
        width: parent.width
        height: body.height + 20
        color: "#efe7d6"
        border.color: "#a89065"
        border.width: 1
        radius: 2

        Column {
            id: body
            x: 12
            y: 10
            width: parent.width - 24
            spacing: 7

            Row {
                width: parent.width
                spacing: 8
                Label {
                    text: "ХОЗЯЙСТВО"
                    color: "#80652f"
                    font.pixelSize: 10
                    font.letterSpacing: 1.5
                }
                Item { width: parent.width - 150; height: 1 }
                Label {
                    text: card.open ? "свернуть" : "развернуть"
                    color: "#7a6a4c"
                    font.pixelSize: 10
                    MouseArea {
                        anchors.fill: parent
                        anchors.margins: -6
                        onClicked: card.open = !card.open
                    }
                }
            }

            Label {
                width: parent.width
                visible: card.open && !card.economy.knowsRhythm
                text: "Сроки пополнения станут известны, когда ты здесь поработаешь."
                color: "#7a6a4c"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Repeater {
                model: card.open ? card.rows : []
                delegate: Column {
                    required property var modelData
                    width: body.width
                    spacing: 3

                    Rectangle { width: parent.width; height: 1; color: "#ddd2b8" }

                    Row {
                        width: parent.width
                        spacing: 6
                        Label {
                            text: modelData.name
                            color: "#30453f"
                            font.pixelSize: 14
                            font.family: "Georgia"
                        }
                        Label {
                            text: modelData.shortage ? "· пусто" : ""
                            color: "#8c3a2f"
                            font.pixelSize: 12
                        }
                    }

                    Label {
                        width: parent.width
                        text: modelData.source + " · " + modelData.owner
                        color: "#665f53"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }

                    Label {
                        width: parent.width
                        text: {
                            var line = "свободно " + (modelData.freeLabel || modelData.free);
                            if (modelData.reserved > 0)
                                line += " · отложено " + (modelData.reservedLabel || modelData.reserved);
                            if (modelData.carried > 0)
                                line += " · с собой " + modelData.carried;
                            return line;
                        }
                        color: "#4a5a52"
                        font.pixelSize: 12
                    }

                    Label {
                        width: parent.width
                        text: modelData.restockIn >= 0
                              ? ("следующее пополнение через " + modelData.restockIn + " дн.")
                              : "срок пополнения неизвестен"
                        color: "#7a6a4c"
                        font.pixelSize: 11
                    }

                    Label {
                        width: parent.width
                        visible: modelData.forSale
                        text: "цена " + modelData.price + " припасов за "
                              + (modelData.unitAcc || modelData.unit)
                              + " (обычно " + modelData.basePrice + ")"
                        color: "#4a5a52"
                        font.pixelSize: 12
                    }
                    Label {
                        width: parent.width
                        visible: modelData.forSale && modelData.priceReasons.length > 0
                        text: card.reasonLine(modelData.priceReasons)
                        color: "#7a6a4c"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }

                    Label {
                        width: parent.width
                        visible: modelData.shortage
                        text: modelData.shortageNote + " " + modelData.alternative
                        color: "#8c3a2f"
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                    }

                    Row {
                        spacing: 6
                        Button {
                            visible: modelData.forSale && !modelData.refused && modelData.free > 0
                            text: "КУПИТЬ 1"
                            enabled: card.economy.supplies >= modelData.price
                            onClicked: mecultivateBridge.buySupply(modelData.resourceId, 1)
                        }
                        Button {
                            visible: modelData.needsHere && modelData.carried > 0
                            text: "ОТДАТЬ " + modelData.carried
                            onClicked: mecultivateBridge.deliverSupply(modelData.resourceId)
                        }
                        Label {
                            visible: modelData.refused
                            text: "тебе здесь не продадут"
                            color: "#8c3a2f"
                            font.pixelSize: 11
                        }
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 1
                color: "#ddd2b8"
                visible: card.open
            }

            Column {
                width: parent.width
                spacing: 3
                visible: card.open && (card.order.here === true
                                       || (card.offer.placeId || "") === (card.economy.placeId || ""))

                Label {
                    text: "ПОДРЯД"
                    color: "#80652f"
                    font.pixelSize: 10
                    font.letterSpacing: 1.5
                }
                Label {
                    width: parent.width
                    visible: card.order.here === true
                    text: card.order.producerName + " откладывает "
                          + card.order.unitsPerCycle + " за " + card.order.cycleDays
                          + " дн. Готово: " + card.order.accrued + " из " + card.order.cap + "."
                    color: "#4a5a52"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    visible: card.order.here !== true && !card.offer.available
                    text: card.offer.reason || ""
                    color: "#7a6a4c"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    visible: card.order.here !== true && card.offer.available === true
                    text: "Работу, доказанную руками, можно отдать на сторону: "
                          + card.offer.producerName + " будет откладывать долю без тебя."
                    color: "#4a5a52"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                Row {
                    spacing: 6
                    Button {
                        visible: card.order.here !== true && card.offer.available === true
                        text: "ДОГОВОРИТЬСЯ"
                        onClicked: mecultivateBridge.placeStandingOrder()
                    }
                    Button {
                        visible: card.order.here === true && card.order.accrued > 0
                        text: "ЗАБРАТЬ " + card.order.accrued
                        onClicked: mecultivateBridge.collectStandingOrder()
                    }
                    Button {
                        visible: card.order.here === true
                        text: "ОТКАЗАТЬСЯ"
                        onClicked: mecultivateBridge.cancelStandingOrder()
                    }
                }
            }
        }
    }
}
