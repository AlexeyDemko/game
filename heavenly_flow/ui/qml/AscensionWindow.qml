import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15
import "ascension"

ApplicationWindow {
    id: window
    visible: true
    width: 1320
    height: 820
    minimumWidth: 1060
    minimumHeight: 700
    color: "transparent"
    title: (game.paused ? "ВРЕМЯ ОСТАНОВЛЕНО · " : "") + "Путь Вознесения"
    flags: Qt.Window | Qt.FramelessWindowHint

    property var game: ascensionBridge.state
    readonly property var scene: game.visual || ({})
    readonly property var reveal: game.reveal || ({})
    property int currentTab: 0
    // Окно без рамы, поэтому полный экран — собственная кнопка и F11.
    property bool fullscreen: false
    onFullscreenChanged: visibility = fullscreen ? Window.FullScreen : Window.Windowed

    Shortcut { sequence: "F11"; onActivated: window.fullscreen = !window.fullscreen }
    Shortcut { sequence: "Esc"; onActivated: if (window.fullscreen) window.fullscreen = false }
    property string worldlyFilter: "available"
    property bool rebirthConfirm: false
    property bool resetConfirm: false
    // Договор первого запуска показывается один раз за сеанс: он не состояние
    // мира, а вежливость по отношению к тому, кто видит игру впервые.
    property bool introDismissed: false
    property bool offlineDismissed: false

    // One model per section. They are created once and only ever have their
    // roles updated in place, so a running bar never flashes and switching
    // tabs never rebuilds a delegate.
    ListModel { id: livelihoodModel }
    ListModel { id: craftModel }
    ListModel { id: tradeModel }
    ListModel { id: shadyModel }
    ListModel { id: cultivationModel }
    ListModel { id: hiddenModel }
    ListModel { id: bodyPathModel }
    ListModel { id: qiPathModel }
    ListModel { id: soulPathModel }

    function rows(category) {
        var result = []
        var source = game.activities || []
        for (var i = 0; i < source.length; ++i)
            if (source[i].category === category) result.push(source[i])
        return result
    }

    function syncModel(target, source) {
        if (target.count !== source.length) {
            target.clear()
            for (var i = 0; i < source.length; ++i) {
                var row = source[i]
                target.append({
                    "activityId": row.id, "activityName": row.name,
                    "descriptionText": row.description, "effectText": row.effect,
                    "gainTextValue": row.gainText, "statusValue": row.status,
                    "unlockTextValue": row.unlockText, "blockedTextValue": row.blockedText,
                    "sourcesValue": row.resourceSources, "opensValue": row.opensText,
                    "priceValue": row.priceText, "activeValue": row.active,
                    "progressValue": row.progress, "levelValue": row.level,
                    "cyclesValue": row.cycles, "xpProgressValue": row.xpProgress,
                    "cycleSecondsValue": row.cycleSeconds, "masteredValue": row.mastered === true,
                    "effectVisibleValue": row.effectVisible === true
                })
            }
            return
        }
        for (var j = 0; j < source.length; ++j) {
            var next = source[j]
            target.setProperty(j, "activityName", next.name)
            target.setProperty(j, "descriptionText", next.description)
            target.setProperty(j, "effectText", next.effect)
            target.setProperty(j, "gainTextValue", next.gainText)
            target.setProperty(j, "statusValue", next.status)
            target.setProperty(j, "unlockTextValue", next.unlockText)
            target.setProperty(j, "blockedTextValue", next.blockedText)
            target.setProperty(j, "sourcesValue", next.resourceSources)
            target.setProperty(j, "opensValue", next.opensText)
            target.setProperty(j, "priceValue", next.priceText)
            target.setProperty(j, "activeValue", next.active)
            target.setProperty(j, "progressValue", next.progress)
            target.setProperty(j, "levelValue", next.level)
            target.setProperty(j, "cyclesValue", next.cycles)
            target.setProperty(j, "xpProgressValue", next.xpProgress)
            target.setProperty(j, "cycleSecondsValue", next.cycleSeconds)
            target.setProperty(j, "masteredValue", next.mastered === true)
            target.setProperty(j, "effectVisibleValue", next.effectVisible === true)
        }
    }

    function syncActivities() {
        syncModel(livelihoodModel, rows("livelihood"))
        syncModel(craftModel, rows("craft"))
        syncModel(tradeModel, rows("trade"))
        syncModel(shadyModel, rows("shady"))
        syncModel(cultivationModel, rows("cultivation"))
        syncModel(hiddenModel, rows("hidden"))
        syncModel(bodyPathModel, rows("body_path"))
        syncModel(qiPathModel, rows("qi_path"))
        syncModel(soulPathModel, rows("soul_path"))
    }

    // Сколько полос раздела переживает фильтр. Аргументы нужны не сами по себе,
    // а чтобы биндинг пересчитывался при смене состояния и фильтра: иначе
    // заголовок «ТОРГОВЛЯ» висит над пустотой.
    function shownIn(model, applyFilter, state, filter) {
        if (!model) return 0
        if (!applyFilter) return model.count
        var shown = 0
        for (var i = 0; i < model.count; ++i) {
            var row = model.get(i)
            if (matchesFilter(row.statusValue, row.masteredValue)) shown += 1
        }
        return shown
    }

    function matchesFilter(status, mastered) {
        // «Доступно» — то, что можно выбрать прямо сейчас, вместе с
        // остановленным: остановленная полоса не исчезает с глаз, иначе игрок
        // теряет из виду то, чем он занят.
        if (worldlyFilter === "available") return status === "available" || status === "blocked"
        // «Без освоенного» убирает полосы, из которых больше нечего извлечь.
        if (worldlyFilter === "unmastered") return !mastered && status !== "locked" && status !== "rumored"
        return true
    }

    function activeRow() {
        var source = game.activities || []
        for (var i = 0; i < source.length; ++i)
            if (source[i].active) return source[i]
        return null
    }

    function blockedRows() {
        var result = []
        var source = game.activities || []
        for (var i = 0; i < source.length; ++i)
            if (source[i].status === "blocked") result.push(source[i])
        return result
    }

    function pathRequirements(option) {
        var parts = []
        var requirements = option.requirements || []
        for (var i = 0; i < requirements.length; ++i) {
            var row = requirements[i]
            parts.push((row.ready ? "✓ " : "○ ") + row.name + " " + row.currentText + "/" + row.requiredText)
        }
        return parts.join("   ·   ")
    }

    function originName() {
        var rows = game.origins || []
        for (var i = 0; i < rows.length; ++i)
            if (rows[i].selected) return rows[i].name
        return "Безродный бедняк"
    }

    onClosing: ascensionBridge.saveNow()
    Component.onCompleted: syncActivities()

    // One section of bars: a heading and its persistent model. Declaring it once
    // keeps nine near-identical blocks out of the window.
    component BarSection: ColumnLayout {
        id: section
        property string title: ""
        property var barModel: null
        property bool applyFilter: false
        property color titleColor: "#725f43"
        // Раздел складывается по клику на заголовок. Пятьдесят две полосы в один
        // столбец нечитаемы даже с фильтром: игрок должен уметь убрать с глаз
        // целую ветвь, а не листать её.
        property bool collapsed: false

        readonly property int shownCount: window.shownIn(section.barModel, section.applyFilter,
                                                         window.game, window.worldlyFilter)
        Layout.fillWidth: true
        visible: shownCount > 0
        spacing: 7

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 26
            radius: 7
            color: headArea.containsMouse ? "#e2d9c6" : "transparent"
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 6; anchors.rightMargin: 8; spacing: 6
                Text {
                    text: section.collapsed ? "▸" : "▾"; color: section.titleColor
                    font.pixelSize: 9
                }
                Text {
                    text: section.title; color: section.titleColor
                    font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.0
                    Layout.fillWidth: true
                }
                Text {
                    text: section.shownCount; color: "#9a8f7a"; font.pixelSize: 8; font.bold: true
                }
            }
            MouseArea {
                id: headArea
                anchors.fill: parent; hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: section.collapsed = !section.collapsed
            }
        }

        // Две колонки, когда места хватает: полоса занятия читается целиком уже
        // при 300 пикселях, а тянуть её на всю ширину — значит гонять глаз.
        GridLayout {
            Layout.fillWidth: true
            visible: !section.collapsed
            columns: width > 660 ? 2 : 1
            columnSpacing: 9
            rowSpacing: 8
            Repeater {
                id: bars
                model: section.barModel
                delegate: ActivityBar {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    visible: !section.applyFilter || window.matchesFilter(model.statusValue, model.masteredValue)
                    activityIdValue: model.activityId; nameValue: model.activityName
                    descriptionValue: model.descriptionText; effectValue: model.effectText
                    gainValue: model.gainTextValue; statusValue: model.statusValue
                    unlockValue: model.unlockTextValue; blockedValue: model.blockedTextValue
                    sourcesValue: model.sourcesValue; opensValue: model.opensValue
                    priceValue: model.priceValue; activeValue: model.activeValue
                    progressValue: model.progressValue; levelValue: model.levelValue
                    masteredValue: model.masteredValue === true
                    effectVisibleValue: model.effectVisibleValue === true
                    cyclesValue: model.cyclesValue; xpValue: model.xpProgressValue
                    secondsValue: model.cycleSecondsValue
                    accentValue: game.accent || "#5d8e82"
                    onChosen: ascensionBridge.selectActivity(activityIdValue)
                }
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: 17
        color: "#eee6d5"
        border.color: "#80745f"
        clip: true

        Canvas {
            anchors.fill: parent
            opacity: 0.28
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = "#839486"
                ctx.globalAlpha = 0.13
                for (var y = 54; y < height; y += 39) {
                    ctx.beginPath(); ctx.moveTo(0, y)
                    ctx.bezierCurveTo(width * .24, y - 8, width * .7, y + 9, width, y - 3); ctx.stroke()
                }
            }
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: 52
                color: game.paused ? "#d5cdbb" : "#ded3bd"
                Behavior on color { ColorAnimation { duration: 300 } }
                MouseArea { anchors.fill: parent; onPressed: window.startSystemMove() }
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 10; spacing: 10
                    Rectangle {
                        width: 29; height: 29; radius: 14; color: "#314f49"
                        Text { anchors.centerIn: parent; text: "道"; color: "#f3e5bf"; font.pixelSize: 14; font.family: "Microsoft YaHei" }
                    }
                    Column {
                        Layout.fillWidth: true; spacing: 1
                        Text { text: "ПУТЬ ВОЗНЕСЕНИЯ"; color: "#30453f"; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1.4 }
                        Text {
                            text: game.paused ? "ВРЕМЯ ОСТАНОВЛЕНО" : "одна жизнь · одно занятие · один следующий шаг"
                            color: game.paused ? "#8a5f3a" : "#7d725f"; font.pixelSize: 8; font.bold: game.paused
                        }
                    }
                    Text {
                        visible: !game.activeActivityId && !game.paused
                        text: "ВЫБЕРИТЕ ПЕРВУЮ ПОЛОСУ"
                        color: "#9a6f2c"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8
                    }
                    Button {
                        implicitWidth: 96; implicitHeight: 29
                        background: Rectangle {
                            radius: 8
                            color: game.paused ? "#8a6a3c" : (parent.hovered ? "#c8bba1" : "#cdc1a9")
                            border.color: game.paused ? "#6c5228" : "#b6a88d"
                        }
                        contentItem: Text {
                            text: game.paused ? "▶  ПРОДОЛЖИТЬ" : "❚❚  ПАУЗА"
                            color: game.paused ? "#fbf1d8" : "#5c5648"
                            font.pixelSize: 8; font.bold: true
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        }
                        onClicked: ascensionBridge.togglePause()
                    }
                    Button {
                        visible: ascensionBridge.soundAvailable
                        implicitWidth: 34; implicitHeight: 31
                        background: Rectangle { radius: 7; color: parent.hovered ? "#c8bba1" : "transparent" }
                        contentItem: Text {
                            text: (game.soundEnabled === false) ? "🔇" : "🔊"
                            color: (game.soundEnabled === false) ? "#9a8f7a" : "#5d584d"
                            font.pixelSize: 12
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        }
                        ToolTip.visible: hovered
                        ToolTip.text: (game.soundEnabled === false) ? "Включить звук" : "Выключить звук"
                        onClicked: ascensionBridge.toggleSound()
                    }
                    Button {
                        implicitWidth: 34; implicitHeight: 31
                        background: Rectangle { radius: 7; color: parent.hovered ? "#c8bba1" : "transparent" }
                        contentItem: Text {
                            text: window.fullscreen ? "⤡" : "⤢"; color: "#5d584d"; font.pixelSize: 13
                            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        }
                        ToolTip.visible: hovered
                        ToolTip.text: window.fullscreen ? "Выйти из полного экрана · F11" : "Полный экран · F11"
                        onClicked: window.fullscreen = !window.fullscreen
                    }
                    Button {
                        implicitWidth: 34; implicitHeight: 31
                        background: Rectangle { radius: 7; color: parent.hovered ? "#c8bba1" : "transparent" }
                        contentItem: Text { text: "—"; color: "#5d584d"; font.pixelSize: 15; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: window.showMinimized()
                    }
                    Button {
                        implicitWidth: 34; implicitHeight: 31
                        background: Rectangle { radius: 7; color: parent.hovered ? "#c68177" : "transparent" }
                        contentItem: Text { text: "×"; color: parent.hovered ? "#fffaf0" : "#5d584d"; font.pixelSize: 19; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: { ascensionBridge.saveNow(); Qt.quit() }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0

                Rectangle {
                    Layout.preferredWidth: 330
                    Layout.fillHeight: true
                    color: "#e5dcc9"
                    border.color: "#c2b396"

                    ColumnLayout {
                        anchors.fill: parent; spacing: 0

                        Item {
                            Layout.fillWidth: true; Layout.preferredHeight: 232; clip: true

                            PathAura {
                                anchors.fill: parent
                                primary: scene.auraPrimary || "#5d8e82"
                                secondary: scene.auraSecondary || "#c6bda6"
                                intensity: game.activeActivityId ? 1.15 : .85
                                breath: scene.auraBreath || 1
                                drift: scene.auraDrift || 1
                                alarmed: window.blockedRows().length > 0
                                frozen: game.paused || false
                            }
                            PortraitStack {
                                anchors.fill: parent
                                candidates: scene.portraitCandidates || []
                                ageTone: scene.ageTone || 0
                                monochrome: scene.monochrome || false
                            }
                            InkMotes {
                                anchors.fill: parent
                                tone: scene.auraPrimary || "#5c6f66"
                                frozen: game.paused || false
                            }
                            Rectangle {
                                anchors.fill: parent
                                gradient: Gradient {
                                    GradientStop { position: 0.55; color: "#00000000" }
                                    GradientStop { position: 1; color: "#e8e5dcc9" }
                                }
                            }
                            CoreSigil {
                                anchors.right: parent.right; anchors.bottom: parent.bottom
                                anchors.rightMargin: 14; anchors.bottomMargin: 12
                                width: 76; height: 76
                                kind: scene.coreSigil || ""
                                mark: scene.craftMark || ""
                                tone: scene.sigilTone || game.accent || "#c99a43"
                                cycleSeconds: window.activeRow() ? window.activeRow().cycleSeconds : 8
                                frozen: game.paused || false
                            }
                            BreakthroughFlash {
                                id: flash
                                anchors.centerIn: parent
                                width: parent.width; height: parent.height
                                tone: game.accent || "#c99a43"
                            }
                            Column {
                                anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 16; spacing: 2
                                Text { text: game.realmName || "Закалка тела"; color: "#2c433d"; font.pixelSize: 17; font.bold: true }
                                Text {
                                    text: (game.sublevel || 1) + "-я ступень  ·  жизнь " + ((game.rebirths || 0) + 1)
                                          + "  ·  " + (scene.ageStageTitle || "")
                                    color: "#786c58"; font.pixelSize: 9
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 7
                            implicitHeight: 62; radius: 10
                            color: game.yearsRemaining <= 10 ? "#ead4c6" : "#d9cfba"
                            border.color: game.yearsRemaining <= 10 ? "#b46f62" : "#b7a78b"
                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 9; spacing: 4
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "ВОЗРАСТ  " + (game.ageText || "16"); color: "#5f594d"; font.pixelSize: 8; font.bold: true; Layout.fillWidth: true }
                                    Text { text: "ПРЕДЕЛ  " + (game.lifespanText || "72"); color: game.yearsRemaining <= 10 ? "#98584f" : "#4f6d63"; font.pixelSize: 8; font.bold: true }
                                }
                                Rectangle {
                                    Layout.fillWidth: true; implicitHeight: 8; radius: 4; color: "#c3b7a3"
                                    Rectangle { height: parent.height; radius: 4; width: parent.width * Math.max(0, Math.min(1, game.lifeProgress || 0)); color: game.yearsRemaining <= 10 ? "#b66e61" : (game.accent || "#5d8e82") }
                                }
                                Text {
                                    text: game.paused ? "время остановлено" : "Осталось приблизительно " + (game.yearsRemainingText || "0") + " лет"
                                    color: "#7c705e"; font.pixelSize: 7; Layout.alignment: Qt.AlignHCenter
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 7; spacing: 2
                            Text {
                                text: (game.originName || "Безродный бедняк") + "  ·  " + (game.supportArtName || "Чистая практика")
                                color: "#8a7d69"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                            }
                            Text { text: game.pathName || "Путь ещё не сформирован"; color: game.accent || "#42655b"; font.pixelSize: 9; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { text: game.pathDescription || ""; color: "#7b705f"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }

                        GridLayout {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 8
                            columns: 3; rowSpacing: 7; columnSpacing: 7
                            Repeater {
                                model: game.resources || []
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true; implicitHeight: 44; radius: 9
                                    color: "#d7ccb6"; border.color: "#b8a88a"
                                    clip: true
                                    // The counter's character sits behind the number like a
                                    // seal stamped on paper, not like an icon badge. Centred,
                                    // because a corner watermark drifts as the card resizes.
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.glyph || ""
                                        color: "#4d6b62"; opacity: .13
                                        font.pixelSize: 34; font.family: "Microsoft YaHei"
                                    }
                                    Column { anchors.centerIn: parent; spacing: 1
                                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.value; color: "#38554e"; font.pixelSize: 12; font.bold: true }
                                        Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.name; color: "#857863"; font.pixelSize: 7 }
                                    }
                                }
                            }
                        }

                        GridLayout {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 8
                            columns: 2; rowSpacing: 6; columnSpacing: 6
                            Repeater {
                                model: game.attributes || []
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true; implicitHeight: 34; radius: 8
                                    color: "#eee5d3"; border.color: "#c9b99d"
                                    RowLayout { anchors.fill: parent; anchors.leftMargin: 9; anchors.rightMargin: 10; spacing: 6
                                        Text { text: modelData.glyph || ""; color: "#6d7f74"; opacity: .55; font.pixelSize: 13; font.family: "Microsoft YaHei" }
                                        Text { text: modelData.name; color: "#746a59"; font.pixelSize: 8; Layout.fillWidth: true }
                                        Text { text: modelData.value; color: "#354f48"; font.pixelSize: 10; font.bold: true }
                                    }
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.topMargin: 10
                            implicitHeight: breakthroughColumn.implicitHeight + 20; radius: 11
                            color: game.breakthrough && game.breakthrough.ready ? "#e7d9b7" : "#dcd2bf"
                            border.color: game.breakthrough && game.breakthrough.ready ? "#be9140" : "#b9aa8e"
                            ColumnLayout {
                                id: breakthroughColumn
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 10; spacing: 6
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "СЛЕДУЮЩИЙ ПРОРЫВ"; color: "#5d584c"; font.pixelSize: 8; font.bold: true; Layout.fillWidth: true }
                                    Text { text: game.breakthrough && game.breakthrough.ready ? "ГОТОВ" : "ОСНОВА"; color: game.breakthrough && game.breakthrough.ready ? "#9a6c25" : "#8d806b"; font.pixelSize: 7; font.bold: true }
                                }
                                Text { text: game.breakthrough && game.breakthrough.atPeak ? "Пик доступного пути" : ((game.breakthrough && game.breakthrough.nextName) || ""); color: "#354b45"; font.pixelSize: 10; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Text {
                                    visible: game.breakthrough && game.breakthrough.cappedByTechnique
                                    text: (game.breakthrough ? game.breakthrough.capText : "") + " Настоящую технику восстанавливают во вкладке «Культивация»."
                                    color: "#96594e"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                }
                                Text {
                                    visible: game.breakthrough && game.breakthrough.isMajor && (game.breakthrough.preparedAids || []).length > 0
                                    text: "Подготовлено: " + ((game.breakthrough ? game.breakthrough.preparedAids : []) || []).length + " из 2"
                                    color: "#7a6a3f"; font.pixelSize: 7; font.bold: true
                                }
                                Repeater {
                                    model: game.breakthrough ? game.breakthrough.requirements || [] : []
                                    delegate: RowLayout {
                                        required property var modelData
                                        Layout.fillWidth: true
                                        Text { text: modelData.ready ? "✓" : "○"; color: modelData.ready ? "#4f7c68" : "#a36e62"; font.pixelSize: 9 }
                                        Text { text: modelData.name; color: "#756b59"; font.pixelSize: 8; Layout.fillWidth: true }
                                        Text {
                                            text: modelData.erased ? "снято талисманом"
                                                                   : (modelData.currentText + " / " + modelData.requiredText)
                                            color: modelData.erased ? "#7d6a8f" : (modelData.ready ? "#426357" : "#8c5f56")
                                            font.pixelSize: 8; font.bold: true
                                        }
                                    }
                                }
                                Button {
                                    visible: !(game.breakthrough && game.breakthrough.atPeak)
                                    Layout.fillWidth: true; implicitHeight: 34
                                    enabled: game.breakthrough && game.breakthrough.ready
                                    background: Rectangle { radius: 8; color: parent.enabled ? (parent.hovered ? "#ad853c" : "#987333") : "#b8ad98" }
                                    contentItem: Text { text: "СОВЕРШИТЬ ПРОРЫВ"; color: parent.enabled ? "#fff4d7" : "#817767"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    onClicked: ascensionBridge.attemptBreakthrough()
                                }
                            }
                        }

                        Item { Layout.fillHeight: true }

                        Rectangle {
                            Layout.fillWidth: true; Layout.leftMargin: 14; Layout.rightMargin: 14; Layout.bottomMargin: 12
                            implicitHeight: 55; radius: 10; color: "#d8cdb7"; border.color: "#b7a688"
                            Column { anchors.fill: parent; anchors.margins: 7; spacing: 3
                                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: "МНОЖИТЕЛИ ТЕКУЩЕЙ ДУШИ"; color: "#756b5a"; font.pixelSize: 7; font.bold: true }
                                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: "культивация ×" + (game.cultivationMultiplier || 1).toFixed(2) + "   ·   труд ×" + (game.livelihoodMultiplier || 1).toFixed(2) + "   ·   опыт ×" + (game.xpMultiplier || 1).toFixed(2); color: "#3e5b53"; font.pixelSize: 7; font.bold: true }
                            }
                        }
                    }
                }


                // ---------------------------------- «что я делаю»: занятия
                // Левая половина окна не переключается и не листается вместе с
                // остальным: то, чем игрок занят прямо сейчас, обязано быть на
                // одном месте всю партию.
                ColumnLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Layout.minimumWidth: 330
                    spacing: 0

                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 45; color: "#e8dfcd"
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 5
                            Text {
                                text: "ЧЕМ ЗАНЯТЬСЯ"; color: "#725f43"
                                font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.0; Layout.fillWidth: true
                            }
                            Repeater {
                                model: [["available", "ДОСТУПНО"], ["unmastered", "БЕЗ ОСВОЕННОГО"], ["all", "ПОКАЗАТЬ ВСЁ"]]
                                delegate: Rectangle {
                                    required property var modelData
                                    implicitWidth: filterText.implicitWidth + 16; implicitHeight: 22; radius: 11
                                    color: window.worldlyFilter === modelData[0] ? "#d3c6a9" : "transparent"
                                    border.color: window.worldlyFilter === modelData[0] ? "#b09863" : "#c9bda4"
                                    Text { id: filterText; anchors.centerIn: parent; text: modelData[1]; color: "#6d6252"; font.pixelSize: 7; font.bold: true }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: window.worldlyFilter = modelData[0] }
                                }
                            }
                        }
                    }

                    ScrollView {
                        id: practiceScroll
                        // Ширина задаётся явно, иначе ScrollView выводит её из
                        // содержимого, содержимое — из ScrollView, и связь
                        // замыкается: колонка схлопывается в минимум.
                        contentWidth: availableWidth
                        Layout.fillWidth: true; Layout.fillHeight: true
                        clip: true
                        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                        ColumnLayout {
                            x: 14; width: practiceScroll.availableWidth - 28; spacing: 9

                            BarSection { title: "ОБЩИЕ ПРАКТИКИ"; barModel: cultivationModel; applyFilter: true; titleColor: "#42655b" }
                            BarSection { title: "МИРСКОЙ ТРУД"; barModel: livelihoodModel; applyFilter: true }
                            BarSection { title: "РЕМЁСЛА И ОБРЯДЫ"; barModel: craftModel; applyFilter: true; titleColor: "#6a6144" }
                            BarSection { title: "ТОРГОВЛЯ"; barModel: tradeModel; applyFilter: true; titleColor: "#6b5a3d" }
                            BarSection { title: "ТЁМНЫЕ ДЕЛА"; barModel: shadyModel; applyFilter: true; titleColor: "#6d4f4a" }
                            BarSection { title: "СКРЫТЫЕ ПРАКТИКИ"; barModel: hiddenModel; applyFilter: true; titleColor: "#6f5a7d" }
                            BarSection { title: "ПРАКТИКИ АЛМАЗНОГО ТЕЛА"; barModel: bodyPathModel; applyFilter: true; titleColor: "#875f3b" }
                            BarSection { title: "ПРАКТИКИ НЕФРИТОВОГО ПОТОКА"; barModel: qiPathModel; applyFilter: true; titleColor: "#3f7168" }
                            BarSection { title: "ПРАКТИКИ БЕЗМОЛВНОГО ЗЕРКАЛА"; barModel: soulPathModel; applyFilter: true; titleColor: "#6f638e" }
                            Item { Layout.preferredHeight: 8 }
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0
                    Layout.minimumWidth: 330

                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 45; color: "#e8dfcd"
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 6
                            Repeater {
                                model: ["ПРОРЫВ", "УЧЕНИЕ", "ПАМЯТЬ"]
                                delegate: Rectangle {
                                    required property int index
                                    required property var modelData
                                    implicitWidth: tabText.implicitWidth + 24; implicitHeight: 28; radius: 8
                                    color: window.currentTab === index ? "#d3c6a9" : "transparent"
                                    border.color: window.currentTab === index ? "#b09863" : "transparent"
                                    Behavior on color { ColorAnimation { duration: 180 } }
                                    Text {
                                        id: tabText
                                        anchors.centerIn: parent; text: modelData
                                        color: window.currentTab === index ? "#4c412c" : "#8a7d69"
                                        font.pixelSize: 9; font.bold: window.currentTab === index; font.letterSpacing: .8
                                    }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: window.currentTab = index }
                                }
                            }
                            Item { Layout.fillWidth: true }
                            Rectangle {
                                implicitWidth: daoText.implicitWidth + 18; implicitHeight: 25; radius: 12; color: "#dfcfaa"; border.color: "#b58f48"
                                Text { id: daoText; anchors.centerIn: parent; text: "ДАО  " + (game.daoPoints || 0); color: "#765925"; font.pixelSize: 9; font.bold: true }
                            }
                        }
                    }

                    StackLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        currentIndex: window.currentTab

                        // ------------------------------------------ «Жизнь»
                        ScrollView {
                            id: lifeScroll
                            // Ширина задаётся явно, иначе ScrollView выводит её из
                            // содержимого, содержимое — из ScrollView, и связь
                            // замыкается: колонка схлопывается в минимум.
                            contentWidth: availableWidth
                            clip: true
                            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            ColumnLayout {
                                x: 14; width: lifeScroll.availableWidth - 28; spacing: 10

                                // Полоса цикла живёт слева, на самой карточке
                                // занятия. Повторять её здесь незачем: правая
                                // половина отвечает на другой вопрос — куда
                                // ведёт то, что ты делаешь, и сколько это займёт.
                                Rectangle {
                                    Layout.fillWidth: true; Layout.topMargin: 12
                                    implicitHeight: goalColumn.implicitHeight + 24; radius: 13
                                    color: "#e7ddca"; border.color: window.blockedRows().length ? "#b4685c" : "#bca984"
                                    ColumnLayout {
                                        id: goalColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 7
                                        RowLayout {
                                            Layout.fillWidth: true
                                            Text {
                                                text: "СЛЕДУЮЩИЙ ПРОРЫВ"; color: "#65563e"
                                                font.pixelSize: 9; font.bold: true; font.letterSpacing: .8; Layout.fillWidth: true
                                            }
                                            Text {
                                                text: game.activeName ? ("идёт: " + game.activeName) : "занятие не выбрано"
                                                color: game.activeName ? "#517066" : "#a1554a"; font.pixelSize: 8; font.bold: true
                                                elide: Text.ElideRight; Layout.maximumWidth: parent.width * .5
                                            }
                                        }
                                        Text {
                                            text: game.breakthrough ? (game.breakthrough.atPeak ? "Пик пути достигнут." : game.breakthrough.nextName) : ""
                                            color: "#354b45"; font.pixelSize: 13; font.bold: true
                                            wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: game.forecast || []
                                            delegate: ColumnLayout {
                                                required property var modelData
                                                Layout.fillWidth: true; spacing: 2
                                                RowLayout {
                                                    Layout.fillWidth: true
                                                    Text {
                                                        text: modelData.ready ? "✓" : (modelData.feeds ? "▸" : "○")
                                                        color: modelData.ready ? "#4f7c68" : (modelData.feeds ? "#517066" : "#a36e62")
                                                        font.pixelSize: 9
                                                    }
                                                    Text { text: modelData.name; color: "#756b59"; font.pixelSize: 9; Layout.fillWidth: true }
                                                    Text {
                                                        text: modelData.erased ? "снято талисманом"
                                                                               : (modelData.currentText + " / " + modelData.requiredText)
                                                        color: modelData.erased ? "#7d6a8f" : (modelData.ready ? "#426357" : "#8c5f56")
                                                        font.pixelSize: 9; font.bold: true
                                                    }
                                                }
                                                Item {
                                                    Layout.fillWidth: true; Layout.preferredHeight: 6
                                                    Rectangle { anchors.fill: parent; radius: 3; color: "#cdc2ae" }
                                                    Rectangle {
                                                        height: parent.height; radius: 3
                                                        width: parent.width * Math.max(0, Math.min(1, modelData.progress))
                                                        color: modelData.ready ? "#6d8f6b" : (modelData.feeds ? (game.accent || "#5d8e82") : "#b3a68e")
                                                        Behavior on width { SmoothedAnimation { velocity: 300; duration: 300 } }
                                                    }
                                                }
                                                Text {
                                                    visible: modelData.etaText !== ""
                                                    text: modelData.feeds ? ("при этом занятии — " + modelData.etaText) : modelData.etaText
                                                    color: modelData.feeds ? "#517066" : "#9a8f7a"
                                                    font.pixelSize: 7; font.italic: !modelData.feeds
                                                    wrapMode: Text.WordWrap; Layout.fillWidth: true
                                                }
                                            }
                                        }
                                        Text {
                                            visible: game.breakthrough && game.breakthrough.needsPath
                                            text: "Пора избрать путь Основания — вкладка «Учение»."
                                            color: "#8a6a2f"; font.pixelSize: 8; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Text {
                                            visible: game.breakthrough && game.breakthrough.ready
                                            text: "Основа готова — прорыв можно совершить прямо сейчас."
                                            color: "#4f7165"; font.pixelSize: 8; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Text {
                                            visible: (game.forecast || []).length > 0 && !(game.forecast || []).some(function (row) { return row.feeds })
                                            text: "Ни одно из требований не растёт от текущего занятия — жизнь идёт, а прорыв не приближается."
                                            color: "#976a5c"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Text {
                                            visible: window.activeRow() !== null && window.activeRow().priceText !== ""
                                            text: window.activeRow() ? "Цена занятия: " + window.activeRow().priceText : ""
                                            color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: game.breakthrough && game.breakthrough.isMajor
                                    Layout.fillWidth: true
                                    implicitHeight: prepColumn.implicitHeight + 24; radius: 13
                                    color: "#e3d9c0"; border.color: "#a89065"
                                    ColumnLayout {
                                        id: prepColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 6
                                        Text { text: "ПОДГОТОВКА БОЛЬШОГО ПРОРЫВА"; color: "#6c542f"; font.pixelSize: 10; font.bold: true; font.letterSpacing: .8 }
                                        Text {
                                            text: "Не больше двух средств. Каждое — обмен, а не налог: требования падают, качество растёт, но за это платят чистотой достижения."
                                            color: "#786d5c"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: game.breakthrough ? game.breakthrough.aids || [] : []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: aidColumn.implicitHeight + 16; radius: 9
                                                color: modelData.selected ? "#e7d7b0" : "#eee5d3"
                                                border.width: modelData.selected ? 2 : 1
                                                border.color: modelData.selected ? "#a2833f" : (modelData.enabled ? "#c5b18a" : "#cec3ad")
                                                opacity: modelData.enabled ? 1 : .65
                                                ColumnLayout {
                                                    id: aidColumn
                                                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; spacing: 2
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text { text: modelData.name; color: "#4e5147"; font.pixelSize: 9; font.bold: true; Layout.fillWidth: true }
                                                        Text { text: modelData.costText; color: "#7b7160"; font.pixelSize: 7 }
                                                        Button {
                                                            implicitWidth: 96; implicitHeight: 25; enabled: modelData.enabled
                                                            background: Rectangle { radius: 7; color: parent.enabled ? (modelData.selected ? "#8a6a3c" : (parent.hovered ? "#94713a" : "#806032")) : "#c6bba6" }
                                                            contentItem: Text { text: modelData.selected ? "ОТЛОЖИТЬ" : "ПОДГОТОВИТЬ"; color: parent.enabled ? "#fff0ce" : "#877d6a"; font.pixelSize: 7; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                            onClicked: ascensionBridge.toggleAid(modelData.id)
                                                        }
                                                    }
                                                    Text { text: modelData.effect; color: "#4f7165"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { text: "Цена: " + modelData.price; color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: window.blockedRows().length > 0
                                    Layout.fillWidth: true
                                    implicitHeight: warningColumn.implicitHeight + 22; radius: 12
                                    color: "#ead4c6"; border.color: "#b4685c"
                                    ColumnLayout {
                                        id: warningColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 4
                                        Text { text: "ЗАНЯТИЕ ОСТАНОВЛЕНО"; color: "#8b4a3f"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Repeater {
                                            model: window.blockedRows()
                                            delegate: ColumnLayout {
                                                required property var modelData
                                                Layout.fillWidth: true; spacing: 1
                                                Text { text: modelData.name + " — " + modelData.blockedText; color: "#8c5045"; font.pixelSize: 8; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                Text { text: modelData.resourceSources; color: "#8a6a5f"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                            }
                                        }
                                    }
                                }


                                Rectangle {
                                    visible: (game.codex || []).length > 0
                                    Layout.fillWidth: true; Layout.bottomMargin: 14
                                    implicitHeight: recentColumn.implicitHeight + 22; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: recentColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 5
                                        Text { text: "ПОСЛЕДНИЕ ОТКРЫТИЯ"; color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Repeater {
                                            model: game.codex || []
                                            delegate: ColumnLayout {
                                                required property var modelData
                                                Layout.fillWidth: true; spacing: 1
                                                Text {
                                                    text: (modelData.level === "understood" ? "◆  " : "◇  ") + modelData.name
                                                    color: modelData.level === "understood" ? "#4f7165" : "#8a7d69"
                                                    font.pixelSize: 9; font.bold: true
                                                }
                                                Text {
                                                    text: modelData.text; color: "#7b7160"; font.pixelSize: 7
                                                    font.italic: modelData.level !== "understood"
                                                    wrapMode: Text.WordWrap; Layout.fillWidth: true
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        // ------------------------------------ «Культивация»
                        ScrollView {
                            id: artScroll
                            // Ширина задаётся явно, иначе ScrollView выводит её из
                            // содержимого, содержимое — из ScrollView, и связь
                            // замыкается: колонка схлопывается в минимум.
                            contentWidth: availableWidth
                            clip: true
                            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            ColumnLayout {
                                x: 14; width: artScroll.availableWidth - 28; spacing: 9

                                Rectangle {
                                    visible: game.breakthrough && game.breakthrough.needsPath
                                    Layout.fillWidth: true; Layout.topMargin: 12
                                    implicitHeight: pathChoiceColumn.implicitHeight + 24; radius: 13
                                    color: "#e1d7c3"; border.color: "#aa8d5a"
                                    ColumnLayout {
                                        id: pathChoiceColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 7
                                        Text { text: "ТРИ ВАРИАНТА ДУХОВНОГО ОСНОВАНИЯ"; color: "#6c542f"; font.pixelSize: 10; font.bold: true; font.letterSpacing: .8 }
                                        Text { text: "Занятия этой жизни открыли варианты. Выбери один перед прорывом — остальные семейства практик закроются до самой смерти."; color: "#786d5c"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Repeater {
                                            model: game.breakthrough ? game.breakthrough.options || [] : []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: optionColumn.implicitHeight + 18; radius: 9
                                                color: modelData.selected ? "#e7d7b0" : "#eee5d3"
                                                border.width: modelData.selected ? 2 : 1
                                                border.color: modelData.selected ? modelData.color : (modelData.eligible ? "#a89065" : "#c2b7a3")
                                                ColumnLayout {
                                                    id: optionColumn
                                                    anchors.fill: parent; anchors.margins: 9; spacing: 3
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text { text: modelData.name; color: modelData.eligible ? "#3f514b" : "#82796b"; font.pixelSize: 9; font.bold: true; Layout.fillWidth: true }
                                                        Button {
                                                            implicitWidth: 88; implicitHeight: 27; enabled: modelData.eligible && !modelData.selected
                                                            background: Rectangle { radius: 7; color: parent.enabled ? modelData.color : "#c1b6a2" }
                                                            contentItem: Text { text: modelData.selected ? "ВЫБРАН" : (modelData.eligible ? "ИЗБРАТЬ" : "ЗАКРЫТ"); color: parent.enabled ? "#fff4dc" : "#837969"; font.pixelSize: 7; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                            onClicked: ascensionBridge.selectPath(modelData.id)
                                                        }
                                                    }
                                                    Text { text: modelData.strength + "  " + modelData.weakness; color: "#756a59"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { text: window.pathRequirements(modelData); color: modelData.eligible ? "#4f7165" : "#956a5f"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: window.reveal.technique === true
                                    Layout.fillWidth: true; Layout.topMargin: game.breakthrough && game.breakthrough.needsPath ? 2 : 12
                                    implicitHeight: techniqueColumn.implicitHeight + 22; radius: 12
                                    color: "#e3d9c0"; border.color: "#a89065"
                                    ColumnLayout {
                                        id: techniqueColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 4
                                        Text { text: "ГЛАВНАЯ ТЕХНИКА"; color: "#6c542f"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Text { text: (game.technique ? game.technique.currentName : ""); color: "#3f514b"; font.pixelSize: 12; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { text: (game.technique ? game.technique.currentDescription : ""); color: "#7b7160"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { text: "+ " + (game.technique ? game.technique.strength : ""); color: "#4f7165"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { visible: window.reveal.techniqueCeiling === true; text: "− " + (game.technique ? game.technique.weakness : ""); color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text {
                                            visible: window.reveal.techniqueCeiling === true
                                            text: "Потолок: " + (game.technique ? game.technique.realmCapName : "") + "   ·   фрагментов смысла: " + (game.technique ? game.technique.fragments : "0")
                                            color: "#8a7d69"; font.pixelSize: 7
                                        }
                                        Rectangle {
                                            visible: game.technique && game.technique.targetName !== ""
                                            Layout.fillWidth: true; Layout.topMargin: 4
                                            implicitHeight: restoreColumn.implicitHeight + 16; radius: 9
                                            color: "#eee5d3"; border.color: "#c5b18a"
                                            ColumnLayout {
                                                id: restoreColumn
                                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; spacing: 2
                                                RowLayout {
                                                    Layout.fillWidth: true
                                                    Text { text: "Можно восстановить: " + (game.technique ? game.technique.targetName : ""); color: "#4e5147"; font.pixelSize: 9; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Button {
                                                        implicitWidth: 128; implicitHeight: 27
                                                        enabled: game.technique && game.technique.canRestore
                                                        background: Rectangle { radius: 7; color: parent.enabled ? (parent.hovered ? "#94713a" : "#806032") : "#c6bba6" }
                                                        contentItem: Text { text: "ВОССТАНОВИТЬ · " + (game.technique ? game.technique.targetCost : 0); color: parent.enabled ? "#fff0ce" : "#877d6a"; font.pixelSize: 7; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                        onClicked: ascensionBridge.restoreTechnique()
                                                    }
                                                }
                                                Text { text: (game.technique ? game.technique.targetDescription : ""); color: "#7b7160"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                Text { visible: game.technique && !game.technique.canRestore; text: "Пока нельзя: " + (game.technique ? game.technique.blockedText : ""); color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                            }
                                        }
                                        // Незакрытая цепочка улик — это цель, а не
                                        // молчание: видно, сколько найдено и сколько
                                        // ещё нет.
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.topMargin: 4; spacing: 3
                                            visible: game.technique && (game.technique.clues || []).length > 0
                                            Text { text: "ЦЕПОЧКИ УЛИК"; color: "#65563e"; font.pixelSize: 8; font.bold: true; font.letterSpacing: .8 }
                                            Repeater {
                                                model: (game.technique ? game.technique.clues : []) || []
                                                delegate: ColumnLayout {
                                                    required property var modelData
                                                    Layout.fillWidth: true; spacing: 1
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text {
                                                            text: modelData.name; Layout.fillWidth: true
                                                            color: modelData.complete ? "#4f7165" : "#7b7160"
                                                            font.pixelSize: 8; font.bold: true
                                                        }
                                                        Text {
                                                            text: modelData.found + " / " + modelData.total
                                                            color: modelData.complete ? "#4f7165" : "#9a8f7a"
                                                            font.pixelSize: 7; font.bold: true
                                                        }
                                                    }
                                                    Text {
                                                        text: (modelData.clueNames || []).join("  ·  ")
                                                        color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                                    }
                                                }
                                            }
                                        }
                                        Button {
                                            visible: game.canDevour || false
                                            Layout.fillWidth: true; implicitHeight: 30; Layout.topMargin: 4
                                            background: Rectangle { radius: 8; color: parent.hovered ? "#7c6a8f" : "#6a5a7d" }
                                            contentItem: Text { text: "СЪЕСТЬ СОБСТВЕННОЕ ОСНОВАНИЕ"; color: "#f4ecf7"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                            onClicked: ascensionBridge.devourAttainment()
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: (game.cellName || "") !== ""
                                    Layout.fillWidth: true
                                    implicitHeight: doctrineColumn.implicitHeight + 20; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: doctrineColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 3
                                        Text {
                                            text: game.cellLocked ? "ДОКТРИНА ЭТОЙ ЖИЗНИ" : "К ЧЕМУ ВЕДЁТ ТЕКУЩИЙ НАБОР"
                                            color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8
                                        }
                                        Text { text: (game.cellName || "") + "   ·   " + (game.cellColumn || ""); color: "#3f514b"; font.pixelSize: 11; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { text: "+ " + (game.cellStrength || ""); color: "#4f7165"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { text: "− " + (game.cellWeakness || ""); color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text {
                                            visible: !game.cellLocked
                                            text: "Доктрина закрепится в момент Возведения основания — до тех пор ремесло ещё можно сменить."
                                            color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: window.reveal.doctrine === true
                                    Layout.fillWidth: true
                                    implicitHeight: artColumn.implicitHeight + 20; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: artColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 3
                                        Text { text: "РЕМЕСЛО ЭТОЙ ЖИЗНИ"; color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Text {
                                            text: "В момент Возведения основания игра посмотрит, чем ты занимался на самом деле, и это решит, каким выйдет учение — не меню, а прожитая жизнь."
                                            color: "#7b7160"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Text { text: game.supportArtName || "Чистая практика"; color: "#3f514b"; font.pixelSize: 11; font.bold: true }
                                        Text { text: game.supportArtDescription || ""; color: "#7b7160"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text {
                                            text: "Глубина ремесла: " + (game.supportArtDepth || 0) + " из 8 — ниже восьми учение остаётся чистой практикой."
                                            color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }
                                }

                                Item { Layout.preferredHeight: 8 }
                            }
                        }

                        // -------------------------------------------- «Дао»
                        ScrollView {
                            id: memoryScroll
                            // Ширина задаётся явно, иначе ScrollView выводит её из
                            // содержимого, содержимое — из ScrollView, и связь
                            // замыкается: колонка схлопывается в минимум.
                            contentWidth: availableWidth
                            clip: true
                            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            ColumnLayout {
                                x: 14; width: memoryScroll.availableWidth - 28; spacing: 9

                                Rectangle {
                                    visible: window.reveal.origins === true
                                    Layout.fillWidth: true; Layout.topMargin: 12
                                    implicitHeight: originColumn.implicitHeight + 24; radius: 13
                                    color: "#e1d7c3"; border.color: "#aa8d5a"
                                    ColumnLayout {
                                        id: originColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 7
                                        Text { text: "СЛЕДУЮЩЕЕ РОЖДЕНИЕ"; color: "#6c542f"; font.pixelSize: 10; font.bold: true; font.letterSpacing: .8 }
                                        Text {
                                            text: "Происхождение не покупается за Дао — его открывает прожитая жизнь. Оно даёт одну-две ранние возможности и одну настоящую слабость."
                                            color: "#786d5c"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: game.origins || []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: originEntry.implicitHeight + 16; radius: 9
                                                color: modelData.selected ? "#e7d7b0" : (modelData.unlocked ? "#eee5d3" : "#e2dac8")
                                                border.width: modelData.selected ? 2 : 1
                                                border.color: modelData.selected ? "#a2833f" : (modelData.unlocked ? "#c5b18a" : "#cec3ad")
                                                opacity: modelData.unlocked ? 1 : .7
                                                ColumnLayout {
                                                    id: originEntry
                                                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; spacing: 2
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text {
                                                            text: modelData.name + (modelData.current ? "  ·  нынешнее" : "")
                                                            color: modelData.unlocked ? "#4e5147" : "#8a8272"
                                                            font.pixelSize: 9; font.bold: true; Layout.fillWidth: true
                                                        }
                                                        Button {
                                                            implicitWidth: 92; implicitHeight: 25
                                                            enabled: modelData.unlocked && !modelData.selected
                                                            background: Rectangle { radius: 7; color: parent.enabled ? (parent.hovered ? "#94713a" : "#806032") : "#c6bba6" }
                                                            contentItem: Text { text: modelData.selected ? "ИЗБРАНО" : (modelData.unlocked ? "ИЗБРАТЬ" : "ЗАКРЫТО"); color: parent.enabled ? "#fff0ce" : "#877d6a"; font.pixelSize: 7; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                            onClicked: ascensionBridge.selectNextOrigin(modelData.id)
                                                        }
                                                    }
                                                    Text { text: modelData.description; color: "#7b7160"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { visible: modelData.unlocked; text: "+ " + modelData.benefit; color: "#4f7165"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { visible: modelData.unlocked; text: "− " + modelData.price; color: "#976a5c"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { visible: !modelData.unlocked; text: "Откроется: " + modelData.unlockText; color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: window.reveal.memories === true
                                    Layout.fillWidth: true
                                    implicitHeight: memoryColumn.implicitHeight + 24; radius: 13
                                    color: "#e1d7c3"; border.color: "#aa8d5a"
                                    ColumnLayout {
                                        id: memoryColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; spacing: 7
                                        RowLayout {
                                            Layout.fillWidth: true
                                            Text { text: "ЧТО ДУША УНЕСЁТ С СОБОЙ"; color: "#6c542f"; font.pixelSize: 10; font.bold: true; font.letterSpacing: .8; Layout.fillWidth: true }
                                            Text {
                                                text: ((game.memories || []).filter(function (row) { return row.selected }).length) + " / " + (game.memorySlots || 1)
                                                color: "#856f49"; font.pixelSize: 9; font.bold: true
                                            }
                                        }
                                        Text {
                                            text: "Воспоминание — не множитель, а одна конкретная вещь, которую душа отказалась забыть. Помнить можно только то, что эта жизнь действительно делала."
                                            color: "#786d5c"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: game.memories || []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: memoryEntry.implicitHeight + 14; radius: 9
                                                color: modelData.selected ? "#e7d7b0" : (modelData.available ? "#eee5d3" : "#e2dac8")
                                                border.width: modelData.selected ? 2 : 1
                                                border.color: modelData.selected ? "#a2833f" : (modelData.available ? "#c5b18a" : "#cec3ad")
                                                opacity: modelData.available ? 1 : .65
                                                ColumnLayout {
                                                    id: memoryEntry
                                                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; spacing: 2
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text { text: modelData.name; color: modelData.available ? "#4e5147" : "#8a8272"; font.pixelSize: 9; font.bold: true; Layout.fillWidth: true }
                                                        Button {
                                                            implicitWidth: 92; implicitHeight: 25; enabled: modelData.available
                                                            background: Rectangle { radius: 7; color: parent.enabled ? (modelData.selected ? "#8a6a3c" : (parent.hovered ? "#94713a" : "#806032")) : "#c6bba6" }
                                                            contentItem: Text { text: modelData.selected ? "ЗАБЫТЬ" : (modelData.available ? "ПОМНИТЬ" : "НЕ БЫЛО"); color: parent.enabled ? "#fff0ce" : "#877d6a"; font.pixelSize: 7; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                            onClicked: ascensionBridge.toggleMemory(modelData.id)
                                                        }
                                                    }
                                                    Text { text: modelData.available ? modelData.description : modelData.unavailableText; color: "#7b7160"; font.pixelSize: 7; font.italic: !modelData.available; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: legacyColumn.implicitHeight + 26; radius: 13
                                    color: "#ded2b9"; border.color: "#b99b61"
                                    ColumnLayout {
                                        id: legacyColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 13; spacing: 8
                                        RowLayout {
                                            Layout.fillWidth: true
                                            ColumnLayout { Layout.fillWidth: true; spacing: 2
                                                Text { text: "НАСЛЕДИЕ ДУШИ"; color: "#735728"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.0 }
                                                Text { text: "Перерождение сбросит жизнь и занятия, но сохранит купленные множители, кодекс и открытые рождения."; color: "#786e5d"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                            }
                                            Text { text: "перерождений: " + (game.rebirths || 0); color: "#856f49"; font.pixelSize: 8 }
                                        }
                                        Repeater {
                                            model: game.metaUpgrades || []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: 48; radius: 9; color: "#ece2ce"; border.color: "#c5b18a"
                                                RowLayout { anchors.fill: parent; anchors.leftMargin: 11; anchors.rightMargin: 8; spacing: 9
                                                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                                                        Text { text: modelData.name + "  ·  ранг " + modelData.level; color: "#4e5147"; font.pixelSize: 9; font.bold: true }
                                                        Text { text: modelData.description; color: "#7b7160"; font.pixelSize: 7 }
                                                    }
                                                    Button {
                                                        implicitWidth: 83; implicitHeight: 31; enabled: modelData.affordable
                                                        background: Rectangle { radius: 7; color: parent.enabled ? (parent.hovered ? "#94713a" : "#806032") : "#c0b49f" }
                                                        contentItem: Text { text: modelData.atCap ? "ПРЕДЕЛ" : modelData.cost + " ДАО"; color: parent.enabled ? "#fff0ce" : "#897e6b"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                        onClicked: ascensionBridge.buyMetaUpgrade(modelData.id)
                                                    }
                                                }
                                            }
                                        }
                                        Button {
                                            Layout.fillWidth: true; implicitHeight: 40; enabled: (game.reincarnationGain || 0) > 0
                                            background: Rectangle { radius: 9; color: parent.enabled ? (parent.hovered ? "#476c62" : "#38594f") : "#b8ad99" }
                                            contentItem: Text { text: parent.enabled ? ((game.breakthrough && game.breakthrough.atPeak ? "ЗАВЕРШИТЬ ПУТЬ" : "ПЕРЕРОДИТЬСЯ") + "  ·  +" + game.reincarnationGain + " ДАО") : "ОТКРОЕТСЯ ПРИ СОБИРАНИИ ЦИ"; color: parent.enabled ? "#f5ead0" : "#817666"; font.pixelSize: 9; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                            onClicked: window.rebirthConfirm = true
                                        }
                                    }
                                }

                                // Известное, но не достигнутое. Кодекс говорит о
                                // прошлом, эта карта — о том, ради чего начинают
                                // следующую жизнь.
                                Rectangle {
                                    visible: (game.fates || []).length > 0
                                    Layout.fillWidth: true
                                    implicitHeight: fatesColumn.implicitHeight + 22; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: fatesColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 6
                                        RowLayout {
                                            Layout.fillWidth: true
                                            Text { text: "СУДЬБЫ"; color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8; Layout.fillWidth: true }
                                            Text {
                                                text: ((game.fates || []).filter(function (row) { return row.reached }).length) + " / " + (game.fates || []).length
                                                color: "#8a7d69"; font.pixelSize: 8; font.bold: true
                                            }
                                        }
                                        Repeater {
                                            model: game.fates || []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: fateRow.implicitHeight + 14; radius: 9
                                                color: modelData.reached ? "#ece2ce" : "#ded6c4"
                                                border.color: modelData.reached ? "#a8b39a" : "#c6bba4"
                                                ColumnLayout {
                                                    id: fateRow
                                                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 7; spacing: 2
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text { text: modelData.reached ? "◆" : "◌"; color: modelData.reached ? "#4f7165" : "#a2977f"; font.pixelSize: 9 }
                                                        Text {
                                                            text: modelData.name; Layout.fillWidth: true
                                                            color: modelData.reached ? "#4e5147" : "#807865"
                                                            font.pixelSize: 9; font.bold: true; font.italic: !modelData.reached
                                                        }
                                                        Text {
                                                            text: modelData.kind === "technique" ? "ТЕХНИКА" : "УЧЕНИЕ"
                                                            color: "#9a8f7a"; font.pixelSize: 7; font.bold: true
                                                        }
                                                    }
                                                    Text { text: modelData.hint; color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text {
                                                        visible: modelData.reached
                                                        text: modelData.strength + "  ·  " + modelData.weakness
                                                        color: "#7b7160"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: codexColumn.implicitHeight + 22; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: codexColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 6
                                        Text { text: "КОДЕКС"; color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Text {
                                            visible: (game.codex || []).length === 0
                                            text: "Пока пусто. Повторяемое занятие рано или поздно замечает то, чего не видит случайный прохожий."
                                            color: "#8a7d69"; font.pixelSize: 8; font.italic: true; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: game.codex || []
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true; implicitHeight: entryColumn.implicitHeight + 16; radius: 9
                                                color: modelData.level === "understood" ? "#ece2ce" : "#e2dac8"
                                                border.color: modelData.level === "understood" ? "#a8b39a" : "#cabfa8"
                                                ColumnLayout {
                                                    id: entryColumn
                                                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8; spacing: 2
                                                    RowLayout {
                                                        Layout.fillWidth: true
                                                        Text { text: modelData.level === "understood" ? "◆" : "◇"; color: modelData.level === "understood" ? "#4f7165" : "#9a8f7a"; font.pixelSize: 9 }
                                                        Text { text: modelData.name; color: "#4e5147"; font.pixelSize: 9; font.bold: true; Layout.fillWidth: true }
                                                        Text { text: modelData.level === "understood" ? "ПОНЯТО" : "СЛУХ"; color: modelData.level === "understood" ? "#4f7165" : "#9a8f7a"; font.pixelSize: 7; font.bold: true }
                                                    }
                                                    Text { text: modelData.text; color: "#7b7160"; font.pixelSize: 7; font.italic: modelData.level !== "understood"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                    Text { text: "Условие: " + modelData.conditionText; color: "#8a7d69"; font.pixelSize: 7; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    visible: game.chronicle && game.chronicle.length > 0
                                    Layout.fillWidth: true
                                    implicitHeight: chronicleColumn.implicitHeight + 22; radius: 12
                                    color: "#e7ddca"; border.color: "#bca984"
                                    ColumnLayout {
                                        id: chronicleColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 5
                                        Text { text: "ЛЕТОПИСЬ ЖИЗНЕЙ"; color: "#65563e"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Repeater {
                                            model: game.chronicle || []
                                            delegate: RowLayout {
                                                required property var modelData
                                                Layout.fillWidth: true
                                                Text { text: "№" + modelData.life; color: "#8c7450"; font.pixelSize: 7; font.bold: true }
                                                Text { text: modelData.path + " · " + modelData.realm; color: "#4c5e57"; font.pixelSize: 7; Layout.fillWidth: true; elide: Text.ElideRight }
                                                Text { text: modelData.age + " лет  ·  +" + modelData.dao + " Дао"; color: "#806435"; font.pixelSize: 7; font.bold: true }
                                            }
                                        }
                                    }
                                }

                                Rectangle {
                                    Layout.fillWidth: true; Layout.bottomMargin: 16
                                    implicitHeight: resetColumn.implicitHeight + 22; radius: 12
                                    color: "#e4d8cd"; border.color: "#bda093"
                                    ColumnLayout {
                                        id: resetColumn
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11; spacing: 6
                                        Text { text: "НАЧАТЬ СНАЧАЛА"; color: "#8a6153"; font.pixelSize: 9; font.bold: true; font.letterSpacing: .8 }
                                        Text {
                                            text: "Полный сброс: все жизни, очки Дао, наследия, летопись, кодекс и открытые рождения исчезнут. Это не перерождение — это чистый лист."
                                            color: "#7b6e63"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                        Button {
                                            Layout.fillWidth: true; implicitHeight: 32
                                            background: Rectangle { radius: 8; color: parent.hovered ? "#b7796b" : "#c9a294"; border.color: "#a06d5f" }
                                            contentItem: Text { text: "СТЕРЕТЬ ВСЁ"; color: "#fdf3e8"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                            onClicked: window.resetConfirm = true
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // Paused veil: visible but never interactive, so the player can keep
        // planning while the world holds still.
        Rectangle {
            anchors.fill: parent
            color: "#2a2a2418"
            visible: game.paused || false
            opacity: game.paused ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 320 } }
            z: 20
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom; anchors.bottomMargin: 26
                width: pausedText.implicitWidth + 34; height: 34; radius: 17
                color: "#e8ddc4"; border.color: "#a98f57"
                Text { id: pausedText; anchors.centerIn: parent; text: "ВРЕМЯ ОСТАНОВЛЕНО"; color: "#7a5b28"; font.pixelSize: 9; font.bold: true; font.letterSpacing: 1.2 }
            }
        }
    }

    // Возвращение после закрытого времени. Игра доигрывает до суток в твоё
    // отсутствие, и раньше делала это молча: герой старел на двадцать лет, а
    // иногда и умирал, без единого слова о том, что произошло.
    Rectangle {
        id: returnCard
        readonly property var report: game.offlineReport || ({})
        anchors.fill: parent
        visible: !window.offlineDismissed && report.hoursText !== undefined
        color: "#e6efe7dd"
        z: 39
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(470, parent.width - 140)
            height: returnColumn.implicitHeight + 34
            radius: 14
            color: "#efe7d6"; border.color: "#bca984"
            ColumnLayout {
                id: returnColumn
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                anchors.margins: 17; spacing: 9
                Text {
                    text: "ПОКА ТЕБЯ НЕ БЫЛО"; color: "#65563e"
                    font.pixelSize: 9; font.bold: true; font.letterSpacing: 1
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: returnCard.report.hoursText + " — прожито " + returnCard.report.yearsText
                    color: "#354b45"; font.pixelSize: 14; font.bold: true
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    visible: (returnCard.report.grown || []).length > 0
                    text: (returnCard.report.grown || []).join("   ·   ")
                    color: "#517066"; font.pixelSize: 9; font.bold: true
                    wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                }
                Text {
                    visible: (returnCard.report.earned || []).length > 0
                    text: (returnCard.report.earned || []).join("   ·   ")
                    color: "#7b7160"; font.pixelSize: 8
                    wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                }
                Repeater {
                    model: returnCard.report.discoveries || []
                    delegate: Text {
                        required property var modelData
                        text: "◆ " + modelData; color: "#4f7165"; font.pixelSize: 8
                        wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                    }
                }
                Text {
                    visible: returnCard.report.realmChanged === true
                    text: "Ступень сменилась: " + returnCard.report.realmText
                    color: "#8a6a2f"; font.pixelSize: 9; font.bold: true
                    horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                }
                Text {
                    visible: returnCard.report.blocked === true
                    text: "Занятие остановилось: кончились ресурсы, и часть времени ушла впустую."
                    color: "#976a5c"; font.pixelSize: 8
                    wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                }
                Text {
                    visible: returnCard.report.died === true
                    text: "Жизнь оборвалась без тебя. " + (returnCard.report.deathCause || "")
                    color: "#8b4a3f"; font.pixelSize: 9; font.bold: true
                    wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
                }
                Button {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 2
                    implicitWidth: 170; implicitHeight: 34
                    background: Rectangle { radius: 9; color: parent.hovered ? "#476c62" : "#38594f" }
                    contentItem: Text {
                        text: "ПРОДОЛЖИТЬ"; color: "#f5ead0"; font.pixelSize: 9; font.bold: true; font.letterSpacing: 1
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: window.offlineDismissed = true
                }
            }
        }
    }

    // Первый запуск: три строки договора. Игра не объясняет механику — она
    // называет цену, потому что цена здесь и есть механика.
    Rectangle {
        id: firstRun
        anchors.fill: parent
        visible: window.reveal.started === false && (game.rebirths || 0) === 0 && !window.introDismissed
        color: "#e6efe7dd"
        z: 40
        MouseArea { anchors.fill: parent }
        ColumnLayout {
            anchors.centerIn: parent
            width: Math.min(520, parent.width - 120)
            spacing: 14
            Text {
                text: "ПУТЬ ВОЗНЕСЕНИЯ"; color: "#3f514b"; font.pixelSize: 22; font.bold: true
                font.letterSpacing: 3; Layout.alignment: Qt.AlignHCenter
            }
            Text {
                text: "Тебе шестнадцать лет, и у тебя нет ничего."
                color: "#4e5147"; font.pixelSize: 13; wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
            }
            Text {
                text: "Жизнь коротка, а полоса всегда одна: выбирая занятие, ты отказываешься от всех остальных. "
                    + "Смерть здесь не проигрыш — это способ начать следующую жизнь с тем, что ты успел понять."
                color: "#7b7160"; font.pixelSize: 11; wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
            }
            Text {
                text: "Первая жизнь займёт около четверти часа. Никто не ждёт, что она куда-то дойдёт."
                color: "#8a7d69"; font.pixelSize: 10; font.italic: true; wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true
            }
            Button {
                Layout.alignment: Qt.AlignHCenter
                implicitWidth: 210; implicitHeight: 38
                background: Rectangle { radius: 9; color: parent.hovered ? "#476c62" : "#38594f" }
                contentItem: Text {
                    text: "ОТКРЫТЬ ГЛАЗА"; color: "#f5ead0"; font.pixelSize: 9; font.bold: true; font.letterSpacing: 1
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                onClicked: window.introDismissed = true
            }
        }
    }

    NoticeStack {
        id: notices
        anchors.fill: parent
        anchors.leftMargin: 340
        anchors.margins: 6
        z: 25
    }

    Rectangle {
        visible: window.rebirthConfirm; z: 40; anchors.fill: parent; color: "#9a25231f"
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent; width: 430; height: confirmColumn.implicitHeight + 38; radius: 14
            color: "#eee4cf"; border.color: "#9e7940"
            ColumnLayout { id: confirmColumn; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 19; spacing: 10
                Text { text: game.breakthrough && game.breakthrough.atPeak ? "ЗАВЕРШИТЬ ЭТОТ ПУТЬ?" : "ПЕРЕРОДИТЬСЯ РАНЬШЕ СРОКА?"; color: "#694f28"; font.pixelSize: 14; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: game.breakthrough && game.breakthrough.atPeak ? "Пик Зарождающейся Души завершает эту жизнь без штрафа. Летопись, кодекс и полная награда Дао сохранятся." : "Раннее перерождение даёт только 55% награды. Текущие ресурсы, характеристики и уровни занятий исчезнут, но кодекс останется."; color: "#6f6658"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter }
                Text { text: "Следующее рождение: " + window.originName(); color: "#5f6a57"; font.pixelSize: 9; Layout.alignment: Qt.AlignHCenter }
                Text { text: "+" + (game.reincarnationGain || 0) + " оч. Дао"; color: "#98702e"; font.pixelSize: 12; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                RowLayout { Layout.fillWidth: true; spacing: 8
                    Button {
                        Layout.fillWidth: true; implicitHeight: 38; text: "ОСТАТЬСЯ"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#cbc0aa" : "#d8cdb9" }
                        contentItem: Text { text: parent.text; color: "#625d52"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: window.rebirthConfirm = false
                    }
                    Button {
                        Layout.fillWidth: true; implicitHeight: 38; text: "НАЧАТЬ НОВУЮ ЖИЗНЬ"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#4b7166" : "#395b51" }
                        contentItem: Text { text: parent.text; color: "#f7edd5"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: { window.rebirthConfirm = false; ascensionBridge.reincarnate() }
                    }
                }
            }
        }
    }

    Rectangle {
        visible: window.resetConfirm; z: 45; anchors.fill: parent; color: "#9a25231f"
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent; width: 430; height: resetConfirmColumn.implicitHeight + 38; radius: 14
            color: "#eee4cf"; border.color: "#a06d5f"
            ColumnLayout {
                id: resetConfirmColumn
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 19; spacing: 10
                Text { text: "СТЕРЕТЬ ВСЁ?"; color: "#8a4f42"; font.pixelSize: 14; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text {
                    text: "Исчезнут все прожитые жизни, " + (game.daoPoints || 0) + " оч. Дао, купленные наследия, летопись, кодекс и открытые рождения. Отменить это будет нельзя."
                    color: "#6f6658"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter
                }
                RowLayout { Layout.fillWidth: true; spacing: 8
                    Button {
                        Layout.fillWidth: true; implicitHeight: 38; text: "ОТМЕНА"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#cbc0aa" : "#d8cdb9" }
                        contentItem: Text { text: parent.text; color: "#625d52"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: window.resetConfirm = false
                    }
                    Button {
                        Layout.fillWidth: true; implicitHeight: 38; text: "ДА, СТЕРЕТЬ"
                        background: Rectangle { radius: 8; color: parent.hovered ? "#a4634f" : "#8f5647" }
                        contentItem: Text { text: parent.text; color: "#f7edd5"; font.pixelSize: 8; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: { window.resetConfirm = false; window.currentTab = 0; ascensionBridge.resetGame() }
                    }
                }
            }
        }
    }

    Rectangle {
        visible: game.dead || false; z: 50; anchors.fill: parent; color: "#b51d211d"
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent; width: 500; height: deathColumn.implicitHeight + 42; radius: 16
            color: "#eee3ce"; border.width: 2; border.color: "#8f6555"
            ColumnLayout {
                id: deathColumn
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 21; spacing: 9
                Text { text: "НИТЬ ЭТОЙ ЖИЗНИ ОБОРВАЛАСЬ"; color: "#794a42"; font.pixelSize: 14; font.bold: true; font.letterSpacing: 1; Layout.alignment: Qt.AlignHCenter }
                Text { text: game.deathCause || "Срок смертного тела исчерпан."; color: "#726759"; font.pixelSize: 9; Layout.alignment: Qt.AlignHCenter }
                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#c5b49a" }
                GridLayout {
                    Layout.alignment: Qt.AlignHCenter; columns: 2; columnSpacing: 30; rowSpacing: 5
                    Text { text: "Прожито"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: (game.lifeSummary ? game.lifeSummary.age : 0) + " лет"; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Вершина"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: game.lifeSummary ? game.lifeSummary.realm : ""; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Путь"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: game.lifeSummary ? game.lifeSummary.path : ""; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Ремесло"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: game.supportArtName || ""; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Техника"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: game.lifeSummary ? game.lifeSummary.technique : ""; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Доктрина"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: game.lifeSummary ? game.lifeSummary.doctrine : ""; color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                    Text { text: "Открытий"; color: "#887966"; font.pixelSize: 8 }
                    Text { text: "" + (game.lifeSummary ? game.lifeSummary.discoveries : 0); color: "#3e554e"; font.pixelSize: 9; font.bold: true }
                }
                Text {
                    text: "Царство " + ((game.daoBreakdown && game.daoBreakdown.realm) || 0)
                          + "  ·  качество " + ((game.daoBreakdown && game.daoBreakdown.quality) || 0)
                          + "  ·  мастерство " + ((game.daoBreakdown && game.daoBreakdown.mastery) || 0)
                          + "  ·  первые свершения " + ((game.daoBreakdown && game.daoBreakdown.firsts) || 0)
                    color: "#766a59"; font.pixelSize: 8; Layout.alignment: Qt.AlignHCenter
                }
                Text { text: "+" + (game.reincarnationGain || 0) + " ОЧКОВ ДАО"; color: "#9a712d"; font.pixelSize: 15; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: "Следующее рождение: " + window.originName(); color: "#5f6a57"; font.pixelSize: 9; Layout.alignment: Qt.AlignHCenter }
                Button {
                    Layout.fillWidth: true; implicitHeight: 42
                    background: Rectangle { radius: 9; color: parent.hovered ? "#496f64" : "#36584f" }
                    contentItem: Text { text: "ОТКРЫТЬ ГЛАЗА В НОВОЙ ЖИЗНИ"; color: "#f7ecd3"; font.pixelSize: 9; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    onClicked: ascensionBridge.reincarnate()
                }
            }
        }
    }

    Connections {
        target: ascensionBridge
        function onStateChanged() {
            window.game = ascensionBridge.state
            window.syncActivities()
        }
        function onNotice(title, detail, success) {
            notices.push(title, detail, success)
        }
        function onDramaticEvent(kind, title, detail) {
            if (kind === "breakthrough") flash.play(1.0)
            else if (kind === "technique") flash.play(0.85)
            else if (kind === "discovery" || kind === "origin") flash.play(0.55)
            else if (kind === "rebirth") flash.play(0.8)
        }
    }
}
