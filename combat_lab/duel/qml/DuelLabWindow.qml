import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Отдельная лаборатория автоматического боя. Мир и сохранения не загружаются.
ApplicationWindow {
    id: window
    visible: true
    width: 1500
    height: 900
    minimumWidth: 1180
    minimumHeight: 760
    color: "#efe8dc"
    title: "MeCultivate · Combat Lab"

    property var bridge: duelBridge
    property var view: window.bridge.state
    readonly property var record: window.view.record || ({})
    readonly property var batch: window.view.batch || ({})
    property bool logOpen: false
    property bool soundEnabled: true
    property real soundVolume: 0.30
    property string backgroundKind: "courtyard"
    readonly property var backgrounds: (window.view.replay || ({})).backgrounds || []
    readonly property var opponents: (window.view.replay || ({})).opponents || []
    readonly property var scene: optionOf(backgrounds, backgroundKind)
    property string previewSide: "left"
    property string effectPreview: ""
    property bool previewMode: false
    onEffectPreviewChanged: {
        if (effectPreview !== "") previewTechnique(effectPreview)
    }
    property string fighterMode: "hybrid"
    property string opponentKind: "shadow"
    readonly property bool hybridFighters: window.fighterMode === "hybrid"
    readonly property bool modularFighters: window.fighterMode === "rig"
    property bool rigTuningOpen: false
    property real fighterScale: 0.50
    property real fighterDistance: 1.35
    property int leftHead: 0
    property int leftTorso: 0
    property int leftLegs: 0
    property int rightHead: 1
    property int rightTorso: 2
    property int rightLegs: 2
    property real headPartScale: 0.94
    property real headPartYOffset: 1.5
    property real torsoPartScale: 1.04
    property real armPartScale: 1.08
    property real legPartScale: 1.05
    property real partOverlap: 2.5

    property int currentExchange: 0
    property string leftMove: ""
    property string rightMove: ""
    property string leftMoveId: ""
    property string rightMoveId: ""

    CombatSoundBank {
        id: combatAudio
        masterVolume: window.soundEnabled ? window.soundVolume : 0
    }

    function previewTechnique(kind) {
        if (window.record.left === undefined) window.bridge.start()
        window.bridge.pausePlayback()
        window.previewMode = true
        arena.previewTechnique(kind, window.previewSide)
        combatAudio.preview(kind)
    }

    function schoolTint(info) {
        var colours = (window.view.replay || ({})).tint || ({})
        return colours[(info || ({})).schoolId] || "#8a7f6d"
    }

    function cycleAppearance(side, part) {
        var parts = (window.view.replay || ({})).appearance || ({})
        var key = part === "head" ? "heads" : (part === "torso" ? "torsos" : "legs")
        var count = window.hybridFighters && part === "head"
                    ? 2 : (parts[key] || []).length
        if (count <= 0) return
        if (side === "left") {
            if (part === "head") window.leftHead = (window.leftHead + 1) % count
            else if (part === "torso") window.leftTorso = (window.leftTorso + 1) % count
            else window.leftLegs = (window.leftLegs + 1) % count
        } else {
            if (part === "head") window.rightHead = (window.rightHead + 1) % count
            else if (part === "torso") window.rightTorso = (window.rightTorso + 1) % count
            else window.rightLegs = (window.rightLegs + 1) % count
        }
    }

    function cycleFighterMode() {
        if (window.fighterMode === "hybrid") window.fighterMode = "atlas"
        else if (window.fighterMode === "atlas") window.fighterMode = "rig"
        else window.fighterMode = "hybrid"
        if (!window.modularFighters) window.rigTuningOpen = false
    }

    function cycleOpponent() {
        window.opponentKind = nextOption(window.opponents, window.opponentKind)
    }

    function opponentName() {
        return optionOf(window.opponents, window.opponentKind).name || "Тень"
    }

    function optionOf(options, id) {
        for (var i = 0; i < options.length; i++) {
            if (options[i].id === id) return options[i]
        }
        return ({})
    }

    function nextOption(options, id) {
        if (options.length === 0) return id
        for (var i = 0; i < options.length; i++) {
            if (options[i].id === id) return options[(i + 1) % options.length].id
        }
        return options[0].id
    }

    function cycleBackground() {
        window.backgroundKind = nextOption(window.backgrounds, window.backgroundKind)
    }

    function resetRigTuning() {
        window.headPartScale = 0.94
        window.headPartYOffset = 1.5
        window.torsoPartScale = 1.04
        window.armPartScale = 1.08
        window.legPartScale = 1.05
        window.partOverlap = 2.5
    }

    function resetMoveLabels() {
        window.currentExchange = 0
        window.leftMove = ""
        window.rightMove = ""
        window.leftMoveId = ""
        window.rightMoveId = ""
    }

    Connections {
        target: window.bridge

        function onSetupChanged() {
            combatAudio.stopPreview()
            window.previewMode = false
            logModel.clear()
            window.resetMoveLabels()
            arena.resetFor({
                left: Object.assign({}, window.view.left, {maxHp: window.view.left.hp,
                                  maxBreath: window.view.left.breath, baseGuard: window.view.left.guard}),
                right: Object.assign({}, window.view.right, {maxHp: window.view.right.hp,
                                  maxBreath: window.view.right.breath, baseGuard: window.view.right.guard})
            })
        }

        function onFightStarted(record) {
            combatAudio.stopPreview()
            window.previewMode = false
            logModel.clear()
            arena.resetFor(record)
            window.resetMoveLabels()
        }

        function onEventFired(event) {
            if (window.previewMode) combatAudio.stopPreview()
            window.previewMode = false
            window.currentExchange = event.exchange || 0
            if (event.type === "move_start" || event.type === "counter_start") {
                if (event.actor === "left") {
                    window.leftMove = event.name
                    window.leftMoveId = event.moveId || ""
                } else {
                    window.rightMove = event.name
                    window.rightMoveId = event.moveId || ""
                }
            }
            if (event.type === "block" || event.type === "dodge") {
                var responseName = event.type === "block" ? "Блок" : "Уворот"
                if (event.target === "left") {
                    window.leftMove = responseName
                    window.leftMoveId = event.type
                } else {
                    window.rightMove = responseName
                    window.rightMoveId = event.type
                }
            }
            combatAudio.handle(event)
            arena.applyEvent(event)
            if (event.type !== "resource" && event.type !== "exchange_end" && event.type !== "move_end") {
                var line = event.text || ""
                if ((event.type === "hit" || event.type === "block") && event.damage !== undefined) {
                    line += " Урон " + Number(event.damage).toFixed(1) + "."
                }
                if ((event.breathDamage || 0) > 0) line += " Дыхание −" + event.breathDamage + "."
                logModel.append({"mark": String(event.exchange),
                                 "body": line,
                                 "loud": event.type === "move_start"
                                         || event.type === "counter_start" || event.type === "down"
                                         || event.type === "finish"})
                logView.positionViewAtEnd()
            }
        }
    }

    component Flat: Button {
        property bool picked: false
        implicitHeight: 30
        background: Rectangle {
            radius: 3
            color: parent.picked ? "#d4c6ae" : "#ece4d5"
            border.color: parent.picked ? "#796f60" : "#cabfa9"
        }
        contentItem: Label {
            text: parent.text
            color: parent.enabled ? "#24211d" : "#a89c88"
            font.pixelSize: 12
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    component Tune: RowLayout {
        id: tune
        property string caption: ""
        property real lower: 0
        property real upper: 1
        property real increment: 0.05
        property real current: 0
        property bool percent: true
        signal valueEdited(real next)

        spacing: 3
        Label {
            text: tune.caption
            color: "#6b6154"
            font.pixelSize: 10
        }
        LabSlider {
            id: tuneControl
            implicitWidth: 76
            implicitHeight: 26
            from: tune.lower
            to: tune.upper
            stepSize: tune.increment
            value: tune.current
            onMoved: tune.valueEdited(value)
        }
        Label {
            text: tune.percent ? Math.round(tuneControl.value * 100) + "%"
                               : Number(tuneControl.value).toFixed(1)
            color: "#6b6154"
            font.pixelSize: 9
            Layout.preferredWidth: tune.percent ? 30 : 24
        }
    }

    component LabSlider: Slider {
        id: control
        implicitHeight: 30
        background: Rectangle {
            x: control.leftPadding
            y: control.topPadding + control.availableHeight / 2 - height / 2
            width: control.availableWidth; height: 4; radius: 2
            color: "#c9bea9"
            Rectangle {
                width: control.visualPosition * parent.width; height: parent.height
                color: "#728d86"; radius: 2
            }
        }
        handle: Rectangle {
            x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
            y: control.topPadding + control.availableHeight / 2 - height / 2
            width: 12; height: 18; radius: 3
            color: control.pressed ? "#506f67" : "#7b958c"
            border.color: "#435e58"
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 7

            Label { text: "Посев"; color: "#6b6154"; font.pixelSize: 11 }
            TextField {
                id: seedField
                implicitWidth: 118
                implicitHeight: 30
                text: window.view.seed || ""
                selectByMouse: true
                font.pixelSize: 12
                color: "#24211d"
                background: Rectangle {
                    color: "#f5f0e6"
                    border.color: "#cabfa9"
                    radius: 3
                }
                onEditingFinished: window.bridge.setSeed(seedField.text)
            }
            Flat {
                text: "Новый бой"
                implicitWidth: 90
                onClicked: {
                    window.bridge.setSeed(seedField.text)
                    window.bridge.start()
                }
            }
            Flat {
                text: window.view.playing ? "Пауза" : "Продолжить"
                implicitWidth: 94
                onClicked: window.bridge.playPause()
            }
            Flat {
                text: "Один обмен"
                implicitWidth: 100
                onClicked: window.bridge.stepExchange()
            }

            Flat {
                text: window.soundEnabled ? "Звук: вкл" : "Звук: выкл"
                implicitWidth: 86
                picked: window.soundEnabled
                onClicked: window.soundEnabled = !window.soundEnabled
            }

            Rectangle { implicitWidth: 1; implicitHeight: 22; color: "#d2c7b4" }
            Label { text: "Темп"; color: "#6b6154"; font.pixelSize: 11 }
            Repeater {
                model: [{"name": "½", "value": 0.5},
                        {"name": "1×", "value": 1.0},
                        {"name": "2×", "value": 2.0}]
                Flat {
                    text: modelData.name
                    implicitWidth: 45
                    picked: Math.abs((window.view.pace || 1) - modelData.value) < 0.01
                    onClicked: window.bridge.setPace(modelData.value)
                }
            }


            Item { Layout.fillWidth: true }

            Flat {
                text: "Серия ×120"
                implicitWidth: 96
                onClicked: window.bridge.runBatch(120)
            }
            Label {
                text: {
                    if ((window.view.error || "") !== "") {
                        return window.view.error
                    }
                    if (window.view.total > 0) {
                        return Math.max(0, window.view.cursor + 1) + " / " + window.view.total
                    }
                    return "Готов"
                }
                color: (window.view.error || "") === "" ? "#6b6154" : "#a83a33"
                font.pixelSize: 11
            }
        }

        Flow {
            Layout.fillWidth: true
            spacing: 8
            Flat {
                text: window.hybridFighters ? "Гибрид" : (window.modularFighters ? "Риг" : "Атлас")
                width: 68
                onClicked: window.cycleFighterMode()
            }
            Flat {
                text: "Подгонка"; width: 76
                enabled: window.modularFighters
                picked: window.rigTuningOpen
                onClicked: window.rigTuningOpen = !window.rigTuningOpen
            }
            Flat {
                text: "Враг: " + window.opponentName().toLowerCase(); width: 100
                onClicked: window.cycleOpponent()
            }
            Row {
                spacing: 5
                Label { text: "Бойцы"; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 11 }
                LabSlider {
                    id: fighterScaleSlider
                    width: 88; height: 30
                    from: 0.05; to: 1.10; stepSize: 0.05
                    value: window.fighterScale
                    onMoved: window.fighterScale = value
                }
                Label { text: Math.round(window.fighterScale * 100) + "%"; width: 32; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10 }
            }
            Row {
                spacing: 5
                Label { text: "Дист."; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 11 }
                LabSlider {
                    id: fighterDistanceSlider
                    width: 118; height: 30
                    from: 0.45; to: 4.0; stepSize: 0.05
                    value: window.fighterDistance
                    onMoved: window.fighterDistance = value
                    ToolTip.visible: hovered || pressed
                    ToolTip.text: "До 400%. У края арены бойцы остаются в кадре."
                }
                Label { text: Math.round(window.fighterDistance * 100) + "%"; width: 38; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10 }
            }
            Flat {
                objectName: "backgroundButton"
                text: "Фон: " + (window.scene.name || "Двор")
                width: 110
                onClicked: window.cycleBackground()
            }
            Row {
                spacing: 5
                Label { text: "Громкость"; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 11 }
                LabSlider {
                    width: 80; height: 30
                    from: 0; to: 0.65; stepSize: 0.05
                    value: window.soundVolume
                    onMoved: window.soundVolume = value
                }
                Label { text: Math.round(window.soundVolume * 100) + "%"; height: 30; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10 }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 7
            Label { text: "Проба VFX"; font.pixelSize: 11; color: "#6b6154" }
            ComboBox {
                id: vfxChoice
                objectName: "vfxChoice"
                model: (window.view.replay || ({})).vfxPreviews || []
                textRole: "name"; valueRole: "kind"
                implicitWidth: 188; implicitHeight: 28
                background: Rectangle { radius: 3; color: "#ece4d5"; border.color: "#cabfa9" }
                contentItem: Label {
                    text: vfxChoice.displayText; color: "#24211d"; font.pixelSize: 12
                    leftPadding: 9; rightPadding: 23; verticalAlignment: Text.AlignVCenter
                }
                indicator: Item {
                    width: 12; height: 8
                    x: vfxChoice.width - width - 8; y: (vfxChoice.height - height) / 2
                    Rectangle { x: 1; y: 2; width: 7; height: 1.5; rotation: 45; color: "#776c5d" }
                    Rectangle { x: 5; y: 2; width: 7; height: 1.5; rotation: -45; color: "#776c5d" }
                }
            }
            Flat {
                text: "Показать"; implicitWidth: 88; implicitHeight: 28
                onClicked: window.previewTechnique(vfxChoice.currentValue)
            }
            Flat {
                text: window.previewSide === "left" ? "Слева →" : "← Справа"
                implicitWidth: 90; implicitHeight: 26
                onClicked: window.previewSide = window.previewSide === "left" ? "right" : "left"
            }
            Flat {
                text: "Удар −7"; implicitWidth: 84; implicitHeight: 26
                enabled: window.previewMode
                onClicked: {
                    arena.adjustPreviewShield(window.previewSide, -7)
                    combatAudio.previewHit("shield")
                }
            }
            Flat {
                text: "Снять щиты"; implicitWidth: 98; implicitHeight: 26
                enabled: window.previewMode
                onClicked: arena.clearPreviewShield()
            }
            Label {
                text: "Проба без урона; бой на паузе"
                color: "#776c5d"; font.pixelSize: 10
                Layout.fillWidth: true; elide: Text.ElideRight
            }
        }

        Rectangle {
            visible: window.rigTuningOpen && window.modularFighters
            Layout.fillWidth: true
            Layout.preferredHeight: visible ? 38 : 0
            color: "#f5f0e6"
            border.color: "#cabfa9"
            radius: 3

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                spacing: 9

                Label {
                    text: "ПОДГОНКА РИГА"
                    color: "#776c5d"
                    font.pixelSize: 9
                    font.letterSpacing: 0.8
                }
                Tune {
                    caption: "голова"
                    lower: 0.65; upper: 1.30; increment: 0.01
                    current: window.headPartScale
                    onValueEdited: function (next) { window.headPartScale = next }
                }
                Tune {
                    caption: "шея"
                    lower: -8; upper: 8; increment: 0.25; percent: false
                    current: window.headPartYOffset
                    onValueEdited: function (next) { window.headPartYOffset = next }
                }
                Tune {
                    caption: "корпус"
                    lower: 0.70; upper: 1.35; increment: 0.01
                    current: window.torsoPartScale
                    onValueEdited: function (next) { window.torsoPartScale = next }
                }
                Tune {
                    caption: "руки"
                    lower: 0.70; upper: 1.45; increment: 0.01
                    current: window.armPartScale
                    onValueEdited: function (next) { window.armPartScale = next }
                }
                Tune {
                    caption: "ноги"
                    lower: 0.70; upper: 1.45; increment: 0.01
                    current: window.legPartScale
                    onValueEdited: function (next) { window.legPartScale = next }
                }
                Tune {
                    caption: "стык"
                    lower: 0; upper: 7; increment: 0.25; percent: false
                    current: window.partOverlap
                    onValueEdited: function (next) { window.partOverlap = next }
                }
                Item { Layout.fillWidth: true }
                Flat {
                    text: "Сбросить"
                    implicitWidth: 72
                    implicitHeight: 25
                    onClicked: window.resetRigTuning()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 470
            spacing: 8

            FighterSetup {
                objectName: "leftFighterSetup"
                Layout.preferredWidth: 322
                Layout.minimumWidth: 285
                Layout.fillHeight: true
                info: window.view.left || ({})
                options: window.view.schools || []
                appearanceParts: (window.view.replay || ({})).appearance || ({})
                appearanceMode: window.fighterMode
                headIndex: window.leftHead
                torsoIndex: window.leftTorso
                legIndex: window.leftLegs
                onSchoolPicked: function (schoolId) { window.bridge.setSchool("left", schoolId) }
                onMoveRaised: function (at) { window.bridge.raiseMove("left", at) }
                onMoveLowered: function (at) { window.bridge.lowerMove("left", at) }
                onMoveToggled: function (at) { window.bridge.toggleMove("left", at) }
                onResetAsked: window.bridge.resetSide("left")
                onPresetPicked: function(key) { window.bridge.setPreset("left", key) }
                onAppearanceStepped: function (part) { window.cycleAppearance("left", part) }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 7

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: 330
                    color: "#f5f0e6"
                    border.color: "#cabfa9"
                    clip: true

                    DuelArena {
                        id: arena
                        objectName: "duelArena"
                        anchors.fill: parent
                        anchors.margins: 1
                        art: window.view.replay || ({})
                        leftInfo: window.view.left || ({})
                        rightInfo: window.view.right || ({})
                        fighterScale: window.fighterScale
                        fighterDistance: window.fighterDistance
                        backgroundKind: window.backgroundKind
                        pace: window.view.pace || 1
                        onPreviewContact: function(kind) { combatAudio.previewHit(kind) }
                        useModularFighters: window.modularFighters
                        useHybridFighters: window.hybridFighters
                        usePrototypeSprites: window.fighterMode === "atlas"
                        leftHead: window.leftHead
                        leftTorso: window.leftTorso
                        leftLegs: window.leftLegs
                        rightHead: window.rightHead
                        rightTorso: window.rightTorso
                        rightLegs: window.rightLegs
                        rightOpponentKind: window.opponentKind
                        headPartScale: window.headPartScale
                        headPartYOffset: window.headPartYOffset
                        torsoPartScale: window.torsoPartScale
                        armPartScale: window.armPartScale
                        legPartScale: window.legPartScale
                        partOverlap: window.partOverlap
                    }

                    Label {
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.margins: 12
                        text: window.record.exchanges === undefined
                              ? "НАСТРОЙ СВЯЗКИ И НАЧНИ БОЙ"
                              : "ОБМЕН " + Math.max(1, window.currentExchange)
                        color: window.scene.dark ? "#d1e2e4" : "#554e43"
                        font.pixelSize: 10
                        font.letterSpacing: 1.2
                    }

                    MoveRibbon {
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.leftMargin: 14
                        anchors.topMargin: 36
                        info: window.view.left || ({})
                        activeMoveId: window.leftMoveId
                        activeMoveName: window.leftMove
                        darkScene: window.scene.dark || false
                        performing: arena.leftVisualAttacking
                        accent: window.schoolTint(info)
                    }

                    MoveRibbon {
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.rightMargin: 14
                        anchors.topMargin: 36
                        info: window.view.right || ({})
                        activeMoveId: window.rightMoveId
                        activeMoveName: window.rightMove
                        darkScene: window.scene.dark || false
                        performing: arena.rightVisualAttacking
                        alignRight: true
                        accent: window.schoolTint(info)
                    }
                }

            }

            FighterSetup {
                objectName: "rightFighterSetup"
                fixedAppearance: window.opponentKind === "fighter" ? "" : window.opponentName()
                Layout.preferredWidth: 322
                Layout.minimumWidth: 285
                Layout.fillHeight: true
                info: window.view.right || ({})
                options: window.view.schools || []
                appearanceParts: (window.view.replay || ({})).appearance || ({})
                appearanceMode: window.fighterMode
                headIndex: window.rightHead
                torsoIndex: window.rightTorso
                legIndex: window.rightLegs
                onSchoolPicked: function (schoolId) { window.bridge.setSchool("right", schoolId) }
                onMoveRaised: function (at) { window.bridge.raiseMove("right", at) }
                onMoveLowered: function (at) { window.bridge.lowerMove("right", at) }
                onMoveToggled: function (at) { window.bridge.toggleMove("right", at) }
                onResetAsked: window.bridge.resetSide("right")
                onPresetPicked: function(key) { window.bridge.setPreset("right", key) }
                onAppearanceStepped: function (part) { window.cycleAppearance("right", part) }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: window.logOpen ? 158 : 88
            color: "#f5f0e6"
            border.color: "#cabfa9"
            clip: true

            RowLayout {
                anchors.fill: parent
                anchors.margins: 8
                spacing: 10

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 4
                    RowLayout {
                        Layout.fillWidth: true
                        Label {
                            text: "ХОД БОЯ"
                            color: "#776c5d"
                            font.pixelSize: 10
                            font.letterSpacing: 1.2
                        }
                        Item { Layout.fillWidth: true }
                        Flat {
                            implicitWidth: 78
                            implicitHeight: 24
                            text: window.logOpen ? "Свернуть" : "Развернуть"
                            onClicked: window.logOpen = !window.logOpen
                        }
                    }
                    ListView {
                        id: logView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 1
                        model: ListModel { id: logModel }
                        delegate: RowLayout {
                            width: logView.width
                            spacing: 7
                            Label {
                                text: model.mark
                                color: "#aa9e8c"
                                font.pixelSize: 10
                                Layout.preferredWidth: 20
                            }
                            Label {
                                text: model.body
                                color: model.loud ? "#24211d" : "#6b6154"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                        }
                    }
                }

                Rectangle { implicitWidth: 1; Layout.fillHeight: true; color: "#d9cfbd" }

                ColumnLayout {
                    Layout.preferredWidth: 290
                    Layout.fillHeight: true
                    spacing: 3
                    Label {
                        text: "СЕРИЯ"
                        color: "#776c5d"
                        font.pixelSize: 10
                        font.letterSpacing: 1.2
                    }
                    Label {
                        Layout.fillWidth: true
                        text: window.batch.runs === undefined
                              ? "Нет замера"
                              : "Слева " + window.batch.left
                                + "   Справа " + window.batch.right
                                + "   Ничьих " + window.batch.draw
                        color: window.batch.runs === undefined ? "#958977" : "#24211d"
                        font.pixelSize: 11
                        elide: Text.ElideRight
                    }
                    Label {
                        visible: window.batch.runs !== undefined
                        Layout.fillWidth: true
                        text: window.batch.runs === undefined ? "" :
                              "Победы слева " + window.batch.leftShare + "%"
                              + "   Средний бой " + window.batch.avgExchanges + " обменов"
                        color: "#6b6154"
                        font.pixelSize: 10
                        elide: Text.ElideRight
                    }
                    Label {
                        Layout.fillWidth: true
                        text: window.previewMode ? "Показ эффекта — без урона"
                              : ((window.view.total > 0 && window.view.cursor >= window.view.total - 1)
                                 ? (window.record.title || "") : "")
                        color: "#7d3a30"
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                    Item { Layout.fillHeight: true }
                }
            }
        }
    }
}
