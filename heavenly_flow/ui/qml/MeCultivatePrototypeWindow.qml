import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import "mecultivate"

ApplicationWindow {
    id: window
    width: 1320
    height: 840
    minimumWidth: 1180
    minimumHeight: 700
    visibility: Window.FullScreen
    color: "#eee6d5"
    title: (window.view.paused ? "ПАУЗА · " : "") + "MeCultivate · в разработке"

    property var view: mecultivateBridge.state
    property bool knowledgeShown: false
    property bool chronicleShown: false
    property bool activitiesShown: false
    property int activitiesMode: 0
    property bool pathShown: false

    // Arrival is announced on the map; opening a place is an explicit action.
    readonly property string herePlaceId: ((window.view.currentPlace || ({})).id) || ""
    readonly property bool pageShown: knowledgeShown || chronicleShown || activitiesShown || pathShown

    Shortcut { sequence: "F11"; onActivated: window.toggleFullscreen() }
    Shortcut { sequence: "Space"; onActivated: mecultivateBridge.togglePaused() }
    // Esc — это «назад к карте». Останавливать дорогу он должен только
    // тогда, когда смотреть уже не на что: иначе выхода из панели нет.
    Shortcut { sequence: "Esc"; onActivated: window.stepBack() }
    Shortcut {
        sequence: "F"
        onActivated: {
            var steps = [1, 3, 10];
            var now = window.view.timeScale || 1;
            var next = steps[0];
            for (var i = 0; i < steps.length; ++i) {
                if (steps[i] === now)
                    next = steps[(i + 1) % steps.length];
            }
            mecultivateBridge.setTimeScale(next);
        }
    }
    Shortcut { sequence: "Tab"; onActivated: window.showOnly("knowledge") }
    Shortcut { sequence: "L"; onActivated: window.showOnly("chronicle") }
    Shortcut { sequence: "M"; onActivated: window.showOnly("") }
    Shortcut { sequence: "A"; onActivated: window.showOnly("place") }
    Shortcut { sequence: "P"; onActivated: window.showOnly("practice") }
    Shortcut { sequence: "R"; onActivated: window.showOnly("path") }
    Shortcut { sequence: "N"; onActivated: mecultivateBridge.nextProvince() }
    Shortcut { sequence: "Ctrl+S"; onActivated: mecultivateBridge.saveGame() }
    Shortcut { sequence: "Ctrl+L"; onActivated: mecultivateBridge.loadGame() }

    // Одна панель за раз: две выехавшие друг на друга — это уже каталог.
    // Не `escape`: это имя занято глобальной функцией JavaScript, и QML
    // отказывается грузить компонент с таким методом.
    function stepBack() {
        if (window.knowledgeShown || window.chronicleShown || window.activitiesShown
                || window.pathShown) {
            window.showOnly("");
            return;
        }
        mecultivateBridge.stopTravel();
    }

    function showOnly(name) {
        var wantKnowledge = name === "knowledge" && !window.knowledgeShown;
        var wantChronicle = name === "chronicle" && !window.chronicleShown;
        var placeRequested = name === "place" || name === "activities";
        var practiceRequested = name === "practice";
        var wantActivities = (placeRequested || practiceRequested)
                             && (!window.activitiesShown
                                 || window.activitiesMode !== (practiceRequested ? 1 : 0));
        var wantPath = name === "path" && !window.pathShown;
        if (placeRequested && window.herePlaceId === "")
            return;
        if (wantActivities)
            window.activitiesMode = practiceRequested ? 1 : 0;
        window.knowledgeShown = wantKnowledge;
        window.chronicleShown = wantChronicle;
        window.activitiesShown = wantActivities;
        window.pathShown = wantPath;
    }

    function toggleFullscreen() {
        window.visibility = window.visibility === Window.FullScreen
                          ? Window.Windowed : Window.FullScreen;
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 62
            color: "#e8dfcd"

            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: 1
                color: "#c2b396"
            }

            // Только показатели. Кнопки живут в рельсе справа и не отнимают
            // ширину у строки, которая должна оставаться читаемой весь заход.
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 22
                anchors.rightMargin: 18
                spacing: 20

                RowLayout {
                    spacing: 9

                    Rectangle {
                        Layout.preferredWidth: 34
                        Layout.preferredHeight: 34
                        radius: 17
                        color: "#314f49"

                        Label {
                            anchors.centerIn: parent
                            text: "道"
                            color: "#f3e5bf"
                            font.pixelSize: 16
                            font.family: "Microsoft YaHei"
                        }
                    }

                    ColumnLayout {
                        spacing: 0
                        Label {
                            text: "ME CULTIVATE"
                            color: "#30453f"
                            font.pixelSize: 10
                            font.bold: true
                            font.letterSpacing: 1.2
                        }
                        Label {
                            text: "ПУТЬ К БЕССМЕРТИЮ"
                            color: "#8a7d69"
                            font.pixelSize: 7
                            font.letterSpacing: 0.7
                        }
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "ВОЗРАСТ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        text: window.view.ageLabel
                        color: "#30453f"
                        font.pixelSize: 17
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "СТУПЕНЬ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        text: ((window.view.development || ({})).stageName || "Мирское тело")
                        color: "#4f6d63"
                        font.pixelSize: 14
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "ПРИПАСЫ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        text: mecultivateBridge.unlimitedSupplies ? "∞"
                              : ((window.view.supplies || 0) + " · −"
                                 + (window.view.upkeepPerDay || 0) + "/д")
                        color: (window.view.supplies || 0) < 8 ? "#a45d52" : "#4f6d63"
                        font.pixelSize: 14
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "ОСТАТОК"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    RowLayout {
                        spacing: 10
                        Label {
                            text: window.view.remainingLabel
                            color: window.view.lifeFraction < 0.25 ? "#a45d52" : "#8a6a2f"
                            font.pixelSize: 17
                        }
                        SmoothProgressBar {
                            Layout.preferredWidth: 120
                            // Остаток жизни — не полоса дела: она тонкая
                            // нарочно, но толщина у неё тоже постоянная.
                            trackHeight: 4
                            Layout.preferredHeight: 4
                            Layout.alignment: Qt.AlignVCenter
                            progress: window.view.lifeFraction || 0
                            fillColor: "#a97b32"
                        }
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "ДЕНЬ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        text: window.view.day + "  ·  " + window.view.season
                        color: "#30453f"
                        font.pixelSize: 17
                    }
                }

                ColumnLayout {
                    spacing: 1
                    Label {
                        text: "СОСТОЯНИЕ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        text: window.view.paused ? "пауза"
                              : ((window.view.activeAction || ({})).id !== undefined
                                 ? ((window.view.activeAction || ({})).category || "занятие").toLowerCase()
                                 : "на месте")
                        color: window.view.paused ? "#9a6f2c" : "#4f6d63"
                        font.pixelSize: 15
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1
                    Label {
                        text: "ЦЕЛЬ"
                        color: "#8a7d69"
                        font.pixelSize: 9
                        font.letterSpacing: 1.4
                    }
                    Label {
                        Layout.fillWidth: true
                        text: window.view.goal
                        color: "#5d584d"
                        font.pixelSize: 14
                        elide: Text.ElideRight
                    }
                }

            }
        }


        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 48
            color: "#eee6d5"
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 18
                anchors.rightMargin: 18
                spacing: 8
                NavButton {
                    objectName: "navWorld"; text: "Мир"; checked: !window.pageShown
                    onClicked: window.showOnly("")
                }
                NavButton {
                    objectName: "navPlace"; text: "Место"
                    enabled: window.herePlaceId !== ""
                    checked: window.activitiesShown && window.activitiesMode === 0
                    onClicked: window.showOnly("place")
                }
                NavButton {
                    objectName: "navPractice"; text: "Практика"
                    checked: window.activitiesShown && window.activitiesMode === 1
                    onClicked: window.showOnly("practice")
                }
                NavButton {
                    objectName: "navPath"; text: "Развитие"
                    checked: window.pathShown
                    onClicked: window.showOnly("path")
                }
                Item { Layout.fillWidth: true }
                Label {
                    text: mecultivateBridge.saveStatus
                    color: "#786d5c"; font.pixelSize: 10
                    Layout.maximumWidth: 160; elide: Text.ElideRight
                }
                NavButton {
                    objectName: "timePause"
                    text: window.view.paused ? "Продолжить" : "Пауза"
                    enabled: !window.view.expired
                    onClicked: mecultivateBridge.togglePaused()
                }
                NavButton {
                    text: "×" + (window.view.timeScale || 1)
                    onClicked: {
                        var steps = [1, 3, 10];
                        mecultivateBridge.setTimeScale(steps[(steps.indexOf(window.view.timeScale || 1) + 1) % 3]);
                    }
                }
                NavButton {
                    objectName: "mainMenu"; text: "Меню"
                    onClicked: gameMenu.open()
                    Menu {
                        id: gameMenu; y: parent.height
                        MenuItem { text: "Сохранить   Ctrl+S"; onTriggered: mecultivateBridge.saveGame() }
                        MenuItem { text: "Загрузить   Ctrl+L"; enabled: mecultivateBridge.hasSave; onTriggered: mecultivateBridge.loadGame() }
                        MenuSeparator {}
                        MenuItem { text: "Справочник   Tab"; onTriggered: window.showOnly("knowledge") }
                        MenuItem { text: "Хроника   L"; onTriggered: window.showOnly("chronicle") }
                        MenuSeparator {}
                        MenuItem {
                            text: mecultivateBridge.soundEnabled ? "Звук: включён" : "Звук: выключен"
                            enabled: mecultivateBridge.soundAvailable
                            onTriggered: mecultivateBridge.toggleSound()
                        }
                        MenuItem {
                            text: mecultivateBridge.unlimitedSupplies ? "∞ Припасы: включены" : "∞ Припасы: выключены"
                            onTriggered: mecultivateBridge.toggleUnlimitedSupplies()
                        }
                        MenuItem { text: "Полный экран   F11"; onTriggered: window.toggleFullscreen() }
                        MenuSeparator {}
                        MenuItem { text: "Рождение   N"; onTriggered: mecultivateBridge.nextProvince() }
                        MenuItem { text: "Начать заново"; onTriggered: mecultivateBridge.restart() }
                    }
                }
            }
        }

        Item {
            id: mapArea
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            PrototypeMap {
                id: mapView
                onPlaceEntered: window.showOnly("place")
                anchors.fill: parent
                visible: !window.pageShown
                view: window.view
            }
            ArrivalToast {
                id: arrivalToast
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top; anchors.topMargin: 12
                feedback: window.view.travelFeedback || ({})
                placeName: (window.view.currentPlace || ({})).name || ""
                suppressed: window.pageShown || ((window.view.notice || ({})).kind || "") !== ""
                onEnterRequested: window.showOnly("place")
                z: 32
            }
            CodexPanel {
                anchors.fill: parent; view: window.view; shown: window.knowledgeShown
            }
            ChroniclePanel {
                anchors.fill: parent; view: window.view; shown: window.chronicleShown
                onCloseRequested: window.showOnly("")
            }
            ActivitiesPanel {
                id: activitiesPanel
                anchors.fill: parent
                anchors.bottomMargin: 62
                view: window.view; shown: window.activitiesShown; mode: window.activitiesMode
                onCloseRequested: window.showOnly("")
            }
            PathPanel {
                anchors.fill: parent; view: window.view; shown: window.pathShown
                onCloseRequested: window.showOnly("")
            }
            ActiveActivityStrip {
                id: activityStrip
                objectName: "globalActionStrip"
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom; anchors.bottomMargin: 8
                activity: window.view.activeAction || ({})
                compact: true; paused: window.view.paused === true
                visible: (window.view.activeAction || ({})).id !== undefined
                         && !window.knowledgeShown && !window.chronicleShown && !window.pathShown
                z: 28
            }
            PrototypeEventOverlay {
                anchors.fill: parent; notice: window.view.notice || ({})
            }
            CombatOverlay {
                anchors.fill: parent; combat: window.view.combat || ({})
            }
        }
    }
}
