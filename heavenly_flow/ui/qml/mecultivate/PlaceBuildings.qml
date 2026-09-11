import QtQuick
import QtQuick.Controls

// Дома места. Раньше дела лежали точками по картинке: точек бывало одна-две,
// ложились они по фиксированной сетке и висели криво. Дом — это адрес: у него
// есть имя, и внутри лежит то, что в таком доме и должно лежать.
Item {
    id: root

    property var rows: []
    property var shop: ({})
    property string openId: ""
    // Идущее дело и выбранная строка приходят со страницы места.
    property var action: ({})
    property string selectedId: ""

    signal chosen(string activityId)
    signal picked(string activityId)

    readonly property var openRow: {
        for (var i = 0; i < root.rows.length; ++i) {
            if (root.rows[i].id === root.openId)
                return root.rows[i];
        }
        return null;
    }

    function close() { root.openId = ""; }

    Flow {
        id: doors
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        spacing: 10

        Repeater {
            model: root.rows
            delegate: Rectangle {
                required property var modelData
                width: Math.max(168, (doors.width - doors.spacing * 3) / 4)
                height: 86
                radius: 3
                color: root.openId === modelData.id ? "#e2ece2"
                       : (door.containsMouse ? "#f2ecdd" : "#efe7d6")
                border.color: root.openId === modelData.id ? "#5d8e82" : "#bca984"
                border.width: 1

                Column {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 4

                    Label {
                        width: parent.width
                        text: modelData.name || ""
                        color: "#30453f"
                        font.pixelSize: 14
                        font.family: "Georgia"
                        elide: Text.ElideRight
                    }
                    Label {
                        width: parent.width
                        text: modelData.line || ""
                        color: "#6d6455"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }
                }

                // Сколько дверей открыто прямо сейчас. Закрытые не объясняются
                // здесь: за причиной заходят внутрь.
                Label {
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: 8
                    text: (modelData.open || 0) > 0 ? "· " + modelData.open : ""
                    color: "#5d8e82"
                    font.pixelSize: 11
                }

                MouseArea {
                    id: door
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: root.openId = (root.openId === modelData.id
                                              ? "" : modelData.id)
                }
            }
        }
    }

    // Внутренность дома выезжает над сценой, а не открывает новый экран:
    // место должно оставаться видимым, пока ты в нём ходишь.
    // Внутренность дома не должна расползаться на всю сцену: она открывается
    // над своей дверью и ровно такой ширины, чтобы её можно было прочитать.
    Rectangle {
        id: inside
        visible: root.openRow !== null
        anchors.left: parent.left
        anchors.bottom: doors.top
        anchors.bottomMargin: 10
        width: Math.min(660, parent.width)
        // Высота ограничена сценой; содержимое прокручивается внутри.
        height: Math.min(parent.height - doors.height - 22,
                         insideHeader.height + insideBody.height + 34)
        radius: 3
        color: "#f4eee0"
        border.color: "#a89065"
        border.width: 1
        clip: true

        // Заголовок стоит на месте: закрыть дом можно всегда, сколько бы дел
        // в нём ни лежало.
        Row {
            id: insideHeader
            x: 14
            y: 13
            width: parent.width - 28
            Label {
                width: parent.width - 34
                text: root.openRow ? (root.openRow.name || "").toUpperCase() : ""
                color: "#80652f"
                font.pixelSize: 10
                font.letterSpacing: 1.5
            }
            Label {
                text: "×"
                color: "#8a7f6d"
                font.pixelSize: 16
                MouseArea {
                    anchors.fill: parent
                    anchors.margins: -8
                    onClicked: root.close()
                }
            }
        }

        // Раньше здесь стоял обычный Column под `clip`: всё, что не влезло,
        // просто пропадало, и добраться до него было нельзя.
        Flickable {
            id: insideScroll
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: insideHeader.bottom
            anchors.bottom: parent.bottom
            anchors.topMargin: 8
            anchors.leftMargin: 14
            anchors.rightMargin: 14
            anchors.bottomMargin: 13
            contentHeight: insideBody.height
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            Column {
                id: insideBody
                width: parent.width
                spacing: 8

                ShopPanel {
                    visible: root.openRow !== null && root.openRow.panel === "shop"
                    width: parent.width
                    shelfData: root.shop
                }

                Label {
                    width: parent.width
                    visible: root.openRow !== null
                             && (root.openRow.activities || []).length === 0
                             && root.openRow.panel === ""
                    text: "Сюда пока незачем заходить."
                    color: "#6d6455"
                    font.pixelSize: 11
                }

                Repeater {
                    model: root.openRow ? (root.openRow.activities || []) : []
                    delegate: ActivityCard {
                        required property var modelData
                        width: insideBody.width
                        activity: modelData
                        running: modelData.running === true
                        selected: root.selectedId === modelData.id
                        progress: modelData.running === true
                                  ? (root.action.progress || 0) : 0
                        phaseKey: modelData.running === true
                                  ? (root.action.phaseKey || "") : ""
                        paused: root.action.paused === true
                        onChosen: function(activityId) { root.chosen(activityId); }
                        onPicked: function(activityId) { root.picked(activityId); }
                    }
                }
            }
        }
    }
}
