import QtQuick
import QtQuick.Controls

// Personal actions are grouped by intent.  A category shows everything the
// hero can actually start in it: hiding the fourth card behind a hard cap
// simply lost it, because there was no other way to reach it.
Item {
    id: root

    property var rows: []
    // Куда ведёт ближайший шаг к первому бою. Пустой список источников без
    // этой строки не объяснял игроку ничего.
    property var firstFight: ({})
    // Идущее дело и выбранная строка приходят сверху: карточка не решает
    // этого сама, иначе два списка спорили бы о выделении.
    property var action: ({})
    property string selectedId: ""
    signal picked(string activityId)
    property string selectedCategory: ""
    signal chosen(string activityId)

    readonly property var categories: {
        var result = [];
        for (var index = 0; index < root.rows.length; ++index) {
            var name = root.rows[index].category || "Практика";
            if (result.indexOf(name) < 0)
                result.push(name);
        }
        return result;
    }

    function activeCategory() {
        if (root.categories.indexOf(root.selectedCategory) >= 0)
            return root.selectedCategory;
        return root.categories.length > 0 ? root.categories[0] : "";
    }

    function countIn(category) {
        var total = 0;
        for (var index = 0; index < root.rows.length; ++index) {
            if ((root.rows[index].category || "Практика") === category)
                total += 1;
        }
        return total;
    }

    function visibleRows() {
        var result = [];
        var category = root.activeCategory();
        for (var index = 0; index < root.rows.length; ++index) {
            if ((root.rows[index].category || "Практика") === category)
                result.push(root.rows[index]);
        }
        return result;
    }

    Column {
        anchors.fill: parent
        spacing: 12

        Column {
            width: parent.width
            spacing: 4

            Label {
                text: "ЛИЧНАЯ ПРАКТИКА"
                color: "#80652f"
                font.pixelSize: 10
                font.letterSpacing: 1.5
            }
            Label {
                width: parent.width
                visible: root.firstFight.line !== undefined && root.firstFight.line !== ""
                text: root.firstFight.line || ""
                color: root.firstFight.ready ? "#3f6f61" : "#80652f"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }
            Label {
                width: parent.width
                text: "Выбери, что развивать сейчас. Местные поручения остаются во вкладке «Место»."
                color: "#665f53"
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
        }

        Flow {
            id: categoryRow
            width: parent.width
            spacing: 7

            Repeater {
                model: root.categories
                delegate: Button {
                    required property string modelData
                    checkable: true
                    checked: root.activeCategory() === modelData
                    text: modelData.toUpperCase() + " · " + root.countIn(modelData)
                    onClicked: root.selectedCategory = modelData
                }
            }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: "#c9bda4"
        }

        Flickable {
            width: parent.width
            height: parent.height - y
            contentHeight: cards.height
            clip: true

            Column {
                id: cards
                width: parent.width
                spacing: 9

                Repeater {
                    model: root.visibleRows()
                    delegate: ActivityCard {
                        required property var modelData
                        width: cards.width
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

                Label {
                    width: parent.width
                    visible: root.visibleRows().length === 0
                    text: "В этой категории пока ничего не освоено."
                    color: "#786d5c"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
}
