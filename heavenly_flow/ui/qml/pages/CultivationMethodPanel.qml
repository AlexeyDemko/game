import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    property var method: gameBridge.cultivationMethod || ({})
    property var anatomy: gameBridge.cultivationAnatomy || ({})
    property var planner: gameBridge.cultivationPlanner || ({})
    property var preview: planner.preview || ({})
    property var dossier: gameBridge.breakthroughDossier || ({})
    property var breakthroughPreview: dossier.preview || ({})
    property var primaryFlaw: (method.flawStates && method.flawStates.length) ? method.flawStates[0] : ({})
    property var features: gameBridge.featureFlags || ({})

    function indexFor(rows, wanted) {
        if (!rows) return -1
        for (var i = 0; i < rows.length; ++i) if (rows[i].id === wanted) return i
        return rows.length ? 0 : -1
    }

    Flickable {
        id: methodFlick
        anchors.fill: parent
        clip: true
        contentWidth: width
        contentHeight: content.implicitHeight + 24
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { }

        ColumnLayout {
            id: content
            width: methodFlick.width - 10
            spacing: 12

            GlassPanel {
                Layout.fillWidth: true
                Layout.preferredHeight: 205
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 18
                    ColumnLayout {
                        Layout.fillWidth: true
                        Text { text: root.method.scriptureName || root.method.name || (gameBridge.language === "ru" ? "Нет главного писания" : "No primary scripture"); color: "#e6d08c"; font.pixelSize: 21; font.weight: Font.DemiBold }
                        Text { text: (root.method.scriptureGrade || "") + "  •  " + (root.method.archetype || "") + "  •  " + (gameBridge.language === "ru" ? "предел: " : "ceiling: ") + (root.method.realmCeiling || "—"); color: "#79d5b0"; font.pixelSize: 11; font.bold: true }
                        Text { text: root.method.principle || ""; color: "#c4cede"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: (gameBridge.language === "ru" ? "НЕПОЛНОЕ ПИСАНИЕ  —  " : "INCOMPLETE SCRIPTURE  —  ") + (root.method.flaw || ""); color: "#d796a9"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 3; elide: Text.ElideRight }
                        Text { text: (gameBridge.language === "ru" ? "СКРЫТАЯ ПОЛЬЗА  —  " : "BENEFICIAL EXCEPTION  —  ") + (root.primaryFlaw.exception || (gameBridge.language === "ru" ? "Пока не постигнута" : "None understood yet")); color: "#70cfa9"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                        Text { text: (gameBridge.language === "ru" ? "ЦЕНА  —  " : "PRICE  —  ") + (root.primaryFlaw.cost || (gameBridge.language === "ru" ? "Неизвестна" : "Unknown")); color: "#c7808d"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                    }
                    Rectangle {
                        Layout.preferredWidth: 230; Layout.fillHeight: true; radius: 11
                        color: "#13283a"; border.color: "#386b67"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 13; spacing: 7
                            Text { text: gameBridge.language === "ru" ? "ЛЕТОПИСЬ ПИСАНИЯ" : "METHOD RECORD"; color: "#61d5aa"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.2 }
                            Text { text: (root.method.completedSessions || 0) + (gameBridge.language === "ru" ? " завершённых сессий" : " completed sessions"); color: "#e1eaf3"; font.pixelSize: 12; font.bold: true }
                            Text { text: (root.method.refinements || 0) + " / " + (root.method.maxRefinements || 8) + (gameBridge.language === "ru" ? " необратимых узлов" : " irreversible nodes"); color: "#98a9bd"; font.pixelSize: 9 }
                            Text { text: (gameBridge.language === "ru" ? "Целостность рукописи: " : "Manuscript integrity: ") + Number(root.method.scriptureIntegrity || 0).toFixed(0) + "%"; color: Number(root.method.scriptureIntegrity || 0) >= 90 ? "#69d5ae" : "#d28795"; font.pixelSize: 9; font.bold: true }
                            Text { text: root.method.nextCondition || ""; color: "#d7bf78"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            RowLayout {
                visible: root.features.cultivation_anatomy === true
                Layout.fillWidth: true
                Layout.preferredHeight: 290
                spacing: 12

                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 8
                        SectionTitle { text: "Cultivation Anatomy" }
                        Text { text: "The vessel, meridians and foundation persist through sessions, wounds and breakthrough attempts."; color: "#7989a3"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        GridLayout {
                            Layout.fillWidth: true; columns: 2; columnSpacing: 8; rowSpacing: 6
                            Repeater {
                                model: root.anatomy.vessel || []
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true; height: 35; radius: 7; color: "#111f33"; border.color: "#2c405e"
                                    RowLayout { anchors.fill: parent; anchors.margins: 8
                                        Text { text: modelData.name; color: "#8596af"; font.pixelSize: 9; Layout.fillWidth: true }
                                        Text { text: Number(modelData.value || 0).toFixed(1); color: Number(modelData.value || 0) >= 65 ? "#67d9ad" : "#d8c078"; font.family: "Consolas"; font.pixelSize: 10; font.bold: true }
                                    }
                                }
                            }
                        }
                        RowLayout { Layout.fillWidth: true
                            Text { text: "Vessel " + Number(root.anatomy.vesselReadiness || 0).toFixed(1); color: "#cbd5e4"; font.pixelSize: 9 }
                            Text { text: "Meridians " + Number(root.anatomy.meridianCoherence || 0).toFixed(1); color: "#7fcdbb"; font.pixelSize: 9 }
                            Text { text: "Foundation " + (root.anatomy.foundationGrade || "Unformed"); color: "#d7ba72"; font.pixelSize: 9 }
                            Item { Layout.fillWidth: true }
                            Text { text: "Fatigue " + Number(root.anatomy.fatigue || 0).toFixed(0) + "  •  Pressure " + Number(root.anatomy.qiPressure || 0).toFixed(0); color: "#c58390"; font.pixelSize: 9 }
                        }
                    }
                }

                GlassPanel {
                    Layout.preferredWidth: 410; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 7
                        SectionTitle { text: gameBridge.language === "ru" ? "Живое состояние писания" : "Living Method State" }
                        Text { text: gameBridge.language === "ru" ? "Это собственные ресурсы и опасности писания, а не безликие процентные бонусы." : "These are method-specific resources and liabilities—not generic bonuses."; color: "#7989a3"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        GridLayout {
                            Layout.fillWidth: true; Layout.fillHeight: true; columns: 2; columnSpacing: 7; rowSpacing: 6
                            Repeater {
                                model: root.method.stateRows || []
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true; Layout.fillHeight: true; radius: 7; color: "#111e31"; border.color: "#293b58"
                                    Column { anchors.fill: parent; anchors.margins: 8; spacing: 2
                                        Text { text: modelData.name + "  " + modelData.value; color: "#dce5f1"; font.pixelSize: 9; font.bold: true }
                                        Text { text: modelData.detail; color: "#72829d"; font.pixelSize: 8; elide: Text.ElideRight; width: parent.width }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            GlassPanel {
                visible: root.features.session_planner === true
                Layout.fillWidth: true
                Layout.preferredHeight: 430
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 17; spacing: 10
                    RowLayout { Layout.fillWidth: true
                        SectionTitle { text: gameBridge.language === "ru" ? "Планирование совершенствования" : "Cultivation Session Planner"; Layout.fillWidth: true }
                        Text { text: gameBridge.language === "ru" ? "ПРОГНОЗ → ПРЕДУПРЕЖДЕНИЕ → ИСХОД" : "PREVIEW → WARNING → RESOLUTION"; color: "#5fcfa8"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.1 }
                    }
                    Text { text: gameBridge.language === "ru" ? "Выберите действие, направление усилий и время, в течение которого готовы нести нагрузку. Мир проживёт всю длительность сессии." : "Choose what you do, where your effort goes and how long you accept the load. World time advances by the resolved duration."; color: "#8090a9"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    GridLayout {
                        Layout.fillWidth: true; columns: 3; columnSpacing: 10; rowSpacing: 5
                        Text { text: gameBridge.language === "ru" ? "ДЕЙСТВИЕ ПИСАНИЯ" : "METHOD ACTION"; color: "#6e809d"; font.pixelSize: 8; font.bold: true }
                        Text { text: gameBridge.language === "ru" ? "ЦЕЛЬ" : "FOCUS"; color: "#6e809d"; font.pixelSize: 8; font.bold: true }
                        Text { text: gameBridge.language === "ru" ? "ДЛИТЕЛЬНОСТЬ" : "DURATION"; color: "#6e809d"; font.pixelSize: 8; font.bold: true }
                        DarkComboBox {
                            Layout.fillWidth: true; model: root.planner.actions || []; textRole: "name"; valueRole: "id"; enabledRole: "eligible"
                            currentIndex: root.indexFor(root.planner.actions, root.planner.actionId)
                            onActivated: gameBridge.setCultivationSessionAction(currentValue)
                        }
                        DarkComboBox {
                            Layout.fillWidth: true; model: root.planner.focuses || []; textRole: "name"; valueRole: "id"
                            currentIndex: root.indexFor(root.planner.focuses, root.planner.focus)
                            onActivated: gameBridge.setCultivationSessionFocus(currentValue)
                        }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 5
                            Repeater {
                                model: root.planner.durations || []
                                delegate: Button {
                                    required property var modelData
                                    Layout.fillWidth: true; implicitHeight: 38; checked: root.planner.hours === modelData.id
                                    background: Rectangle { radius: 7; color: parent.checked ? "#2e755f" : (parent.hovered ? "#223753" : "#14233a"); border.color: parent.checked ? "#62c5a1" : "#30445f" }
                                    contentItem: Text { text: modelData.id + "h"; color: parent.checked ? "#effbf6" : "#91a0b8"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 9; font.bold: true }
                                    onClicked: gameBridge.setCultivationSessionHours(modelData.id)
                                }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true; Layout.fillHeight: true; radius: 11
                        color: "#0f1c30"; border.color: root.preview.riskTier === "severe" ? "#9b4b5d" : (root.preview.warningRequired ? "#9b7136" : "#31576a")
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 14; spacing: 16
                            ColumnLayout {
                                Layout.preferredWidth: 330; Layout.fillHeight: true
                                Text { text: root.preview.actionName || (gameBridge.language === "ru" ? "Выберите действие" : "Choose an action"); color: "#e4eaf4"; font.pixelSize: 14; font.bold: true }
                                Text { text: (root.preview.placeName || (gameBridge.language === "ru" ? "Неизвестное место" : "Unknown place")) + "  •  " + (gameBridge.language === "ru" ? "начало в " : "starts hour ") + (root.preview.startHour || 0) + ":00"; color: "#8191aa"; font.pixelSize: 9 }
                                Text { text: (gameBridge.language === "ru" ? "Ожидаемый прогресс  " : "Expected progress  ") + Number(root.preview.gainMin || 0).toFixed(1) + " – " + Number(root.preview.gainMax || 0).toFixed(1); color: "#69d5ad"; font.pixelSize: 11; font.bold: true }
                                Text { text: (gameBridge.language === "ru" ? "Риск " : "Risk ") + (root.preview.riskTier || (gameBridge.language === "ru" ? "неизвестно" : "unknown")).toUpperCase() + "  •  " + Number(root.preview.riskScore || 0).toFixed(0) + "/100"; color: root.preview.warningRequired ? "#dfaa61" : "#80c8ba"; font.pixelSize: 10; font.bold: true }
                                Text { visible: root.preview.eligible === false; text: (root.preview.reasons || []).join(" · "); color: "#d17d8d"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Item { Layout.fillHeight: true }
                                Button {
                                    id: beginSessionButton
                                    Layout.fillWidth: true; implicitHeight: 41
                                    enabled: root.preview.eligible === true && !root.planner.pending.status
                                    background: Rectangle { radius: 8; color: beginSessionButton.enabled ? (beginSessionButton.hovered ? "#378a70" : "#2c705d") : "#273243"; border.color: beginSessionButton.enabled ? "#5eb493" : "#3a4658" }
                                    contentItem: Text { text: root.preview.warningRequired ? (gameBridge.language === "ru" ? "Принять риск и начать" : "Review risk and begin") : (gameBridge.language === "ru" ? "Начать сессию" : "Begin session"); color: beginSessionButton.enabled ? "#f0faf6" : "#778399"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10; font.bold: true }
                                    onClicked: gameBridge.startCultivationSession()
                                }
                            }
                            Rectangle { width: 1; Layout.fillHeight: true; color: "#293b57" }
                            ColumnLayout {
                                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 6
                                Text { text: gameBridge.language === "ru" ? "УЧТЁННЫЕ ПРАВИЛА" : "EXPLAINED RULES"; color: "#8192ac"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.0 }
                                Repeater {
                                    model: root.preview.rules || []
                                    delegate: RowLayout {
                                        required property var modelData
                                        Layout.fillWidth: true
                                        Text { text: modelData.impact === "risk" ? "▲" : (modelData.impact === "gain" ? "◆" : "•"); color: modelData.impact === "risk" ? "#cf7a88" : "#65cda7"; font.pixelSize: 9 }
                                        Text { text: modelData.label; color: "#aab6c8"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                    }
                                }
                                Item { Layout.fillHeight: true }
                                Text { visible: !!root.planner.lastSession.sessionId; text: "LAST  " + (root.planner.lastSession.actionName || "") + " · " + Number(root.planner.lastSession.actualGain || 0).toFixed(1) + " progress · " + (root.planner.lastSession.status || ""); color: "#7386a2"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            }
                        }
                    }
                }
            }

            GlassPanel {
                visible: root.features.breakthrough_dossier === true
                Layout.fillWidth: true
                Layout.preferredHeight: 350
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 16; spacing: 9
                    RowLayout { Layout.fillWidth: true
                        SectionTitle { text: "Prepared Breakthrough Dossier"; Layout.fillWidth: true }
                        Text { text: root.breakthroughPreview.major ? "MAJOR REALM" : "MINOR LEVEL"; color: "#d4b967"; font.pixelSize: 8; font.bold: true }
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: 10
                        DarkComboBox {
                            Layout.preferredWidth: 190; model: root.dossier.approaches || []; textRole: "name"; valueRole: "id"
                            currentIndex: root.indexFor(root.dossier.approaches, root.dossier.approach)
                            onActivated: gameBridge.setBreakthroughApproach(currentValue)
                        }
                        Text { text: "Success " + Number(root.breakthroughPreview.successMin || 0).toFixed(0) + "–" + Number(root.breakthroughPreview.successMax || 0).toFixed(0) + "%"; color: "#68d5ad"; font.pixelSize: 11; font.bold: true }
                        Text { text: "Foundation score " + Number(root.breakthroughPreview.foundationScore || 0).toFixed(1); color: "#9aabc0"; font.pixelSize: 10 }
                        Item { Layout.fillWidth: true }
                        Button {
                            id: prepareButton; implicitWidth: 170; implicitHeight: 39; enabled: root.breakthroughPreview.eligible === true
                            background: Rectangle { radius: 8; color: prepareButton.enabled ? "#315e73" : "#293343"; border.color: prepareButton.enabled ? "#5b91a9" : "#3d4859" }
                            contentItem: Text { text: root.dossier.prepared.planId ? "Dossier prepared" : "Prepare dossier"; color: prepareButton.enabled ? "#ecf5f8" : "#748095"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 10; font.bold: true }
                            onClicked: gameBridge.prepareBreakthrough()
                        }
                    }
                    Text { text: "The resolver checks these exact predicates again. A failed ritual keeps progress but creates recoverable—sometimes persistent—consequences."; color: "#7889a4"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    GridLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true; columns: 2; columnSpacing: 8; rowSpacing: 7
                        Repeater {
                            model: root.breakthroughPreview.requirements || []
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true; Layout.fillHeight: true; radius: 8; color: modelData.met ? "#16352f" : "#30232d"; border.color: modelData.met ? "#3f7967" : "#704253"
                                RowLayout { anchors.fill: parent; anchors.margins: 10
                                    Text { text: modelData.met ? "◆" : "◇"; color: modelData.met ? "#68d7ad" : "#cf788a"; font.pixelSize: 13 }
                                    Text { text: modelData.label; color: "#cbd4e1"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                    Text { visible: modelData.value !== undefined; text: String(modelData.value); color: "#91a3bc"; font.family: "Consolas"; font.pixelSize: 9 }
                                }
                            }
                        }
                    }
                }
            }

            GlassPanel {
                Layout.fillWidth: true
                Layout.preferredHeight: nodeList.contentHeight + 112
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 16; spacing: 9
                    SectionTitle { text: gameBridge.language === "ru" ? "Восемь необратимых узлов писания" : "Eight Irreversible Method Nodes" }
                    Text { text: gameBridge.language === "ru" ? "Каждый выбор открывает действие, меняет правило, условие доступа или длительное последствие. После принятия путь нельзя незаметно заменить." : "Every choice opens a command, rule, eligibility condition or lasting consequence. Options are compared before commitment and cannot be silently swapped."; color: "#7a8aa4"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    ListView {
                        id: nodeList
                        Layout.fillWidth: true; Layout.preferredHeight: contentHeight
                        interactive: false; spacing: 8; model: root.method.nodes || []
                        delegate: Rectangle {
                            id: nodeCard
                            required property var modelData
                            property var nodeData: modelData
                            width: nodeList.width
                            height: 92 + (nodeData.options ? nodeData.options.length * 94 : 0)
                            radius: 10; color: nodeData.status === "chosen" ? "#16312f" : "#111f34"; border.color: nodeData.status === "chosen" ? "#4a9079" : (nodeData.status === "available" ? "#8a7041" : "#2d405d")
                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 12; spacing: 6
                                RowLayout { Layout.fillWidth: true
                                    Text { text: (gameBridge.language === "ru" ? "УЗЕЛ " : "NODE ") + nodeCard.nodeData.index + "  —  " + nodeCard.nodeData.name; color: "#e2e8f1"; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                                    Text { text: String(nodeCard.nodeData.status || "locked").toUpperCase(); color: nodeCard.nodeData.status === "chosen" ? "#65d5aa" : (nodeCard.nodeData.status === "available" ? "#dbbd70" : "#72829b"); font.pixelSize: 8; font.bold: true }
                                }
                                Text { text: nodeCard.nodeData.description; color: "#8998af"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Text { visible: nodeCard.nodeData.status === "locked"; text: nodeCard.nodeData.reason || ""; color: "#b97986"; font.pixelSize: 8; Layout.fillWidth: true }
                                Repeater {
                                    model: nodeCard.nodeData.options || []
                                    delegate: Rectangle {
                                        required property var modelData
                                        Layout.fillWidth: true; Layout.preferredHeight: 86; radius: 8
                                        color: modelData.chosen ? "#25483e" : "#0e192b"; border.color: modelData.chosen ? "#5ca58a" : "#293b57"
                                        RowLayout {
                                            anchors.fill: parent; anchors.margins: 9; spacing: 10
                                            ColumnLayout {
                                                Layout.fillWidth: true; spacing: 2
                                                Text { text: modelData.name; color: modelData.chosen ? "#78ddb7" : "#d8e0ec"; font.pixelSize: 10; font.bold: true }
                                                Text { text: modelData.effect; color: "#aebacb"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                                                Text { text: (gameBridge.language === "ru" ? "Цена: " : "Tradeoff: ") + modelData.tradeoff; color: "#c47c89"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
                                            }
                                            Button {
                                                id: chooseNodeButton; implicitWidth: 92; implicitHeight: 34
                                                enabled: nodeCard.nodeData.status === "available" && !modelData.chosen
                                                background: Rectangle { radius: 7; color: chooseNodeButton.enabled ? (chooseNodeButton.hovered ? "#3a806a" : "#2c6958") : "#273143" }
                                                contentItem: Text { text: modelData.chosen ? (gameBridge.language === "ru" ? "Встроено" : "Integrated") : (gameBridge.language === "ru" ? "Выбрать" : "Choose"); color: chooseNodeButton.enabled ? "#eff9f5" : "#737f93"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.pixelSize: 9; font.bold: true }
                                                onClicked: gameBridge.chooseCultivationNode(nodeCard.nodeData.id, modelData.id)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Item { Layout.fillWidth: true; Layout.preferredHeight: 18 }
        }
    }
}
