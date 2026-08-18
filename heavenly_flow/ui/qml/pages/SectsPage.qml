import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root
    property var sect: gameBridge.sectState || ({})
    property var activeDuty: sect.activeDuty || ({})
    property bool ru: gameBridge.language === "ru"

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: content.implicitHeight + 24
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { }

        ColumnLayout {
            id: content
            width: parent.width - 12
            spacing: 12

            GlassPanel {
                Layout.fillWidth: true
                Layout.preferredHeight: 180
                RowLayout {
                    anchors.fill: parent; anchors.margins: 18; spacing: 18
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 7
                        Text { text: root.sect.name || (root.ru ? "Секта Зелёного Тростника" : "Verdant Reed Sect"); color: "#eef2f9"; font.pixelSize: 22; font.bold: true }
                        Text { text: root.ru ? "«Гибкость переживает бурю; корень хранит форму; вода должна быть возвращена миру»." : (root.sect.philosophy || "Survive by bending, grow by rooting, repay water taken from the world."); color: "#8ebcad"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: (root.ru ? "Состояние: " : "State: ") + (root.sect.transformation || "unresolved"); color: "#d9bd72"; font.pixelSize: 10; font.bold: true }
                        Text { text: root.ru ? "Здесь статус — это доступ, расписание и ответственность, а не ещё один уровень персонажа." : "Status is access, schedule and liability—not another character level."; color: "#7789a5"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Rectangle {
                        Layout.preferredWidth: 310; Layout.fillHeight: true; radius: 11
                        color: "#111f34"; border.color: "#344a69"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14; spacing: 6
                            Text { text: root.ru ? "ВАШЕ ПОЛОЖЕНИЕ" : "YOUR STANDING"; color: "#6ed5ae"; font.pixelSize: 8; font.bold: true; font.letterSpacing: 1.2 }
                            Text { text: root.sect.rankName || "—"; color: "#f0e0a8"; font.pixelSize: 17; font.bold: true }
                            Text { text: (root.ru ? "Вклад " : "Contribution ") + (root.sect.contribution || 0) + "  •  " + (root.ru ? "репутация " : "reputation ") + (root.sect.reputation || 0); color: "#aab7ca"; font.pixelSize: 9 }
                            Text { text: root.sect.mentor ? ((root.ru ? "Наставник: " : "Mentor: ") + root.sect.mentor) : (root.ru ? "Наставник не выбран" : "No mentor accepted"); color: root.sect.mentor ? "#70cba9" : "#7b8ba5"; font.pixelSize: 9 }
                            Item { Layout.fillHeight: true }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 6
                                Button { visible: root.sect.canPetition === true; Layout.fillWidth: true; text: root.ru ? "ПРОСИТЬ ИСПЫТАНИЕ" : "PETITION"; onClicked: gameBridge.petitionSect() }
                                Button { visible: root.sect.canEvaluate === true; Layout.fillWidth: true; text: root.ru ? "СЛУШАНИЕ" : "HEARING"; onClicked: gameBridge.evaluateSectAdmission() }
                                Button { visible: root.sect.canLeave === true; Layout.fillWidth: true; text: root.ru ? "ПОКИНУТЬ" : "LEAVE"; onClicked: gameBridge.leaveSect() }
                            }
                        }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: 300; spacing: 12
                GlassPanel {
                    Layout.preferredWidth: 390; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 8
                        SectionTitle { text: root.ru ? "Испытание Трёх доказательств" : "Trial of Three Proofs" }
                        Text { text: root.ru ? "Корень — исполненное обязательство. Изгиб — решение без грубой силы. Чистая вода — устойчивость перед искушением." : "Root is costly commitment. Bend is resolution without brute force. Clear Water is stable restraint under temptation."; color: "#7e8fa9"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Repeater {
                            model: [
                                {id: "root", name: root.ru ? "КОРЕНЬ" : "ROOT"},
                                {id: "bend", name: root.ru ? "ИЗГИБ" : "BEND"},
                                {id: "clear_water", name: root.ru ? "ЧИСТАЯ ВОДА" : "CLEAR WATER"}
                            ]
                            delegate: Rectangle {
                                required property var modelData
                                property var proof: {
                                    var rows = root.sect.proofs || []
                                    for (var i = 0; i < rows.length; ++i) if (rows[i].id === modelData.id) return rows[i]
                                    return ({})
                                }
                                Layout.fillWidth: true; height: 52; radius: 8
                                color: proof.evidenceId ? "#18372f" : "#131f32"; border.color: proof.evidenceId ? "#4eaa88" : "#30445f"
                                Column { anchors.fill: parent; anchors.margins: 8; spacing: 3
                                    Text { text: (proof.evidenceId ? "✓  " : "○  ") + modelData.name; color: proof.evidenceId ? "#72dab1" : "#8999b0"; font.pixelSize: 9; font.bold: true }
                                    Text { text: proof.summary || (root.ru ? "Нужен живой свидетель и причинная запись" : "Needs a living witness and causal record"); color: "#71829b"; font.pixelSize: 8; elide: Text.ElideRight; width: parent.width }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 8
                        RowLayout { Layout.fillWidth: true
                            SectionTitle { text: root.ru ? "Обязанности и цена членства" : "Duties and Membership Cost"; Layout.fillWidth: true }
                            Button { visible: !!root.activeDuty.dutyId; text: root.ru ? "ЗАВЕРШИТЬ" : "COMPLETE"; onClicked: gameBridge.completeSectDuty() }
                        }
                        Text { visible: !!root.activeDuty.dutyId; text: (root.ru ? "В работе: " : "Active: ") + root.activeDuty.dutyId + "  •  " + (root.ru ? "до T" : "until T") + root.activeDuty.workUntilTick; color: "#dbbd70"; font.pixelSize: 9 }
                        Repeater {
                            model: root.sect.duties || []
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true; height: 65; radius: 8; color: "#121f32"; border.color: "#2e4360"
                                RowLayout { anchors.fill: parent; anchors.margins: 9; spacing: 8
                                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                                        Text { text: root.ru ? modelData.nameRu : modelData.name; color: "#dce5ef"; font.pixelSize: 10; font.bold: true }
                                        Text { text: root.ru ? modelData.descriptionRu : modelData.description; color: "#7688a2"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        Text { text: modelData.hours + (root.ru ? " ч.  •  вклад +" : "h  •  contribution +") + modelData.contribution; color: "#64cba5"; font.pixelSize: 8 }
                                    }
                                    Button { implicitWidth: 82; enabled: modelData.eligible; text: root.ru ? "ПРИНЯТЬ" : "ACCEPT"; onClicked: gameBridge.acceptSectDuty(modelData.id) }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: 330; spacing: 12
                GlassPanel {
                    Layout.preferredWidth: 390; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 7
                        SectionTitle { text: root.ru ? "Наставники — отношения и совместимость" : "Mentors — Relationship and Fit" }
                        Repeater {
                            model: gameBridge.sectMentors || []
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true; height: 49; radius: 8; color: "#121f32"; border.color: root.sect.mentor === modelData.name ? "#63cba5" : "#2c405d"
                                RowLayout { anchors.fill: parent; anchors.margins: 8
                                    ColumnLayout { Layout.fillWidth: true; spacing: 1
                                        Text { text: modelData.name + "  •  " + modelData.role; color: "#dbe4ef"; font.pixelSize: 9; font.bold: true }
                                        Text { text: (root.ru ? "доверие " : "trust ") + modelData.trust + "  •  " + (root.ru ? "уважение " : "respect ") + modelData.respect; color: "#74869f"; font.pixelSize: 8 }
                                    }
                                    Button { implicitWidth: 74; enabled: modelData.alive; text: root.ru ? "ПРОСИТЬ" : "PETITION"; onClicked: gameBridge.chooseSectMentor(modelData.id) }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 15; spacing: 7
                        SectionTitle { text: root.ru ? "Зал главных писаний" : "Primary Scripture Hall" }
                        Text { text: root.ru ? "Это не боевые приёмы. Новое главное писание меняет предел пути; копия требует ранга, вклада и совместимого учителя." : "These are not combat moves. A primary scripture changes the path ceiling and requires rank, contribution and a compatible teacher."; color: "#7d8ea7"; font.pixelSize: 9; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Repeater {
                            model: gameBridge.scriptureHall || []
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true; height: 76; radius: 8; color: modelData.compatible ? "#14283a" : "#171e2d"; border.color: modelData.eligible ? "#61b998" : "#32435c"
                                RowLayout { anchors.fill: parent; anchors.margins: 9; spacing: 8
                                    ColumnLayout { Layout.fillWidth: true; spacing: 2
                                        Text { text: modelData.name; color: modelData.compatible ? "#e7d08b" : "#8390a3"; font.pixelSize: 10; font.bold: true }
                                        Text { text: modelData.grade + "  •  " + (root.ru ? "предел " : "ceiling ") + modelData.ceiling + "  •  " + modelData.cost; color: "#6fcaa8"; font.pixelSize: 8 }
                                        Text { text: modelData.description; color: "#7889a1"; font.pixelSize: 8; elide: Text.ElideRight; Layout.fillWidth: true }
                                        Text { visible: !modelData.eligible; text: (modelData.reasons || []).join(" • "); color: "#ad7180"; font.pixelSize: 7; elide: Text.ElideRight; Layout.fillWidth: true }
                                    }
                                    Button { implicitWidth: 85; enabled: modelData.eligible; text: root.ru ? "ИЗУЧИТЬ" : "STUDY"; onClicked: gameBridge.studySectScripture(modelData.id) }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: 225; spacing: 12
                GlassPanel {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    ColumnLayout { anchors.fill: parent; anchors.margins: 15; spacing: 7
                        SectionTitle { text: root.ru ? "Внутренние позиции — только известные вам факты" : "Internal Positions — Known Evidence Only" }
                        Repeater { model: root.sect.factions || []; delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; height: 48; radius: 8; color: "#121f32"; border.color: "#2e425f"
                            Column { anchors.fill: parent; anchors.margins: 8; spacing: 2
                                Text { text: modelData.name + "  •  " + (root.ru ? "известных улик " : "known evidence ") + modelData.knownEvidence; color: "#d9e1ec"; font.pixelSize: 9; font.bold: true }
                                Text { text: modelData.agenda; color: "#7889a1"; font.pixelSize: 8; elide: Text.ElideRight; width: parent.width }
                            }
                        }}
                        Item { Layout.fillHeight: true }
                    }
                }
                GlassPanel {
                    Layout.preferredWidth: 410; Layout.fillHeight: true
                    ColumnLayout { anchors.fill: parent; anchors.margins: 15; spacing: 7
                        SectionTitle { text: root.ru ? "Живые сюжетные линии" : "Living Story Arcs" }
                        Repeater { model: gameBridge.storyArcs || []; delegate: RowLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Text { text: modelData.name; color: "#dce5ef"; font.pixelSize: 9; Layout.fillWidth: true; elide: Text.ElideRight }
                            Text { text: modelData.current + " / " + modelData.total; color: "#d9bd72"; font.pixelSize: 9; font.bold: true }
                            Text { text: modelData.status; color: modelData.status === "completed" ? "#67caa6" : "#7789a4"; font.pixelSize: 8 }
                        }}
                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }
    }
}
