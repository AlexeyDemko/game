import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root

    property var preparation: ({})
    property string selectedStance: "balanced"
    property string selectedObjective: "defeat"
    property var selectedTechniques: []
    property string focusedTechnique: ""

    signal stanceChosen(string stanceId)
    signal objectiveChosen(string objectiveId)
    signal techniqueToggled(string techniqueId)
    signal techniqueMoved(string techniqueId, int offset)
    signal techniqueFocused(string techniqueId)

    function techniqueById(techniqueId) {
        var rows = root.preparation.techniques || [];
        for (var index = 0; index < rows.length; ++index) {
            if (rows[index].id === techniqueId)
                return rows[index];
        }
        return ({});
    }

    function objectiveById(objectiveId) {
        var rows = root.preparation.objectives || [];
        for (var index = 0; index < rows.length; ++index) {
            if (rows[index].id === objectiveId)
                return rows[index];
        }
        return ({});
    }

    function stanceById(stanceId) {
        var rows = root.preparation.stances || [];
        for (var index = 0; index < rows.length; ++index) {
            if (rows[index].id === stanceId)
                return rows[index];
        }
        return ({});
    }

    function hasTechnique(techniqueId) {
        return root.selectedTechniques.indexOf(techniqueId) >= 0;
    }

    function retreatLine() {
        var objective = root.objectiveById(root.selectedObjective);
        if (objective.noRetreat)
            return "Отступления не будет: позиция удерживается до конца.";
        if (objective.immediateRetreat)
            return "Попытка отойти начнётся до первого обмена.";
        return root.stanceById(root.selectedStance).retreatLine || "";
    }

    function loadoutCostLine() {
        var breath = 0;
        var resource = 0;
        var resourceName = "";
        for (var index = 0; index < root.selectedTechniques.length; ++index) {
            var row = root.techniqueById(root.selectedTechniques[index]);
            breath += row.maxBreathCost || 0;
            resource += row.maxResourceCost || 0;
            if (row.resourceName)
                resourceName = row.resourceName.toLowerCase();
        }
        var line = breath ? "Выбранные приёмы: до " + breath + " дыхания"
                          : "Выбранные приёмы не расходуют дыхание";
        if (resource)
            line += " · до " + resource + " " + resourceName;
        return line + ".";
    }

    ScrollView {
        id: preparationScroll
        anchors.fill: parent
        clip: true
        contentWidth: availableWidth
        contentHeight: preparationGrid.implicitHeight

        GridLayout {
            id: preparationGrid
            width: preparationScroll.availableWidth
            columns: root.width < 780 ? 1 : 2
            columnSpacing: 14
            rowSpacing: 10

        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: root.width < 780 ? preparationGrid.width : 390
            Layout.preferredHeight: root.width < 780 ? 430 : preparationScroll.availableHeight
            Layout.fillHeight: true
            spacing: 10

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 145
                radius: 7
                color: "#e6dece"
                border.color: "#b7a581"

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 4

                    Label {
                        text: "1 · ПРОТИВНИК И РИСК"
                        color: "#8a6a2f"
                        font.pixelSize: 10
                        font.letterSpacing: 1.2
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Label {
                            Layout.fillWidth: true
                            text: (root.preparation.enemy || {}).name || "Противник"
                            color: "#30453f"
                            font.pixelSize: 16
                            font.family: "Georgia"
                        }
                        Label {
                            text: (root.preparation.enemy || {}).threat || ""
                            color: "#876244"
                            font.pixelSize: 10
                        }
                    }
                    Label {
                        text: ((root.preparation.enemy || {}).type || "") + " · "
                              + ((root.preparation.enemy || {}).comparison || "")
                        color: "#675f52"
                        font.pixelSize: 11
                    }
                    Label {
                        Layout.fillWidth: true
                        text: ((root.preparation.enemy || {}).known || []).join("\n")
                        color: "#4f5a52"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                    Label {
                        Layout.fillWidth: true
                        text: (root.preparation.enemy || {}).unknown || ""
                        color: "#897c69"
                        font.pixelSize: 10
                        font.italic: true
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 7
                color: "#eee6d7"
                border.color: "#c1b08f"

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 7

                    Label {
                        text: "2 · ЦЕЛЬ И СТОЙКА"
                        color: "#8a6a2f"
                        font.pixelSize: 10
                        font.letterSpacing: 1.2
                    }
                    GridLayout {
                        Layout.fillWidth: true
                        columns: 2
                        columnSpacing: 6
                        rowSpacing: 6

                        Repeater {
                            model: root.preparation.objectives || []
                            delegate: Button {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 36
                                onClicked: root.objectiveChosen(modelData.id)
                                background: Rectangle {
                                    radius: 5
                                    color: root.selectedObjective === modelData.id ? "#d6c7a8" : "#e5dccb"
                                    border.color: root.selectedObjective === modelData.id ? "#80653a" : "#b9a889"
                                }
                                contentItem: Label {
                                    text: modelData.name
                                    color: "#334b45"
                                    font.pixelSize: 11
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }
                    Label {
                        Layout.fillWidth: true
                        text: root.objectiveById(root.selectedObjective).description || ""
                        color: "#6e6558"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Repeater {
                            model: root.preparation.stances || []
                            delegate: Button {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 34
                                onClicked: root.stanceChosen(modelData.id)
                                background: Rectangle {
                                    radius: 5
                                    color: root.selectedStance === modelData.id ? "#596f65" : "#e5dccb"
                                    border.color: "#ad9c7e"
                                }
                                contentItem: Label {
                                    text: modelData.name
                                    color: root.selectedStance === modelData.id ? "#f5ead3" : "#4f554c"
                                    font.pixelSize: 10
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }
                    Label {
                        Layout.fillWidth: true
                        text: root.stanceById(root.selectedStance).description || ""
                        color: "#6e6558"
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 72
                        radius: 5
                        color: "#e3d8c4"
                        border.color: "#c4b18e"

                        Column {
                            anchors.fill: parent
                            anchors.margins: 8
                            spacing: 3
                            Label {
                                width: parent.width
                                text: root.objectiveById(root.selectedObjective).successLine || ""
                                color: "#3f6258"
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                            }
                            Label {
                                width: parent.width
                                text: root.objectiveById(root.selectedObjective).failureLine || ""
                                color: "#84564d"
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                            }
                            Label {
                                width: parent.width
                                text: root.retreatLine()
                                color: "#665b4c"
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredWidth: root.width < 780 ? preparationGrid.width : 500
            Layout.preferredHeight: root.width < 780 ? 500 : preparationScroll.availableHeight
            Layout.fillHeight: true
            radius: 7
            color: "#e8dfcd"
            border.color: "#c1b08f"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 7

                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        Layout.fillWidth: true
                        text: "3 · СВЯЗКА ПРИЁМОВ"
                        color: "#8a6a2f"
                        font.pixelSize: 10
                        font.letterSpacing: 1.2
                    }
                    Label {
                        text: root.selectedTechniques.length + " / " + (root.preparation.maxTechniques || 4)
                        color: "#786e5d"
                        font.pixelSize: 10
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 5

                    Repeater {
                        model: root.preparation.resources || []
                        delegate: Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 46
                            radius: 5
                            color: "#f0e8d9"
                            border.color: "#c9b998"

                            Column {
                                anchors.centerIn: parent
                                spacing: 1
                                Label {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    text: modelData.name
                                    color: "#756b5b"
                                    font.pixelSize: 9
                                }
                                Label {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    text: modelData.value
                                    color: "#30453f"
                                    font.pixelSize: 15
                                    font.family: "Georgia"
                                }
                                Label {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    text: modelData.detail || ""
                                    color: "#8a7a65"
                                    font.pixelSize: 8
                                }
                            }
                        }
                    }
                }
                Label {
                    Layout.fillWidth: true
                    text: (root.preparation.entryCost || {}).line || ""
                    color: (root.preparation.entryCost || {}).available === false ? "#9a5147" : "#675f52"
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
                Label {
                    visible: (root.preparation.techniques || []).length === 0
                    Layout.fillWidth: true
                    text: "Изученных боевых техник нет. Герой будет использовать базовый приём своего пути."
                    color: "#71685a"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                ScrollView {
                    id: techniqueScroll
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    contentWidth: availableWidth
                    contentHeight: techniqueColumn.implicitHeight

                    Column {
                        id: techniqueColumn
                        width: techniqueScroll.availableWidth
                        spacing: 6

                        Repeater {
                            model: root.preparation.techniques || []
                            delegate: Rectangle {
                                width: techniqueColumn.width
                                height: 106
                                radius: 6
                                color: !modelData.available ? "#ddd5c7"
                                       : (root.hasTechnique(modelData.id) ? "#efe4cc" : "#e3dac9")
                                border.width: root.focusedTechnique === modelData.id ? 2 : 1
                                border.color: !modelData.available ? "#bdaaa0"
                                              : (root.hasTechnique(modelData.id) ? "#9b7740" : "#b9a889")

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 8

                                    Button {
                                        Layout.preferredWidth: 34
                                        Layout.preferredHeight: 34
                                        enabled: modelData.available
                                        text: root.hasTechnique(modelData.id)
                                              ? String(root.selectedTechniques.indexOf(modelData.id) + 1) : "+"
                                        onClicked: root.techniqueToggled(modelData.id)
                                        ToolTip.visible: hovered
                                        ToolTip.text: root.hasTechnique(modelData.id) ? "Убрать из связки" : "Добавить в связку"
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Label {
                                            Layout.fillWidth: true
                                            text: modelData.name + " · " + modelData.role
                                            color: modelData.available ? "#30453f" : "#766d63"
                                            font.pixelSize: 12
                                            font.bold: true
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            text: modelData.effect
                                            color: modelData.available ? "#554f45" : "#766d63"
                                            font.pixelSize: 10
                                            elide: Text.ElideRight
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            text: "ОСВОЕНИЕ · " + modelData.masteryName
                                                  + ((modelData.chosenUpgrades || []).length > 0
                                                     ? " · " + modelData.chosenUpgrades.join(", ") : "")
                                            color: "#8a7050"
                                            font.pixelSize: 8
                                            elide: Text.ElideRight
                                            ToolTip.visible: truncated
                                            ToolTip.text: text
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            text: modelData.available ? modelData.cost : modelData.reason
                                            color: modelData.available ? "#847563" : "#925e55"
                                            font.pixelSize: 9
                                            elide: Text.ElideRight
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            text: "УСЛОВИЕ · " + modelData.condition
                                            color: "#7b6d5a"
                                            font.pixelSize: 8
                                            elide: Text.ElideRight
                                        }
                                    }
                                    ColumnLayout {
                                        spacing: 1
                                        Button {
                                            Layout.preferredWidth: 26
                                            Layout.preferredHeight: 24
                                            text: "↑"
                                            enabled: root.hasTechnique(modelData.id)
                                                     && root.selectedTechniques.indexOf(modelData.id) > 0
                                            onClicked: root.techniqueMoved(modelData.id, -1)
                                        }
                                        Button {
                                            Layout.preferredWidth: 26
                                            Layout.preferredHeight: 24
                                            text: "↓"
                                            enabled: root.hasTechnique(modelData.id)
                                                     && root.selectedTechniques.indexOf(modelData.id) < root.selectedTechniques.length - 1
                                            onClicked: root.techniqueMoved(modelData.id, 1)
                                        }
                                    }
                                    Button {
                                        Layout.preferredWidth: 30
                                        Layout.preferredHeight: 30
                                        text: "?"
                                        onClicked: root.techniqueFocused(
                                                       root.focusedTechnique === modelData.id ? "" : modelData.id)
                                        ToolTip.visible: hovered
                                        ToolTip.text: "Как работает приём"
                                    }
                                }
                            }
                        }
                    }
                }
                Rectangle {
                    id: detailPanel
                    property var row: root.techniqueById(root.focusedTechnique)
                    visible: root.focusedTechnique !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: visible ? 96 : 0
                    radius: 5
                    color: "#f1e9da"
                    border.color: "#bca982"

                    Column {
                        anchors.fill: parent
                        anchors.margins: 8
                        spacing: 3
                        Label { width: parent.width; text: "ВЫБОР · " + ((detailPanel.row.details || {}).when || ""); color: "#4f5f57"; font.pixelSize: 9; elide: Text.ElideRight }
                        Label { width: parent.width; text: "ДЕЙСТВИЕ · " + ((detailPanel.row.details || {}).hits || ""); color: "#4f5f57"; font.pixelSize: 9; elide: Text.ElideRight }
                        Label { width: parent.width; text: "КОНТР · " + ((detailPanel.row.details || {}).counter || ""); color: "#4f5f57"; font.pixelSize: 9; elide: Text.ElideRight }
                        Label { width: parent.width; text: "ДОСТУП · " + ((detailPanel.row.details || {}).availability || ""); color: "#4f5f57"; font.pixelSize: 9; elide: Text.ElideRight }
                    }
                }
                Label {
                    Layout.fillWidth: true
                    text: root.loadoutCostLine()
                    color: "#665b4c"
                    font.pixelSize: 10
                }
                Label {
                    Layout.fillWidth: true
                    text: root.preparation.orderRule || ""
                    color: "#81725e"
                    font.pixelSize: 9
                }
                Label {
                    Layout.fillWidth: true
                    text: "ЗАПАСНОЙ · " + ((root.preparation.fallback || {}).name || "")
                          + " — " + ((root.preparation.fallback || {}).effect || "")
                          + " " + ((root.preparation.fallback || {}).cost || "")
                    color: "#5d695f"
                    font.pixelSize: 9
                    elide: Text.ElideRight
                    ToolTip.visible: truncated
                    ToolTip.text: ((root.preparation.fallback || {}).rule || "")
                                  + " " + ((root.preparation.fallback || {}).cost || "")
                }
            }
        }
        }
    }
}
