import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "combat" as CombatVisuals

Item {
    id: root
    objectName: "mecultivateCombatOverlay"

    property var combat: ({})
    readonly property string phase: root.combat.phase || ""
    readonly property var preparation: root.combat.preparation || ({})
    readonly property var record: root.combat.record || ({})
    readonly property var events: root.record.events || []
    property string selectedStance: "balanced"
    property string selectedObjective: "defeat"
    property var selectedTechniques: []
    property string focusedTechnique: ""
    property int eventIndex: 0
    property bool replayPaused: false
    property real replaySpeed: 1
    property bool completionRequested: false
    readonly property var currentEvent: root.events.length > 0
                                        ? root.events[Math.min(root.eventIndex, root.events.length - 1)] : ({})

    function resetPreparation() {
        root.selectedStance = "balanced"
        root.selectedObjective = "defeat"
        var selected = []
        var rows = root.preparation.techniques || []
        for (var index = 0; index < rows.length; ++index) {
            if (rows[index].selectedByDefault && selected.length < (root.preparation.maxTechniques || 4))
                selected.push(rows[index].id)
        }
        root.selectedTechniques = selected
        root.focusedTechnique = selected.length ? selected[0] : ""
    }

    function hasTechnique(techniqueId) {
        return root.selectedTechniques.indexOf(techniqueId) >= 0
    }

    function toggleTechnique(techniqueId) {
        var selected = root.selectedTechniques.slice(0)
        var index = selected.indexOf(techniqueId)
        if (index >= 0)
            selected.splice(index, 1)
        else if (selected.length < (root.preparation.maxTechniques || 4))
            selected.push(techniqueId)
        root.selectedTechniques = selected
        root.focusedTechnique = techniqueId
    }

    function moveTechnique(techniqueId, offset) {
        var selected = root.selectedTechniques.slice(0)
        var from = selected.indexOf(techniqueId)
        var to = from + offset
        if (from < 0 || to < 0 || to >= selected.length)
            return
        var moved = selected[from]
        selected.splice(from, 1)
        selected.splice(to, 0, moved)
        root.selectedTechniques = selected
    }

    function eventDuration(row) {
        if (!row || row.type === undefined) return 360
        if (row.type === "move_start" || row.type === "counter_start") return 600
        if (row.type === "hit" || row.type === "block" || row.type === "dodge") return 330
        if (row.type === "down") return 720
        if (row.type === "enter") return 420
        if (row.type === "move_end") return 170
        return 260
    }

    function completeReplay() {
        if (root.completionRequested) return
        root.completionRequested = true
        replayTimer.stop()
        mecultivateBridge.completeCombatReplay()
    }

    function advanceReplay() {
        if (root.eventIndex + 1 >= root.events.length) {
            root.completeReplay()
            return
        }
        root.eventIndex += 1
        replayTimer.restart()
    }

    onPhaseChanged: {
        replayTimer.stop()
        root.completionRequested = false
        if (root.phase === "prepare") {
            root.resetPreparation()
        } else if (root.phase === "replay") {
            root.eventIndex = 0
            root.replayPaused = false
            root.replaySpeed = 1
            Qt.callLater(function() {
                combatStage.resetReplay()
                combatStage.applyEvent(root.currentEvent)
                replayTimer.restart()
            })
        }
    }

    visible: root.phase !== ""
    z: 100

    Rectangle {
        anchors.fill: parent
        color: "#b049443b"
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(1180, root.width - 32)
        height: Math.min(780, root.height - 32)
        radius: 12
        color: "#f1eadb"
        border.color: "#9d8661"
        border.width: 1

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Label {
                        text: root.phase === "prepare" ? "ПОДГОТОВКА К БОЮ"
                              : (root.phase === "replay" ? "БОЙ" : "ИСХОД")
                        color: "#8a6a2f"; font.pixelSize: 10; font.letterSpacing: 1.5
                    }
                    Label {
                        text: root.phase === "result" ? (root.record.resultTitle || "Бой завершён")
                                                     : ((root.preparation.enemy || {}).name
                                                        || (root.record.right || {}).name
                                                        || "Засада на северной дороге")
                        color: "#30453f"; font.pixelSize: 22; font.family: "Georgia"
                    }
                }
                Label {
                    visible: root.phase !== "prepare"
                    text: (root.record.turns || 0) + " обменов"
                    color: "#786e5d"; font.pixelSize: 12
                }
            }

            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: root.phase === "prepare"
                CombatPreparation {
                    anchors.fill: parent
                    preparation: root.preparation
                    selectedStance: root.selectedStance
                    selectedObjective: root.selectedObjective
                    selectedTechniques: root.selectedTechniques
                    focusedTechnique: root.focusedTechnique
                    onStanceChosen: function(stanceId) { root.selectedStance = stanceId }
                    onObjectiveChosen: function(objectiveId) { root.selectedObjective = objectiveId }
                    onTechniqueToggled: function(techniqueId) { root.toggleTechnique(techniqueId) }
                    onTechniqueMoved: function(techniqueId, offset) { root.moveTechnique(techniqueId, offset) }
                    onTechniqueFocused: function(techniqueId) { root.focusedTechnique = techniqueId }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: root.phase === "replay"
                spacing: 8

                CombatVisuals.CombatStage {
                    id: combatStage
                    Layout.fillWidth: true; Layout.fillHeight: true
                    Layout.minimumHeight: 360
                    record: root.record
                    event: root.currentEvent
                    eventSerial: root.eventIndex
                    pace: root.replaySpeed
                    soundEnabled: true
                }

                RowLayout {
                    Layout.fillWidth: true
                    Label {
                        text: root.currentEvent.exchange ? "ОБМЕН " + root.currentEvent.exchange : "ВХОД В БОЙ"
                        color: "#8a6a2f"; font.pixelSize: 9; font.letterSpacing: 1.2
                    }
                    Label {
                        Layout.fillWidth: true
                        text: root.currentEvent.text || "Бой начинается."
                        color: "#354d47"; font.pixelSize: 14; font.family: "Georgia"
                        elide: Text.ElideRight
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: root.phase === "result"
                spacing: 12
                Label {
                    Layout.fillWidth: true
                    text: root.record.aftermath || "Исход применён к состоянию героя."
                    color: "#514f47"; font.pixelSize: 16; font.family: "Georgia"
                    wrapMode: Text.WordWrap
                }
                Repeater {
                    model: (root.record.resultReasons || []).slice(0, 3)
                    delegate: Label {
                        Layout.fillWidth: true
                        text: "• " + modelData
                        color: "#665f53"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                }
                RowLayout {
                    Label { text: "Тело после боя"; color: "#756b5b"; font.pixelSize: 11 }
                    Rectangle {
                        Layout.fillWidth: true; Layout.preferredHeight: 6; radius: 3; color: "#c6baa4"
                        Rectangle {
                            width: parent.width * ((root.record.heroHp || 0) / Math.max(1, root.record.heroMaxHp || 1))
                            height: parent.height; radius: 3; color: "#5f8175"
                        }
                    }
                    Label { text: (root.record.heroHp || 0) + " / " + (root.record.heroMaxHp || 0); color: "#756b5b"; font.pixelSize: 11 }
                }
                Item { Layout.fillHeight: true }
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                Button {
                    visible: root.phase === "prepare"
                    text: "ВСТУПИТЬ В БОЙ"
                    onClicked: mecultivateBridge.startCombat(root.selectedStance, root.selectedObjective,
                                                             root.selectedTechniques)
                }
                Button {
                    visible: root.phase === "replay"
                    text: root.replayPaused ? "ПРОДОЛЖИТЬ" : "ПАУЗА"
                    onClicked: root.replayPaused = !root.replayPaused
                }
                Button {
                    visible: root.phase === "replay"
                    text: "1×"; checkable: true; checked: root.replaySpeed === 1
                    onClicked: root.replaySpeed = 1
                }
                Button {
                    visible: root.phase === "replay"
                    text: "2×"; checkable: true; checked: root.replaySpeed === 2
                    onClicked: root.replaySpeed = 2
                }
                Button {
                    visible: root.phase === "replay"
                    text: "ПРОПУСТИТЬ"
                    onClicked: root.completeReplay()
                }
                Button {
                    visible: root.phase === "result"
                    text: "ВЕРНУТЬСЯ К КАРТЕ"
                    onClicked: mecultivateBridge.closeCombat()
                }
            }
        }
    }

    Timer {
        id: replayTimer
        interval: Math.max(80, root.eventDuration(root.currentEvent) / root.replaySpeed)
        repeat: false
        running: root.phase === "replay" && !root.replayPaused && !root.completionRequested
        onTriggered: root.advanceReplay()
    }
}
