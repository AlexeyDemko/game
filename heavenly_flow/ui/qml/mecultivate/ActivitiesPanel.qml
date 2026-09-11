import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Independent page; looking at a place never issues a command to the map.
Item {
    id: root
    objectName: "placePage"
    property var view: ({})
    property bool shown: false
    property int mode: 0
    property string selectedId: ""
    property string placeTab: "local"
    signal closeRequested()
    readonly property var place: view.currentPlace || ({})
    readonly property bool hasPlace: place.id !== undefined
    readonly property var action: view.activeAction || ({})
    readonly property string runningId: action.type === "activity" ? action.id || "" : ""
    readonly property var localRows: view.currentActivities || []
    readonly property var campRows: view.pathActivities || []
    readonly property var board: view.jobs || ({})
    readonly property var encounters: view.encounters || []
    readonly property var firstFight: view.firstFight || ({})
    readonly property bool hasJobs: (board.rows || []).length > 0
    readonly property bool hasShop: (view.buildings || []).some(function(r) { return r.panel === "shop"; })
    readonly property string activeTab: mode === 1 || !hasPlace ? "practice" : placeTab
    readonly property var displayedRows: activeTab === "practice" ? campRows : localRows
    readonly property var selectedRow: {
        for (var i = 0; i < displayedRows.length; ++i)
            if (displayedRows[i].id === selectedId) return displayedRows[i];
        return {};
    }
    function start(activityId) {
        selectedId = activityId;
        if (runningId === activityId) mecultivateBridge.stopActivity();
        else mecultivateBridge.startActivity(activityId);
    }
    function pick(activityId) { selectedId = activityId; }
    function placeAsset(id) {
        var assets = {reed_bay: "reed-bay.png", grey_quarry: "stone-quarry.png",
                      quiet_ford: "quiet-ford.png", rivergate_city: "rivergate-city.png",
                      cloud_step_sect: "cloud-step-sect.png"};
        return assets[id] || "";
    }
    onHasJobsChanged: if (!hasJobs && placeTab === "work") placeTab = "local"
    onHasShopChanged: if (!hasShop && placeTab === "shop") placeTab = "local"
    visible: shown
    z: 24
    Rectangle { anchors.fill: parent; color: "#eee6d5" }
    MouseArea {
        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton
        onWheel: function(wheel) { wheel.accepted = true; }
    }
    ColumnLayout {
        anchors.top: parent.top; anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.topMargin: 24; anchors.bottomMargin: 24
        width: Math.min(1240, parent.width - 48)
        spacing: 16
        RowLayout {
            Layout.fillWidth: true; Layout.preferredHeight: 88; spacing: 18
            Image {
                Layout.preferredWidth: 100; Layout.preferredHeight: 88
                visible: root.hasPlace
                source: root.placeAsset(root.place.id || "") !== ""
                        ? "../../assets/maps/mecultivate/landmarks/" + root.placeAsset(root.place.id) : ""
                fillMode: Image.PreserveAspectFit; mipmap: true
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 5
                Label {
                    text: root.mode === 1 ? "ЛИЧНАЯ ПРАКТИКА" : (root.place.subtitle || "ЛАГЕРЬ").toUpperCase()
                    color: "#8c7751"; font.pixelSize: 10; font.letterSpacing: 1.5
                }
                Label {
                    text: root.mode === 1 ? "Заняться собой" : root.place.name || "В пути"
                    color: "#304f46"; font.family: "Georgia"; font.pixelSize: 26
                }
                Label {
                    Layout.fillWidth: true
                    text: root.mode === 1 ? "Практики, подготовка к дороге и восстановление."
                                         : root.place.note || "Местные дела доступны после прибытия."
                    color: "#766b58"; font.pixelSize: 12; elide: Text.ElideRight
                }
            }
            NavButton { objectName: "backToMap"; text: "На карту"; onClicked: root.closeRequested() }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            NavButton {
                objectName: "tabLocal"; text: "Дела места"; visible: root.mode === 0 && root.hasPlace
                checked: root.activeTab === "local"; onClicked: root.placeTab = "local"
            }
            NavButton {
                objectName: "tabPractice"; text: "Практика"; visible: root.mode === 0 && root.hasPlace
                checked: root.activeTab === "practice"; onClicked: root.placeTab = "practice"
            }
            NavButton {
                objectName: "tabWork"; text: "Работа"; visible: root.mode === 0 && root.hasJobs
                checked: root.activeTab === "work"; onClicked: root.placeTab = "work"
            }
            NavButton {
                objectName: "tabShop"; text: "Торговля"; visible: root.mode === 0 && root.hasShop
                checked: root.activeTab === "shop"; onClicked: root.placeTab = "shop"
            }
            NavButton {
                objectName: "tabCraft"; text: "Ремесло"; visible: root.mode === 0
                checked: root.activeTab === "craft"; onClicked: root.placeTab = "craft"
            }
            NavButton {
                objectName: "tabFights"; text: "Бои"; visible: root.mode === 0 && root.encounters.length > 0
                checked: root.activeTab === "fights"; onClicked: root.placeTab = "fights"
            }
            Item { Layout.fillWidth: true }
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: "#cdbfa4" }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 24
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                ActivityList {
                    anchors.fill: parent
                    visible: root.activeTab === "local" || root.activeTab === "practice"
                    rows: root.displayedRows; action: root.action; selectedId: root.selectedId
                    onChosen: function(id) { root.start(id); }
                    onPicked: function(id) { root.pick(id); }
                }
                Flickable {
                    objectName: "placeServiceScroll"
                    anchors.fill: parent
                    visible: root.activeTab !== "local" && root.activeTab !== "practice"
                    contentHeight: services.height
                    boundsBehavior: Flickable.StopAtBounds; clip: true
                    ScrollBar.vertical: ScrollBar {}
                    Column {
                        id: services; width: parent.width - 16; spacing: 12
                        JobBoard { width: parent.width; visible: root.activeTab === "work"; jobs: root.board }
                        ShopPanel { width: parent.width; visible: root.activeTab === "shop"; shelfData: root.view.shop || ({}) }
                        CraftDossier { width: parent.width; visible: root.activeTab === "craft"; craft: root.view.crafting || ({}) }
                        Repeater {
                            model: root.activeTab === "fights" ? root.encounters : []
                            delegate: Rectangle {
                                required property var modelData
                                width: services.width; height: fightBody.implicitHeight + 28
                                color: "#f4eddf"; radius: 6; border.color: "#c5b18a"
                                Column {
                                    id: fightBody; anchors.left: parent.left; anchors.right: parent.right
                                    anchors.top: parent.top; anchors.margins: 14; spacing: 8
                                    Label { width: parent.width; text: modelData.title || "Учебный бой"; color: "#304f46"; font.pixelSize: 17 }
                                    Label { width: parent.width; text: modelData.description || ""; wrapMode: Text.WordWrap; color: "#665f53" }
                                    Label { width: parent.width; text: modelData.cost || ""; wrapMode: Text.WordWrap; color: "#80652f" }
                                    Label { width: parent.width; text: modelData.reward || ""; wrapMode: Text.WordWrap; color: "#597265" }
                                    Label { width: parent.width; text: modelData.repeatNote || ""; wrapMode: Text.WordWrap; color: "#665f53" }
                                    Label { width: parent.width; text: modelData.reason || ""; visible: text !== ""; wrapMode: Text.WordWrap; color: "#8c5045" }
                                    NavButton { objectName: "prepareEncounter"; text: "Подготовиться"; enabled: modelData.available; onClicked: mecultivateBridge.beginEncounter(modelData.id) }
                                }
                            }
                        }
                    }
                }
            }
            Rectangle {
                Layout.preferredWidth: Math.min(340, root.width * 0.29); Layout.fillHeight: true
                color: "#f4eddf"; radius: 6; border.color: "#d3c7b1"
                ScrollView {
                    anchors.fill: parent; anchors.margins: 18
                    contentWidth: availableWidth
                    Column {
                        width: parent.width; spacing: 14
                        Label { text: "ПОДРОБНОСТИ"; color: "#8c7751"; font.pixelSize: 10; font.letterSpacing: 1.2 }
                        Label {
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.selectedRow.name || "Выбери занятие"
                            color: "#304f46"; font.family: "Georgia"; font.pixelSize: 20
                        }
                        Label {
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.selectedRow.reward || root.selectedRow.rewardPreview || "Название, результат и цена видны до запуска."
                            color: "#665f53"; font.pixelSize: 13
                        }
                        Label {
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.selectedRow.costLine || ""; visible: text !== ""
                            color: "#80652f"; font.pixelSize: 12
                        }
                        Label {
                            objectName: "practiceActualResult"
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.selectedRow.currentResult || ""; visible: text !== ""
                            color: "#304f46"; font.pixelSize: 12
                        }
                        Label {
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.selectedRow.reason || root.selectedRow.repeatNote || ""
                            color: "#80652f"; font.pixelSize: 12
                        }
                        Label {
                            width: parent.width; wrapMode: Text.WordWrap
                            text: root.firstFight.line || ""; color: "#597265"; font.pixelSize: 12
                        }
                        NavButton {
                            objectName: "firstFightNext"
                            text: root.firstFight.nextTitle || "Следующий шаг"
                            enabled: root.firstFight.nextAvailable === true
                            onClicked: {
                                var step = root.firstFight;
                                if (step.nextKind === "activity") root.start(step.nextId);
                                else if (step.nextKind === "source") mecultivateBridge.studyTechniqueSource(step.nextId);
                                else if (step.nextKind === "encounter") mecultivateBridge.beginEncounter(step.nextId);
                            }
                        }
                        CraftDossier { visible: root.mode === 1; width: parent.width; craft: root.view.crafting || ({}) }
                        // IR4: то, что случилось вокруг занятия. Открытая
                        // возможность ждёт здесь своего дня, короткая запись
                        // просто лежит рядом — ни то, ни другое не открывает окна.
                        QuietEventsBoard {
                            objectName: "quietEvents"
                            width: parent.width
                            situations: root.view.situations || ({})
                        }
                    }
                }
            }
        }
    }
}
