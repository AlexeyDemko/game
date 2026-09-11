import QtQuick
import QtQuick.Controls

// Что можно сделать руками. Пять строк и одна кнопка.
//
// Прежнее досье вываливало пятнадцать строк подряд: проценты четырёх исходов,
// сложность рецепта, поправку станции, «руки помнят 0 из 5», семь кнопок
// режимов и форм. Игрок не понял ни одной строки — и был прав, потому что
// половина из них была отладкой, а не интерфейсом.
//
// Числа никуда не делись: они живут за «иначе…», куда заходят те, кому нужно
// точно. По умолчанию видно только то, что решает: что делаешь, чего не
// хватает, чем это кончится и сколько стоит.
Item {
    id: dossier

    property var craft: ({})
    readonly property var recipes: dossier.craft.recipes || []
    readonly property var unknown: dossier.craft.unknownHere || []
    readonly property var process: dossier.craft.process || ({})
    readonly property var items: dossier.craft.items || []
    readonly property bool hasCraft: (dossier.craft.placeId || "") !== ""
    readonly property bool busy: (dossier.process.recipeId || "") !== ""

    property int picked: 0
    property string mode: "safe"
    property string form: "hand"
    property var chosenSubstitutes: []
    property bool detailed: false

    readonly property var current: dossier.recipes.length > dossier.picked
                                   ? dossier.recipes[dossier.picked] : ({})

    implicitHeight: shell.height
    visible: dossier.hasCraft && (dossier.recipes.length > 0
                                  || dossier.unknown.length > 0
                                  || dossier.items.length > 0)

    function plan() {
        if ((dossier.current.recipeId || "") === "")
            return ({});
        return mecultivateBridge.craftPlan(dossier.current.recipeId, dossier.mode,
                                           dossier.chosenSubstitutes, dossier.form);
    }

    // Один вывод вместо четырёх процентов. Игроку нужно решение, а не таблица.
    function verdict() {
        var risk = dossier.plan().risk || ({});
        var clean = risk.clean || 0;
        var ruined = (risk.spoiled || 0) + (risk.lost || 0);
        var line = clean >= 85 ? "Выйдет как надо."
                 : clean >= 55 ? "Скорее всего выйдет как надо."
                 : clean >= 25 ? "Может выйти криво."
                 : "Ровно почти наверняка не выйдет.";
        if (ruined >= 20)
            line += " Материал можно загубить.";
        return line;
    }

    function missing() {
        var rows = dossier.plan().inputs || [];
        for (var i = 0; i < rows.length; ++i) {
            if (!rows[i].substituted && (rows[i].carried || 0) < (rows[i].need || 0)
                    && (rows[i].buy || 0) <= 0)
                return rows[i].name;
        }
        return "";
    }

    function needLine() {
        var rows = dossier.plan().inputs || [];
        var parts = [];
        for (var i = 0; i < rows.length; ++i) {
            if (rows[i].substituted) {
                parts.push("вместо " + rows[i].name);
                continue;
            }
            var short = (rows[i].carried || 0) < (rows[i].need || 0);
            parts.push(rows[i].name + " ×" + rows[i].need
                       + (short ? " (нет)" : ""));
        }
        return parts.join(" · ");
    }

    function toggleSubstitute(resourceId) {
        var rows = [];
        var found = false;
        for (var i = 0; i < dossier.chosenSubstitutes.length; ++i) {
            if (dossier.chosenSubstitutes[i] === resourceId) { found = true; continue; }
            rows.push(dossier.chosenSubstitutes[i]);
        }
        if (!found)
            rows.push(resourceId);
        dossier.chosenSubstitutes = rows;
    }

    function isChosen(resourceId) {
        for (var i = 0; i < dossier.chosenSubstitutes.length; ++i)
            if (dossier.chosenSubstitutes[i] === resourceId)
                return true;
        return false;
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

            // ------------------------------------------------ работа уже идёт
            Label {
                width: parent.width
                visible: dossier.busy
                text: (dossier.process.name || "") + " · осталось "
                      + (dossier.process.daysLeft || 0) + " дн."
                color: "#30453f"
                font.pixelSize: 14
                font.family: "Georgia"
            }
            Rectangle {
                visible: dossier.busy
                width: parent.width
                height: 5
                radius: 2
                color: "#cfc4af"
                Rectangle {
                    width: parent.width * Math.max(0, Math.min(1, dossier.process.progress || 0))
                    height: parent.height
                    radius: 2
                    color: "#5d8e82"
                    Behavior on width { NumberAnimation { duration: 180 } }
                }
            }
            Button {
                visible: dossier.busy
                text: "БРОСИТЬ"
                onClicked: mecultivateBridge.interruptCraft()
            }

            // ------------------------------------------------- чего не знаешь
            Repeater {
                model: dossier.busy ? [] : dossier.unknown
                delegate: Label {
                    required property var modelData
                    width: body.width
                    text: (modelData.name || "") + " — " + (modelData.source || "")
                    color: "#8a7f6d"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
            }

            // ------------------------------------------------------ что делать
            Row {
                spacing: 5
                visible: !dossier.busy && dossier.recipes.length > 1
                Repeater {
                    model: dossier.recipes
                    delegate: Button {
                        required property int index
                        required property var modelData
                        text: modelData.name
                        checkable: true
                        checked: dossier.picked === index
                        onClicked: {
                            dossier.picked = index;
                            dossier.chosenSubstitutes = [];
                        }
                    }
                }
            }

            Label {
                width: parent.width
                visible: !dossier.busy && dossier.recipes.length === 1
                text: dossier.current.name || ""
                color: "#30453f"
                font.pixelSize: 14
                font.family: "Georgia"
            }

            Label {
                width: parent.width
                visible: !dossier.busy && dossier.recipes.length > 0
                text: dossier.current.line || ""
                color: "#5f5749"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Label {
                width: parent.width
                visible: !dossier.busy && dossier.recipes.length > 0
                text: "Нужно: " + dossier.needLine()
                color: "#4a5a52"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Label {
                width: parent.width
                visible: !dossier.busy && dossier.missing() !== ""
                text: dossier.missing() + ": здесь не купить, привези с собой."
                color: "#8c3a2f"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Label {
                width: parent.width
                visible: !dossier.busy && dossier.recipes.length > 0
                text: dossier.verdict()
                color: "#4a5a52"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Row {
                spacing: 6
                visible: !dossier.busy && dossier.recipes.length > 0

                Button {
                    text: "СДЕЛАТЬ · " + (dossier.plan().days || 0) + " дн. · "
                          + (dossier.plan().cost || 0) + " припасов"
                    enabled: (dossier.plan().blocked || "") === ""
                             && (dossier.plan().cost || 0) <= (dossier.craft.supplies || 0)
                    onClicked: mecultivateBridge.beginCraft(dossier.current.recipeId,
                                                            dossier.mode,
                                                            dossier.chosenSubstitutes,
                                                            dossier.form)
                }
                Button {
                    text: dossier.detailed ? "проще" : "иначе…"
                    onClicked: dossier.detailed = !dossier.detailed
                }
            }

            // ------------------------------------------- точные числа по запросу
            Column {
                width: parent.width
                spacing: 5
                visible: dossier.detailed && !dossier.busy && dossier.recipes.length > 0

                Rectangle { width: parent.width; height: 1; color: "#ddd2b8" }

                Row {
                    spacing: 5
                    Repeater {
                        model: dossier.current.modes || []
                        delegate: Button {
                            required property var modelData
                            text: modelData.name
                            checkable: true
                            checked: dossier.mode === modelData.id
                            onClicked: dossier.mode = modelData.id
                        }
                    }
                }
                Row {
                    spacing: 5
                    Repeater {
                        model: dossier.plan().forms || []
                        delegate: Button {
                            required property var modelData
                            text: modelData.name
                            enabled: modelData.available
                            checkable: true
                            checked: dossier.form === modelData.id
                            onClicked: dossier.form = modelData.id
                        }
                    }
                }
                Row {
                    spacing: 5
                    visible: (dossier.current.substitutes || []).length > 0
                    Repeater {
                        model: dossier.current.substitutes || []
                        delegate: Button {
                            required property var modelData
                            text: "вместо: " + modelData.name
                            checkable: true
                            checked: dossier.isChosen(modelData.resourceId)
                            onClicked: dossier.toggleSubstitute(modelData.resourceId)
                        }
                    }
                }
                Label {
                    width: parent.width
                    text: {
                        var risk = dossier.plan().risk || ({});
                        return "ровно " + (risk.clean || 0) + "% · криво "
                               + (risk.flawed || 0) + "% · впустую "
                               + ((risk.spoiled || 0) + (risk.lost || 0)) + "%";
                    }
                    color: "#6d6455"
                    font.pixelSize: 10
                }
                Label {
                    width: parent.width
                    visible: !dossier.plan().atStation
                    text: "Не на месте: без станции выходит хуже."
                    color: "#6d6455"
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
                Label {
                    width: parent.width
                    visible: (dossier.plan().blocked || "") !== ""
                    text: dossier.plan().blocked || ""
                    color: "#8c3a2f"
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
            }

            // ------------------------------------------------------- сделанное
            Repeater {
                model: dossier.items
                delegate: Row {
                    required property var modelData
                    width: body.width
                    spacing: 8

                    Label {
                        anchors.verticalCenter: parent.verticalCenter
                        width: body.width - 110
                        text: (modelData.name || "")
                              + (modelData.flawed ? " · " + (modelData.flawName || "") : "")
                        color: "#30453f"
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                    Button {
                        text: "ПРИМЕНИТЬ"
                        onClicked: mecultivateBridge.useCrafted(modelData.itemId)
                    }
                }
            }

            Label {
                width: parent.width
                visible: (dossier.craft.roadDaysLeft || 0) > 0
                text: "снасть в деле ещё " + dossier.craft.roadDaysLeft + " дн."
                color: "#6d6455"
                font.pixelSize: 10
            }
        }
    }
}
