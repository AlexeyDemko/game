import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root

    RowLayout {
        anchors.fill: parent
        spacing: 14

        GlassPanel {
            id: mapPanel
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 680

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        SectionTitle { text: gameBridge.worldInfo.name || "World" }
                        Text {
                            text: (gameBridge.worldInfo.era || "") + "  •  Qi " + (gameBridge.worldInfo.qiDensity || 0) + "  •  Aggression " + (gameBridge.worldInfo.aggressiveness || 0)
                            color: "#7f8eaa"
                            font.pixelSize: 11
                        }
                    }
                    Text {
                        text: (gameBridge.worldInfo.livingNpcs || 0) + " living cultivators"
                        color: "#62ddb0"
                        font.pixelSize: 11
                    }
                }

                Rectangle {
                    id: mapArea
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 12
                    color: "#0d172a"
                    border.color: "#263a5e"
                    clip: true

                    Canvas {
                        id: mapCanvas
                        anchors.fill: parent
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)

                            ctx.strokeStyle = "#182946"
                            ctx.lineWidth = 1
                            for (var gx = 60; gx < width; gx += 60) {
                                ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, height); ctx.stroke()
                            }
                            for (var gy = 60; gy < height; gy += 60) {
                                ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(width, gy); ctx.stroke()
                            }

                            var links = gameBridge.regionConnections
                            ctx.strokeStyle = "#4a6289"
                            ctx.lineWidth = 2
                            for (var i = 0; i < links.length; ++i) {
                                var link = links[i]
                                ctx.beginPath()
                                ctx.moveTo(link.x1 * width, link.y1 * height)
                                ctx.lineTo(link.x2 * width, link.y2 * height)
                                ctx.stroke()
                            }
                        }
                    }

                    Connections {
                        target: gameBridge
                        function onStateChanged() { mapCanvas.requestPaint() }
                    }

                    Repeater {
                        model: gameBridge.regions
                        delegate: Rectangle {
                            required property var modelData
                            width: 150
                            height: 64
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height - height / 2
                            radius: 12
                            color: modelData.selected ? "#253d63" : "#162641"
                            border.width: modelData.playerHere ? 2 : 1
                            border.color: modelData.playerHere ? "#dcb45c" : (modelData.selected ? "#6290cf" : "#334b72")

                            Column {
                                anchors.centerIn: parent
                                spacing: 2
                                Text {
                                    width: 136
                                    text: modelData.name
                                    color: "#edf2fb"
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                    horizontalAlignment: Text.AlignHCenter
                                    elide: Text.ElideRight
                                }
                                Text {
                                    width: 136
                                    text: modelData.type + "  •  Qi " + modelData.qi + "  •  D" + modelData.danger
                                    color: "#8092b2"
                                    font.pixelSize: 9
                                    horizontalAlignment: Text.AlignHCenter
                                }
                                Text {
                                    width: 136
                                    text: modelData.playerHere ? "YOU ARE HERE" : (modelData.controller && modelData.controller !== "Unclaimed" ? modelData.controller : "UNCLAIMED")
                                    color: modelData.playerHere ? "#e2bb62" : "#62789b"
                                    font.pixelSize: 8
                                    font.bold: modelData.playerHere
                                    horizontalAlignment: Text.AlignHCenter
                                    elide: Text.ElideRight
                                }
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: gameBridge.selectRegion(modelData.id)
                            }
                        }
                    }

                    Repeater {
                        model: gameBridge.worldEntities
                        delegate: Item {
                            required property var modelData
                            width: modelData.player ? 18 : (modelData.tracked ? 14 : 10)
                            height: width
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height - height / 2
                            z: 10
                            Behavior on x { NumberAnimation { duration: 520; easing.type: Easing.InOutQuad } }
                            Behavior on y { NumberAnimation { duration: 520; easing.type: Easing.InOutQuad } }

                            Rectangle {
                                anchors.fill: parent
                                radius: width / 2
                                color: modelData.player ? "#f3c866" : (modelData.tracked ? "#ff718a" : (modelData.known ? "#6ad8b0" : "#51627f"))
                                border.width: modelData.player || modelData.tracked ? 2 : 1
                                border.color: "#f6f0de"
                            }
                            Text {
                                visible: modelData.player || modelData.tracked
                                anchors.left: parent.right
                                anchors.leftMargin: 5
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.name
                                color: modelData.player ? "#f3c866" : "#dce4f5"
                                font.pixelSize: 9
                                font.bold: true
                            }
                        }
                    }


                    Repeater {
                        model: gameBridge.worldIncidents
                        delegate: Item {
                            required property var modelData
                            width: 28; height: 28
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height - height / 2
                            z: 20
                            Rectangle {
                                anchors.fill: parent; radius: 14
                                color: modelData.type === "death" || modelData.type === "player_death" ? "#6d3341" : (modelData.type === "sect_war" ? "#74482b" : "#243b5c")
                                border.color: "#c6d2e5"; border.width: 1
                                Text { anchors.centerIn: parent; text: modelData.icon; color: "#f1e5d1"; font.pixelSize: 14 }
                            }
                            ToolTip.visible: incidentMouse.containsMouse
                            ToolTip.text: modelData.title
                            MouseArea { id: incidentMouse; anchors.fill: parent; hoverEnabled: true }
                            SequentialAnimation on scale {
                                loops: Animation.Infinite
                                NumberAnimation { from: 0.94; to: 1.08; duration: 800; easing.type: Easing.InOutSine }
                                NumberAnimation { from: 1.08; to: 0.94; duration: 800; easing.type: Easing.InOutSine }
                            }
                        }
                    }

                    Rectangle {
                        anchors.left: parent.left
                        anchors.bottom: parent.bottom
                        anchors.margins: 12
                        width: legendRow.implicitWidth + 20
                        height: 32
                        radius: 8
                        color: "#b00a1324"
                        Row {
                            id: legendRow
                            anchors.centerIn: parent
                            spacing: 12
                            Text { text: "● You"; color: "#f3c866"; font.pixelSize: 9 }
                            Text { text: "● Tracked"; color: "#ff718a"; font.pixelSize: 9 }
                            Text { text: "● Known"; color: "#6ad8b0"; font.pixelSize: 9 }
                            Text { text: "● Unknown"; color: "#71809c"; font.pixelSize: 9 }
                        }
                    }
                }
            }
        }

        GlassPanel {
            Layout.preferredWidth: 330
            Layout.minimumWidth: 290
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 18
                spacing: 12

                Text {
                    text: gameBridge.selectedRegion.name || "Select a region"
                    color: "#67dfb1"
                    font.pixelSize: 20
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                }
                Text {
                    text: gameBridge.selectedRegion.type ? gameBridge.selectedRegion.type + " • " + gameBridge.selectedRegion.element : "Click a region node to inspect it."
                    color: "#8d9bb7"
                    font.pixelSize: 12
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#2b3b61" }

                GridLayout {
                    columns: 2
                    columnSpacing: 18
                    rowSpacing: 10
                    Text { text: "Qi density"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: (gameBridge.selectedRegion.qi || "—") + "/10"; color: "#e7edf8"; font.bold: true }
                    Text { text: "Danger"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: (gameBridge.selectedRegion.danger || "—") + "/10"; color: "#e7edf8"; font.bold: true }
                    Text { text: "Cultivators"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: gameBridge.selectedRegion.npcCount === undefined ? "—" : gameBridge.selectedRegion.npcCount; color: "#e7edf8"; font.bold: true }
                    Text { text: "Known"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: gameBridge.selectedRegion.knownCount === undefined ? "—" : gameBridge.selectedRegion.knownCount; color: "#e7edf8"; font.bold: true }
                    Text { text: "Hidden places"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: gameBridge.selectedRegion.hidden === undefined ? "—" : gameBridge.selectedRegion.hidden; color: "#e7edf8"; font.bold: true }
                    Text { text: "Controlled by"; color: "#7787a5"; font.pixelSize: 11 }
                    Text { text: gameBridge.selectedRegion.controller || "Unclaimed"; color: "#d0b16a"; font.bold: true; elide: Text.ElideRight }
                }

                SectionTitle { text: "Resources" }
                Text {
                    text: gameBridge.selectedRegion.resources || "Unknown"
                    color: "#aeb9cf"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                SectionTitle { text: "Routes" }
                Text {
                    text: gameBridge.selectedRegion.connections || "None"
                    color: "#aeb9cf"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Rectangle {
                    visible: gameBridge.selectedRegion.playerHere === true
                    Layout.fillWidth: true
                    height: 42
                    radius: 9
                    color: "#2b302e"
                    border.color: "#c6a753"
                    Text { anchors.centerIn: parent; text: "You are here  •  " + (gameBridge.player.activity || "cultivate"); color: "#e8ca7a"; font.pixelSize: 11; font.bold: true }
                }

                Button {
                    visible: gameBridge.selectedRegion.canTravel === true
                    Layout.fillWidth: true
                    implicitHeight: 42
                    text: "Travel here"
                    background: Rectangle { radius: 9; color: parent.hovered ? "#387866" : "#2b6154"; border.color: "#5ca98f" }
                    contentItem: Text { text: parent.text; color: "#edf5f2"; font.pixelSize: 11; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    onClicked: gameBridge.travelToRegion(gameBridge.selectedRegion.id)
                }
                Item { Layout.fillHeight: true }

                Text {
                    text: "Map 2.0 shows travel, battles, deaths, exceptional births, sect wars and territory changes from the live simulation."
                    color: "#5f6c87"
                    font.pixelSize: 9
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }
}
