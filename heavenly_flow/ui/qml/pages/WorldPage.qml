import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root

    function placeColor(kind) {
        if (kind === "danger") return "#a94c3c"
        if (kind === "sect") return "#765596"
        if (kind === "city") return "#3e6f66"
        if (kind === "landmark") return "#597fa0"
        return "#557358"
    }

    RowLayout {
        anchors.fill: parent
        spacing: 12

        GlassPanel {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 760

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        SectionTitle { text: gameBridge.worldInfo.name || "Living World" }
                        Text {
                            text: (gameBridge.worldInfo.era || "") + "  ·  " + (gameBridge.worldInfo.regions || 0) + " regions  ·  " + gameBridge.places.length + " known places"
                            color: "#7f8eaa"
                            font.pixelSize: 9
                        }
                    }
                    Rectangle {
                        Layout.preferredWidth: 300
                        Layout.preferredHeight: 42
                        radius: 8
                        color: gameBridge.player.travelling ? "#263d48" : "#17263b"
                        border.color: gameBridge.player.travelling ? "#7bb4a9" : "#32465f"
                        Column {
                            anchors.fill: parent
                            anchors.margins: 7
                            spacing: 4
                            Text {
                                text: gameBridge.player.travelling
                                      ? "Travelling to " + gameBridge.player.travelTarget + " · " + gameBridge.player.travelHours + "h"
                                      : "At " + (gameBridge.player.place || "the road") + " · " + gameBridge.player.spiritStones + " spirit stones"
                                color: gameBridge.player.travelling ? "#d8f2e8" : "#b7c5d7"
                                font.pixelSize: 9
                                font.bold: true
                            }
                            Rectangle {
                                width: parent.width
                                height: 5
                                radius: 3
                                color: "#101a28"
                                Rectangle {
                                    width: parent.width * (gameBridge.player.travelling ? gameBridge.player.travelProgress : 100) / 100
                                    height: parent.height
                                    radius: 3
                                    color: gameBridge.player.travelling ? "#74b8a7" : "#637f72"
                                    Behavior on width { NumberAnimation { duration: 500 } }
                                }
                            }
                        }
                    }

                }

                Rectangle {
                    id: mapArea
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 12
                    color: "#b8dcd8"
                    border.color: "#739b91"
                    border.width: 2
                    clip: true

                    Canvas {
                        id: mapCanvas
                        anchors.fill: parent

                        function coastline(ctx, w, h) {
                            ctx.beginPath()
                            ctx.moveTo(w * 0.055, h * 0.46)
                            ctx.quadraticCurveTo(w * 0.035, h * 0.38, w * 0.09, h * 0.31)
                            ctx.quadraticCurveTo(w * 0.13, h * 0.22, w * 0.23, h * 0.20)
                            ctx.quadraticCurveTo(w * 0.27, h * 0.12, w * 0.36, h * 0.16)
                            ctx.quadraticCurveTo(w * 0.43, h * 0.21, w * 0.48, h * 0.14)
                            ctx.quadraticCurveTo(w * 0.55, h * 0.09, w * 0.62, h * 0.16)
                            ctx.quadraticCurveTo(w * 0.70, h * 0.12, w * 0.75, h * 0.20)
                            ctx.quadraticCurveTo(w * 0.84, h * 0.18, w * 0.88, h * 0.28)
                            ctx.quadraticCurveTo(w * 0.96, h * 0.30, w * 0.90, h * 0.39)
                            ctx.quadraticCurveTo(w * 0.98, h * 0.45, w * 0.90, h * 0.53)
                            ctx.quadraticCurveTo(w * 0.91, h * 0.63, w * 0.80, h * 0.63)
                            ctx.quadraticCurveTo(w * 0.76, h * 0.73, w * 0.66, h * 0.70)
                            ctx.quadraticCurveTo(w * 0.60, h * 0.82, w * 0.49, h * 0.75)
                            ctx.quadraticCurveTo(w * 0.42, h * 0.82, w * 0.34, h * 0.75)
                            ctx.quadraticCurveTo(w * 0.27, h * 0.87, w * 0.19, h * 0.77)
                            ctx.quadraticCurveTo(w * 0.10, h * 0.78, w * 0.11, h * 0.67)
                            ctx.quadraticCurveTo(w * 0.04, h * 0.60, w * 0.075, h * 0.52)
                            ctx.quadraticCurveTo(w * 0.095, h * 0.48, w * 0.055, h * 0.46)
                            ctx.closePath()
                        }

                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)

                            var ocean = ctx.createLinearGradient(0, 0, 0, height)
                            ocean.addColorStop(0, "#cfe9e4")
                            ocean.addColorStop(1, "#9ccdc9")
                            ctx.fillStyle = ocean
                            ctx.fillRect(0, 0, width, height)

                            // Quiet cartographic grid and water-current marks.
                            ctx.strokeStyle = "rgba(78, 142, 134, 0.22)"
                            ctx.lineWidth = 1
                            for (var gx = 45; gx < width; gx += 90) {
                                ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, height); ctx.stroke()
                            }
                            for (var gy = 45; gy < height; gy += 90) {
                                ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(width, gy); ctx.stroke()
                            }
                            ctx.strokeStyle = "rgba(78, 145, 136, 0.46)"
                            for (var wave = 0; wave < 18; ++wave) {
                                var wx = (wave * 137) % Math.max(1, width)
                                var wy = 30 + ((wave * 83) % Math.max(1, height - 60))
                                ctx.beginPath(); ctx.arc(wx, wy, 10, Math.PI * 0.12, Math.PI * 0.88); ctx.stroke()
                            }

                            coastline(ctx, width, height)
                            var land = ctx.createLinearGradient(0, height * 0.1, 0, height * 0.85)
                            land.addColorStop(0, "#dce9a9")
                            land.addColorStop(0.48, "#cbdc8d")
                            land.addColorStop(1, "#b5c97d")
                            ctx.fillStyle = land
                            ctx.fill()

                            ctx.save()
                            coastline(ctx, width, height)
                            ctx.clip()

                            // Regional biomes blend into one landmass.
                            var regions = gameBridge.regions
                            var biomeColors = [
                                [75, 158, 87], [203, 193, 104], [72, 148, 104],
                                [165, 144, 91], [130, 177, 91], [65, 143, 91]
                            ]
                            for (var r = 0; r < regions.length; ++r) {
                                var region = regions[r]
                                var cx = region.x * width
                                var cy = region.y * height
                                var gradient = ctx.createRadialGradient(cx, cy, 8, cx, cy, Math.max(width, height) * 0.25)
                                var bc = biomeColors[r % biomeColors.length]
                                gradient.addColorStop(0, "rgba(" + bc[0] + "," + bc[1] + "," + bc[2] + ",0.78)")
                                gradient.addColorStop(1, "rgba(" + bc[0] + "," + bc[1] + "," + bc[2] + ",0.02)")
                                ctx.fillStyle = gradient
                                ctx.fillRect(0, 0, width, height)
                            }

                            // Forest texture is deterministic and therefore stable between refreshes.
                            for (var tree = 0; tree < 150; ++tree) {
                                var tx = ((tree * 67) % 860) / 860 * width
                                var ty = (0.15 + (((tree * 41) % 610) / 610) * 0.61) * height
                                ctx.fillStyle = tree % 3 === 0 ? "rgba(45,126,76,0.46)" : "rgba(67,145,83,0.38)"
                                ctx.beginPath(); ctx.arc(tx, ty, 1.3 + (tree % 3), 0, Math.PI * 2); ctx.fill()
                            }

                            // Mountain chains and two rivers give the eye landmarks to follow.
                            ctx.strokeStyle = "rgba(92,78,57,0.64)"
                            ctx.fillStyle = "rgba(171,155,111,0.68)"
                            ctx.lineWidth = 1.2
                            for (var mountain = 0; mountain < 17; ++mountain) {
                                var mx = width * (0.28 + mountain * 0.025)
                                var my = height * (0.43 + Math.sin(mountain * 0.72) * 0.08)
                                ctx.beginPath(); ctx.moveTo(mx - 7, my + 6); ctx.lineTo(mx, my - 7 - mountain % 3); ctx.lineTo(mx + 8, my + 6); ctx.closePath(); ctx.fill(); ctx.stroke()
                            }
                            ctx.strokeStyle = "rgba(55,142,172,0.82)"
                            ctx.lineWidth = 2
                            ctx.beginPath(); ctx.moveTo(width * 0.43, height * 0.36); ctx.bezierCurveTo(width * 0.48, height * 0.42, width * 0.45, height * 0.61, width * 0.57, height * 0.76); ctx.stroke()
                            ctx.beginPath(); ctx.moveTo(width * 0.70, height * 0.24); ctx.bezierCurveTo(width * 0.66, height * 0.39, width * 0.79, height * 0.47, width * 0.82, height * 0.63); ctx.stroke()

                            // Roads connect services, while the land remains continuous.
                            var roads = gameBridge.placeConnections
                            for (var i = 0; i < roads.length; ++i) {
                                var road = roads[i]
                                ctx.strokeStyle = road.major ? "rgba(112,87,57,0.72)" : "rgba(126,102,69,0.56)"
                                ctx.lineWidth = road.major ? 2.2 : 1.2
                                if (ctx.setLineDash) ctx.setLineDash(road.major ? [7, 4] : [3, 4])
                                ctx.beginPath()
                                ctx.moveTo(road.x1 * width, road.y1 * height)
                                var bend = ((i % 2) ? 1 : -1) * 18
                                ctx.quadraticCurveTo((road.x1 + road.x2) * width / 2 + bend, (road.y1 + road.y2) * height / 2, road.x2 * width, road.y2 * height)
                                ctx.stroke()
                            }
                            if (ctx.setLineDash) ctx.setLineDash([])
                            ctx.restore()

                            coastline(ctx, width, height)
                            ctx.strokeStyle = "rgba(54,84,62,0.38)"
                            ctx.lineWidth = 8
                            ctx.stroke()
                            coastline(ctx, width, height)
                            ctx.strokeStyle = "#395948"
                            ctx.lineWidth = 2
                            ctx.stroke()

                            // Small southern island.
                            ctx.beginPath(); ctx.ellipse(width * 0.18, height * 0.86, width * 0.045, height * 0.028, -0.2, 0, Math.PI * 2)
                            ctx.fillStyle = "#87b77c"; ctx.fill(); ctx.strokeStyle = "#496b50"; ctx.stroke()
                        }
                    }

                    Image {
                        id: livingInkBase
                        anchors.fill: parent
                        z: 1
                        source: "../../assets/maps/reedfall-living-ink-base.png"
                        fillMode: Image.Stretch
                        smooth: true
                        mipmap: true
                    }

                    Canvas {
                        id: routeCanvas
                        anchors.fill: parent
                        z: 2
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)
                            var roads = gameBridge.placeConnections
                            for (var i = 0; i < roads.length; ++i) {
                                var road = roads[i]
                                var points = road.points || []
                                if (points.length < 2) continue
                                ctx.lineCap = "round"; ctx.lineJoin = "round"
                                ctx.strokeStyle = "rgba(246,237,211,0.92)"
                                ctx.lineWidth = road.major ? 5.2 : 4.0
                                ctx.beginPath(); ctx.moveTo(points[0][0] * width, points[0][1] * height)
                                for (var p = 1; p < points.length; ++p) ctx.lineTo(points[p][0] * width, points[p][1] * height)
                                ctx.stroke()
                                ctx.strokeStyle = road.open === false ? "rgba(120,68,58,0.8)" : (road.dangerTier >= 4 ? "rgba(144,73,57,0.82)" : "rgba(122,102,62,0.82)")
                                ctx.lineWidth = road.major ? 1.8 : 1.25
                                if (ctx.setLineDash) ctx.setLineDash(road.major ? [9, 4] : [4, 5])
                                ctx.beginPath(); ctx.moveTo(points[0][0] * width, points[0][1] * height)
                                for (var q = 1; q < points.length; ++q) ctx.lineTo(points[q][0] * width, points[q][1] * height)
                                ctx.stroke()
                            }
                            if (ctx.setLineDash) ctx.setLineDash([])
                        }
                    }

                    Canvas {
                        id: fogCanvas
                        anchors.fill: parent
                        z: 5
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)
                            var fogs = gameBridge.mapFog || []
                            for (var i = 0; i < fogs.length; ++i) {
                                var fog = fogs[i]
                                var radius = fog.radius * Math.max(width, height)
                                var g = ctx.createRadialGradient(fog.x * width, fog.y * height, radius * 0.18, fog.x * width, fog.y * height, radius)
                                g.addColorStop(0, "rgba(235,226,207,0.98)")
                                g.addColorStop(0.55, "rgba(232,224,207,0.88)")
                                g.addColorStop(1, "rgba(238,231,216,0.0)")
                                ctx.fillStyle = g
                                ctx.fillRect(fog.x * width - radius, fog.y * height - radius, radius * 2, radius * 2)
                            }
                        }
                    }

                    Rectangle {
                        z: 4
                        anchors.left: parent.left; anchors.top: parent.top
                        anchors.margins: 12
                        width: mapTitle.implicitWidth + 26; height: 48; radius: 3
                        color: "#f3ead5df"; border.color: "#9b896b"
                        Column {
                            id: mapTitle; anchors.centerIn: parent; spacing: 1
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: gameBridge.language === "ru" ? "ТРОСТНИКОВАЯ КОТЛОВИНА" : "REEDFALL BASIN"; color: "#3a473d"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1.1 }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: gameBridge.places.length + " / 7 " + (gameBridge.language === "ru" ? "мест известно" : "places known"); color: "#736b57"; font.pixelSize: 8 }
                        }
                    }

                    Connections {
                        target: gameBridge
                        function onStateChanged() { mapCanvas.requestPaint(); routeCanvas.requestPaint(); fogCanvas.requestPaint() }
                    }

                    Repeater {
                        model: gameBridge.regions
                        delegate: Text {
                            required property var modelData
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height + 30
                            z: 3
                            text: modelData.name.toUpperCase()
                            color: "#315c49"
                            opacity: 0.34
                            font.pixelSize: 13
                            font.bold: true
                            font.letterSpacing: 1.8
                        }
                    }

                    Repeater {
                        model: gameBridge.places
                        delegate: MapPlaceMarker {
                            required property var modelData
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height - height / 2
                            z: selected ? 12 : 8
                            kind: modelData.kind
                            label: modelData.name
                            selected: modelData.selected
                            locked: modelData.locked
                            playerHere: modelData.playerHere
                            questTarget: modelData.questTarget
                            danger: modelData.danger
                            onClicked: gameBridge.selectPlace(modelData.id)
                        }
                    }

                    Repeater {
                        model: gameBridge.worldEntities
                        delegate: Item {
                            required property var modelData
                            visible: modelData.player === true || modelData.tracked === true
                            width: modelData.player ? 38 : 28
                            height: modelData.player ? 52 : 40
                            x: modelData.x * mapArea.width - width / 2
                            y: modelData.y * mapArea.height - height / 2
                            z: 18
                            // Python advances NPC coordinates in small real-time
                            // steps; this short blend only hides refresh cadence.
                            Behavior on x { NumberAnimation { duration: 220; easing.type: Easing.Linear } }
                            Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.Linear } }
                            CultivatorAvatar {
                                anchors.fill: parent
                                compact: true
                                player: modelData.player === true
                                tracked: modelData.tracked === true
                                accent: modelData.player ? "#d59b25" : "#bd4960"
                                robeColor: "#31465d"
                                showSword: modelData.path === "Sword"
                                activity: modelData.activity || "travel"
                            }
                        }
                    }

                    Rectangle {
                        anchors.left: parent.left
                        anchors.bottom: parent.bottom
                        anchors.margins: 10
                        width: legend.implicitWidth + 22
                        height: 28
                        radius: 7
                        color: "#eaf4dfdd"
                        border.color: "#739082"
                        Row {
                            id: legend
                            anchors.centerIn: parent
                            spacing: 12
                            Text { text: "▣ City"; color: "#33584e"; font.pixelSize: 8 }
                            Text { text: "⌂ Settlement"; color: "#476545"; font.pixelSize: 8 }
                            Text { text: "△ Sect"; color: "#684f7d"; font.pixelSize: 8 }
                            Text { text: "▲ Danger"; color: "#8e392f"; font.pixelSize: 8 }
                        }
                    }
                }
            }
        }

        GlassPanel {
            Layout.preferredWidth: 340
            Layout.minimumWidth: 310
            Layout.fillHeight: true

            Flickable {
                anchors.fill: parent
                anchors.margins: 14
                contentWidth: width
                contentHeight: placeInfo.implicitHeight + 30
                clip: true
                ScrollBar.vertical: ScrollBar { }

                ColumnLayout {
                    id: placeInfo
                    width: parent.width - 8
                    spacing: 10

                    Text {
                        text: gameBridge.selectedPlace.name || "Select a place"
                        color: root.placeColor(gameBridge.selectedPlace.kindKey)
                        font.pixelSize: 18
                        font.weight: Font.DemiBold
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        text: gameBridge.selectedPlace.kind
                              ? gameBridge.selectedPlace.kind + " · " + gameBridge.selectedPlace.region
                              : "Cities, sects and dangerous places live inside the regions."
                        color: "#8493ad"
                        font.pixelSize: 10
                    }
                    Text {
                        text: gameBridge.selectedPlace.description || ""
                        color: "#b6c1d3"
                        font.pixelSize: 9
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Rectangle {
                        visible: gameBridge.regionalClimax.status === "available"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 190
                        radius: 8
                        color: "#2a251d"
                        border.color: "#a0783e"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 10; spacing: 6
                            Text { text: "ТРОСТНИКОВЫЙ РАЗЛОМ ГОТОВ К РЕШЕНИЮ"; color: "#e3bd72"; font.pixelSize: 10; font.bold: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                            Text { text: "Выберите политического владельца результата и действие своей основной техники."; color: "#b8aa91"; font.pixelSize: 8; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                            DarkComboBox { id: climaxSolution; Layout.fillWidth: true; model: gameBridge.regionalClimax.solutions || []; textRole: "name"; valueRole: "id" }
                            DarkComboBox {
                                id: climaxMethodAction; Layout.fillWidth: true; textRole: "name"; valueRole: "id"
                                model: [
                                    {id: "redirect", name: "Перенаправить пять стихий"},
                                    {id: "timed_release", name: "Высвободить на переходе Инь-Ян"},
                                    {id: "body_anchor", name: "Удержать разлом закалённым телом"}
                                ]
                            }
                            Button {
                                Layout.fillWidth: true; text: "ИЗМЕНИТЬ ПРОВИНЦИЮ"
                                onClicked: gameBridge.resolveRegionalClimax(climaxSolution.currentValue || "", climaxMethodAction.currentValue || "")
                            }
                        }
                    }

                    Rectangle {
                        visible: gameBridge.selectedPlace.locked === true
                        Layout.fillWidth: true
                        Layout.preferredHeight: 46
                        radius: 8
                        color: "#322631"
                        border.color: "#76596e"
                        Text { anchors.centerIn: parent; width: parent.width - 18; text: "Gate closed · " + gameBridge.selectedPlace.lockReason; color: "#d2a8bb"; font.pixelSize: 9; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter }
                    }

                    GridLayout {
                        visible: !!gameBridge.selectedPlace.id
                        columns: 2
                        Layout.fillWidth: true
                        Text { text: gameBridge.t("world.danger", "Danger"); color: "#7787a2"; font.pixelSize: 9 }
                        Text { text: gameBridge.selectedPlace.danger || 0; color: (gameBridge.selectedPlace.danger || 0) >= 7 ? "#dc7b76" : "#dce5f2"; font.bold: true }
                        Text { text: gameBridge.t("world.services", "Services"); color: "#7787a2"; font.pixelSize: 9 }
                        Text { text: gameBridge.selectedPlace.services || "None"; color: "#c1ccdc"; font.pixelSize: 9; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                    }

                    SectionTitle { visible: (gameBridge.selectedPlace.knownThreats || []).length > 0; text: gameBridge.t("world.threats", "Known Local Threats") }
                    Repeater {
                        model: gameBridge.selectedPlace.knownThreats || []
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; Layout.preferredHeight: 48; radius: 7
                            color: "#241d29"; border.color: "#694451"
                            RowLayout {
                                anchors.fill: parent; anchors.margins: 8; spacing: 8
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: 1
                                    Text { text: modelData.name; color: "#e1bdc4"; font.pixelSize: 9; font.bold: true }
                                    Text { text: modelData.tier + " · persistent power " + modelData.budget; color: "#947f91"; font.pixelSize: 8 }
                                }
                                Text { text: "×" + modelData.count; color: "#d77a84"; font.family: "Consolas"; font.pixelSize: 9 }
                            }
                        }
                    }

                    Button {
                        id: travelButton
                        visible: gameBridge.selectedPlace.canTravel === true
                        Layout.fillWidth: true
                        implicitHeight: 40
                        text: gameBridge.t("world.journey", "Begin journey")
                        background: Rectangle { radius: 8; color: travelButton.hovered ? "#397d69" : "#2c6556"; border.color: "#5ea58d" }
                        contentItem: Text { text: travelButton.text; color: "#eff7f3"; font.pixelSize: 10; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        onClicked: gameBridge.travelToPlace(gameBridge.selectedPlace.id)
                    }

                    Rectangle { visible: !!gameBridge.selectedPlace.id; Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#293a57" }

                    SectionTitle { visible: (gameBridge.selectedPlace.resourceSources || []).length > 0; text: "Resource Source" }
                    Repeater {
                        model: gameBridge.selectedPlace.resourceSources || []
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; Layout.preferredHeight: 82; radius: 7
                            color: "#142735"; border.color: modelData.available ? "#3d6c64" : "#4c4652"
                            RowLayout {
                                anchors.fill: parent; anchors.margins: 8; spacing: 8
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: 2
                                    Text { text: modelData.resourceName + "  •  " + modelData.name; color: "#b9dcca"; font.pixelSize: 9; font.bold: true }
                                    Text { text: modelData.description; color: "#7f91a4"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                    Text { text: "Source condition " + modelData.producerCondition + "%" + (modelData.reason ? "  •  " + modelData.reason : ""); color: modelData.available ? "#719789" : "#b47b88"; font.pixelSize: 7 }
                                }
                                Button {
                                    implicitWidth: 70; implicitHeight: 31; text: "Do"
                                    enabled: gameBridge.selectedPlace.playerHere === true && modelData.available === true
                                    onClicked: gameBridge.acquireResourceRoute(gameBridge.selectedPlace.id, modelData.resourceId, modelData.id)
                                }
                            }
                        }
                    }

                    SectionTitle { visible: gameBridge.selectedPlace.hasShop === true; text: gameBridge.t("world.market", "Local Market") }
                    Text {
                        visible: gameBridge.selectedPlace.hasShop === true
                        text: gameBridge.selectedPlace.playerHere ? gameBridge.t("world.purse", "Your purse") + ": " + gameBridge.player.spiritStones : gameBridge.t("world.travel_trade", "Travel here to trade.")
                        color: "#8797b1"
                        font.pixelSize: 9
                    }
                    Repeater {
                        model: gameBridge.selectedPlace.hasShop ? gameBridge.shopStock : []
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredHeight: gameBridge.featureFlags.economy_provenance === true ? 104 : 58
                            radius: 7
                            color: "#111f34"
                            border.color: "#2c405d"
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text { text: modelData.name; color: "#dce5f2"; font.pixelSize: 9; font.bold: true }
                                    Text { text: (modelData.available ? gameBridge.t("world.stock", "Stock") + ": " + modelData.quantity : gameBridge.t("world.out_of_stock", "No free lot")) + "  •  " + modelData.description; color: modelData.available ? "#74849e" : "#c47c89"; font.pixelSize: 8; elide: Text.ElideRight; Layout.fillWidth: true }
                                    Text { visible: gameBridge.featureFlags.economy_provenance === true; text: gameBridge.t("world.origin", "Origin") + ": " + ((modelData.origins || []).join(", ") || "—"); color: "#778aa6"; font.pixelSize: 8; elide: Text.ElideRight; Layout.fillWidth: true }
                                    Text { visible: gameBridge.featureFlags.economy_provenance === true; text: modelData.reasonSummary || ""; color: "#657893"; font.pixelSize: 7; elide: Text.ElideRight; Layout.fillWidth: true }
                                    Text { visible: gameBridge.featureFlags.economy_provenance === true; text: gameBridge.t("world.routes", "Routes") + ": " + (modelData.routeSummary || "—"); color: "#8e9976"; font.pixelSize: 7; elide: Text.ElideRight; Layout.fillWidth: true }
                                }
                                Button {
                                    id: buyButton
                                    implicitWidth: 58
                                    implicitHeight: 30
                                    text: modelData.price + " ◇"
                                    enabled: gameBridge.selectedPlace.playerHere === true && modelData.available === true
                                    onClicked: gameBridge.buyShopItem(gameBridge.selectedPlace.id, modelData.key)
                                }
                            }
                        }
                    }
                    Button {
                        id: sellButton
                        visible: gameBridge.selectedPlace.hasShop === true && gameBridge.selectedPlace.playerHere === true
                        Layout.fillWidth: true
                        implicitHeight: 34
                        text: gameBridge.t("world.sell_junk", "Sell common junk")
                        onClicked: gameBridge.sellCommonJunk(gameBridge.selectedPlace.id)
                    }

                    SectionTitle { visible: gameBridge.selectedPlace.hasQuestBoard === true; text: gameBridge.t("world.board", "Quest Board") }
                    Rectangle {
                        visible: gameBridge.selectedPlace.hasQuestBoard === true && !!gameBridge.selectedPlace.quest.id
                        Layout.fillWidth: true
                        Layout.preferredHeight: 104
                        radius: 8
                        color: "#1d2638"
                        border.color: "#766545"
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 9
                            spacing: 4
                            Text { text: gameBridge.selectedPlace.quest.name || "Commission"; color: "#e1c47b"; font.pixelSize: 10; font.bold: true }
                            Text { text: gameBridge.selectedPlace.quest.description || ""; color: "#aeb9cb"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.fillHeight: true }
                            Button {
                                id: acceptButton
                                Layout.alignment: Qt.AlignRight
                                implicitWidth: 84
                                implicitHeight: 28
                                text: gameBridge.t("world.accept", "Accept")
                                enabled: gameBridge.selectedPlace.playerHere === true
                                onClicked: gameBridge.acceptQuest(gameBridge.selectedPlace.quest.id)
                            }
                        }
                    }

                    SectionTitle { visible: gameBridge.activeQuests.length > 0; text: gameBridge.t("world.active_tasks", "Active Tasks") }
                    Repeater {
                        model: gameBridge.activeQuests
                        delegate: Rectangle {
                            required property var modelData
                            property var taskData: modelData
                            Layout.fillWidth: true
                            Layout.preferredHeight: taskData.state === "decision" ? 178 : 94
                            radius: 8
                            color: modelData.state === "return" ? "#183328" : "#151f32"
                            border.color: modelData.state === "return" ? "#4f8b70" : "#2c3d57"
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 8
                                Text { text: taskData.name; color: "#d8e2ef"; font.pixelSize: 9; font.bold: true }
                                Text { text: taskData.description; color: "#8392a9"; font.pixelSize: 8; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.fillHeight: true }
                                RowLayout {
                                    visible: taskData.state === "decision"
                                    Layout.fillWidth: true
                                    Repeater {
                                        model: taskData.approaches || []
                                        delegate: Button {
                                            required property var modelData
                                            Layout.fillWidth: true; implicitHeight: 48
                                            text: modelData.name
                                            ToolTip.visible: hovered
                                            ToolTip.text: modelData.description
                                            onClicked: gameBridge.resolveQuest(taskData.id, modelData.id)
                                        }
                                    }
                                }
                                Button {
                                    visible: taskData.state === "return" && taskData.giver_place_id === gameBridge.selectedPlace.id && gameBridge.selectedPlace.playerHere === true
                                    Layout.alignment: Qt.AlignRight
                                    implicitWidth: 92
                                    implicitHeight: 26
                                    text: gameBridge.t("world.claim", "Claim reward")
                                    onClicked: gameBridge.claimQuest(taskData.id)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
