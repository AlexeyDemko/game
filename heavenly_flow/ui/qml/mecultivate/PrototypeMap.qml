import QtQuick
import QtQuick.Controls

// The map is the game, not a screen of services: it owns most of the window,
// every click is an order, and nothing here decides where the hero is — the
// simulation does.
Item {
    id: root
    objectName: "mecultivateMap"
    clip: true

    property var view: ({})
    property real hoverX: 0
    property real hoverY: 0
    property real hoverScreenX: 0
    property real hoverScreenY: 0
    property int hoverDays: -1
    property int hoverSupplies: -1
    property real worldScale: 2.05
    property real cameraX: 0.5
    property real cameraY: 0.5
    property bool followHero: true
    property bool routePlanning: false
    property var draftWaypoints: []
    property var draftEstimate: ({ "days": 0, "supplies": 0, "waypoints": 0,
                                   "suppliesEnough": true })

    readonly property var player: root.view.player || ({ "x": 0.5, "y": 0.5 })
    readonly property var destination: root.view.destination || ({ "x": 0.5, "y": 0.5, "set": false })
    readonly property var province: root.view.province || ({})
    readonly property var chunks: root.province.chunks || []
    readonly property var baseMap: root.province.baseMap || ({ "asset": "reedfall-living-ink-base.png" })
    readonly property var illustratedPlaceIds: {
        var result = {};
        var rows = root.view.landmarks || [];
        for (var i = 0; i < rows.length; ++i) {
            if (rows[i].contentKind === "place")
                result[rows[i].contentId] = true;
        }
        return result;
    }
    readonly property real mapAspect: root.baseMap.aspectRatio || (16.0 / 9.0)
    readonly property real worldWidth: Math.max(root.width, root.height * root.mapAspect) * root.worldScale
    readonly property real worldHeight: root.worldWidth / root.mapAspect
    readonly property real worldLeft: root.width * 0.5 - root.cameraX * root.worldWidth
    readonly property real worldTop: root.height * 0.5 - root.cameraY * root.worldHeight

    function clampCamera() {
        var halfX = Math.min(0.5, root.width / root.worldWidth / 2);
        var halfY = Math.min(0.5, root.height / root.worldHeight / 2);
        root.cameraX = Math.max(halfX, Math.min(1.0 - halfX, root.cameraX));
        root.cameraY = Math.max(halfY, Math.min(1.0 - halfY, root.cameraY));
    }

    function centerOnHero() {
        root.cameraX = root.player.x;
        root.cameraY = root.player.y;
        root.clampCamera();
    }

    function screenToWorldX(value) {
        return Math.max(0.0, Math.min(1.0, (value - root.worldLeft) / root.worldWidth));
    }

    function screenToWorldY(value) {
        return Math.max(0.0, Math.min(1.0, (value - root.worldTop) / root.worldHeight));
    }

    function activatePlace(placeId, x, y) {
        if (root.routePlanning) {
            root.addDraftPoint(x, y);
            return;
        }
        root.followHero = true;
        mecultivateBridge.selectPlace(placeId);
        // Щелчок по месту, где герой уже стоит, раньше уходил в приказ идти и
        // отклонялся как «уже здесь» — то есть не делал ничего. Это вход
        // внутрь места, а не приказ до него дойти.
        var here = (root.view.currentPlace || ({})).id || "";
        if (here === placeId) {
            if (root.view.moving) mecultivateBridge.stopTravel();
            root.placeEntered(placeId);
            return;
        }
        mecultivateBridge.setDestination(x, y);
    }

    // Пойти к району слуха. Точки там нет — герой идёт искать в тот угол.
    function activateRumor(x, y) {
        if (root.routePlanning) {
            root.addDraftPoint(x, y);
            return;
        }
        root.followHero = true;
        mecultivateBridge.setDestination(x, y);
    }

    signal placeEntered(string placeId)

    function addDraftPoint(x, y) {
        if (root.draftWaypoints.length >= 4)
            return;
        var next = root.draftWaypoints.slice(0);
        next.push({ "x": Math.max(0, Math.min(1, x)),
                    "y": Math.max(0, Math.min(1, y)) });
        root.draftWaypoints = next;
        root.draftEstimate = mecultivateBridge.estimateRoute(next);
        canvas.requestPaint();
    }

    function cancelDraft() {
        root.routePlanning = false;
        root.draftWaypoints = [];
        root.draftEstimate = ({ "days": 0, "supplies": 0, "waypoints": 0,
                                "suppliesEnough": true });
        canvas.requestPaint();
    }

    function confirmDraft() {
        if (root.draftWaypoints.length === 0)
            return;
        if (mecultivateBridge.setRoute(root.draftWaypoints))
            root.cancelDraft();
    }

    Component.onCompleted: root.centerOnHero()
    onPlayerChanged: {
        if (root.followHero)
            root.centerOnHero();
    }
    function settleCamera() {
        if (root.followHero) root.centerOnHero();
        else root.clampCamera();
    }
    onWorldScaleChanged: Qt.callLater(root.settleCamera)
    onWorldWidthChanged: Qt.callLater(root.settleCamera)
    onWorldHeightChanged: Qt.callLater(root.settleCamera)

    Rectangle {
        anchors.fill: parent
        color: "#d8cfbd"
    }

    Image {
        id: mapImage
        x: root.worldLeft
        y: root.worldTop
        width: root.worldWidth
        height: root.worldHeight
        source: "../../assets/maps/" + (root.baseMap.asset || "reedfall-living-ink-base.png")
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        opacity: 0.96
    }

    Canvas {
        id: canvas
        x: root.worldLeft
        y: root.worldTop
        width: root.worldWidth
        height: root.worldHeight
        renderStrategy: Canvas.Immediate

        onPaint: {
            var ctx = canvas.getContext("2d");
            ctx.reset();

            // The production painting already owns every permanent river and
            // road. Repainting simulation centerlines here created doubled
            // geography and highway-like strokes. Canvas now contains only
            // transient knowledge and travel feedback.

            var trail = root.view.trail || [];
            if (trail.length > 1) {
                ctx.beginPath();
                ctx.moveTo(trail[0].x * canvas.width, trail[0].y * canvas.height);
                for (var t = 1; t < trail.length; ++t)
                    ctx.lineTo(trail[t].x * canvas.width, trail[t].y * canvas.height);
                ctx.lineWidth = 1.5;
                ctx.strokeStyle = "rgba(126, 186, 176, 0.55)";
                ctx.stroke();
            }

            var rumors = root.view.rumors || [];
            for (var m = 0; m < rumors.length; ++m) {
                if (rumors[m].resolved)
                    continue;
                ctx.beginPath();
                ctx.arc(rumors[m].areaX * canvas.width, rumors[m].areaY * canvas.height,
                        rumors[m].areaRadius * canvas.width, 0, Math.PI * 2);
                ctx.lineWidth = 1;
                ctx.setLineDash([6, 8]);
                // Район слуха был почти невидим: игрок не понимал, куда идти.
                ctx.strokeStyle = rumors[m].narrowed ? "rgba(110, 180, 168, 0.95)" : "rgba(196, 160, 78, 0.85)";
                ctx.stroke();
                ctx.setLineDash([]);
                ctx.fillStyle = rumors[m].narrowed ? "rgba(126, 192, 180, 0.14)" : "rgba(226, 198, 132, 0.10)";
                ctx.fill();
            }

            var activeRoute = root.view.routeWaypoints || [];
            if (activeRoute.length > 0) {
                ctx.beginPath();
                ctx.moveTo(root.player.x * canvas.width, root.player.y * canvas.height);
                for (var r = 0; r < activeRoute.length; ++r)
                    ctx.lineTo(activeRoute[r].x * canvas.width,
                               activeRoute[r].y * canvas.height);
                ctx.lineWidth = 1.5;
                ctx.strokeStyle = "rgba(226, 198, 132, 0.75)";
                ctx.stroke();
            }

            if (root.draftWaypoints.length > 0) {
                ctx.beginPath();
                ctx.moveTo(root.player.x * canvas.width, root.player.y * canvas.height);
                for (var d = 0; d < root.draftWaypoints.length; ++d)
                    ctx.lineTo(root.draftWaypoints[d].x * canvas.width,
                               root.draftWaypoints[d].y * canvas.height);
                ctx.setLineDash([]);
                ctx.lineWidth = 4;
                ctx.strokeStyle = root.draftEstimate.suppliesEnough
                                  ? "rgba(48, 79, 73, 0.72)"
                                  : "rgba(135, 69, 61, 0.78)";
                ctx.stroke();
                ctx.setLineDash([8, 7]);
                ctx.lineWidth = 2;
                ctx.strokeStyle = root.draftEstimate.suppliesEnough
                                  ? "rgba(242, 219, 157, 0.95)"
                                  : "rgba(181, 101, 85, 0.95)";
                ctx.stroke();
                ctx.setLineDash([]);
            }
        }

    }

    // Landmarks are small transparent illustrations, not baked into the base
    // painting. The model sends them only after discovery, so an unknown ruin
    // cannot leak through the asset name or a faint silhouette under the fog.
    Repeater {
        model: root.view.landmarks || []
        delegate: Item {
            required property var modelData
            width: modelData.width * root.worldWidth
            height: width
            x: root.worldLeft + modelData.x * root.worldWidth - width / 2
            y: root.worldTop + modelData.y * root.worldHeight - height * modelData.anchorY
            z: 4

            Image {
                anchors.fill: parent
                source: "../../assets/maps/mecultivate/landmarks/" + modelData.asset
                fillMode: Image.PreserveAspectFit
                smooth: true
                mipmap: true
                asynchronous: false
            }

        }
    }

    Canvas {
        id: fogCanvas
        objectName: "mecultivateFogCanvas"
        x: root.worldLeft
        y: root.worldTop
        width: root.worldWidth
        height: root.worldHeight
        renderStrategy: Canvas.Immediate

        onPaint: {
            var ctx = fogCanvas.getContext("2d");
            ctx.reset();
            // Unknown geography stays legible as a cool paper veil. Knowledge
            // is carried mainly by hidden labels/landmarks, not by blacking
            // out the province and punching a hard bright tunnel through it.
            ctx.fillStyle = "rgba(91, 83, 69, 0.12)";
            ctx.fillRect(0, 0, fogCanvas.width, fogCanvas.height);
            ctx.globalCompositeOperation = "destination-out";
            var trail = root.view.trail || [];
            var radius = root.view.visionRadius || 0.03;
            for (var i = 0; i < trail.length; ++i) {
                clearNormalizedCircle(ctx, trail[i].x, trail[i].y, radius);
            }
            clearNormalizedCircle(ctx, root.player.x, root.player.y, radius);
            ctx.globalCompositeOperation = "source-over";
        }

        function clearNormalizedCircle(ctx, x, y, radius) {
            // Geometry rules use normalized coordinates. The hard gameplay
            // radius remains radius; the larger gradient is only a visual
            // feather and grants no knowledge in the simulation.
            ctx.save();
            ctx.translate(x * fogCanvas.width, y * fogCanvas.height);
            ctx.scale(fogCanvas.width, fogCanvas.height);
            var outerRadius = radius * 1.85;
            var gradient = ctx.createRadialGradient(0, 0, radius * 0.55,
                                                    0, 0, outerRadius);
            gradient.addColorStop(0.0, "rgba(0, 0, 0, 0.96)");
            gradient.addColorStop(0.48, "rgba(0, 0, 0, 0.62)");
            gradient.addColorStop(1.0, "rgba(0, 0, 0, 0.0)");
            ctx.fillStyle = gradient;
            ctx.beginPath();
            ctx.arc(0, 0, outerRadius, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();
        }
    }

    Connections {
        target: mecultivateBridge
        function onStateChanged() {
            if (root.followHero)
                root.centerOnHero();
            canvas.requestPaint();
            fogCanvas.requestPaint();
        }
    }

    Repeater {
        model: root.view.zones || []
        delegate: Label {
            x: root.worldLeft + modelData.x * root.worldWidth - width / 2
            y: root.worldTop + modelData.y * root.worldHeight - height / 2
            visible: root.worldScale >= 2.5
            text: modelData.name
            color: "#746b5d"
            font.pixelSize: 12
            font.letterSpacing: 2
        }
    }

    // One screen-sized hit target, anchored to the simulation's place coordinate.
    Repeater {
        model: root.view.places || []
        delegate: Rectangle {
            id: marker
            required property var modelData
            objectName: "placeMarker_" + modelData.id
            x: root.worldLeft + modelData.x * root.worldWidth + 22
            y: root.worldTop + modelData.y * root.worldHeight - height / 2
            width: Math.max(170, placeName.implicitWidth + 66)
            height: 52
            z: 5
            radius: 6
            color: placeArea.pressed ? "#d2dfd2" : placeArea.containsMouse ? "#f4eddb" : "#e9dfc8"
            border.color: (root.view.currentPlace || ({})).id === modelData.id ? "#476e60" : "#978362"
            border.width: 1
            Behavior on color { ColorAnimation { duration: 90 } }
            Rectangle {
                x: -22; y: parent.height / 2; width: 22; height: 1
                color: "#76684f"
            }
            Rectangle {
                x: 8; y: 8; width: 36; height: 36; radius: 18
                color: "#36594d"
                Label {
                    anchors.centerIn: parent
                    text: modelData.placeType === "city" ? "城" : modelData.placeType === "village" ? "村" : "山"
                    font.family: "Microsoft YaHei"; font.pixelSize: 18; color: "#e9d9b7"
                }
            }
            Label {
                id: placeName
                x: 52; anchors.verticalCenter: parent.verticalCenter
                text: modelData.name
                color: "#304f46"; font.pixelSize: 12
            }
            MouseArea {
                id: placeArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                property real pressX: 0
                property real pressY: 0
                property real camX: 0
                property real camY: 0
                property bool moved: false
                onPressed: function(mouse) {
                    var p = mapToItem(root, mouse.x, mouse.y);
                    pressX = p.x; pressY = p.y;
                    camX = root.cameraX; camY = root.cameraY; moved = false;
                }
                onPositionChanged: function(mouse) {
                    if (!pressed) return;
                    var p = mapToItem(root, mouse.x, mouse.y);
                    var dx = p.x - pressX, dy = p.y - pressY;
                    if (Math.abs(dx) + Math.abs(dy) > 8) moved = true;
                    if (moved) {
                        root.followHero = false;
                        root.cameraX = camX - dx / root.worldWidth;
                        root.cameraY = camY - dy / root.worldHeight;
                        root.clampCamera();
                    }
                }
                onReleased: if (!moved) root.activatePlace(modelData.id, modelData.x, modelData.y)
            }
        }
    }

    Repeater {
        model: root.view.clues || []
        delegate: Rectangle {
            x: root.worldLeft + modelData.x * root.worldWidth - 4
            y: root.worldTop + modelData.y * root.worldHeight - 4
            width: 8
            height: 8
            rotation: 45
            color: "#5d8e82"
            opacity: 0.85
        }
    }

    // Слух даёт район, а не точку — это и есть детективная часть. Но район
    // должен быть виден и в него должно быть куда пойти: круг без имени и без
    // способа туда добраться игрок читает как «непонятно куда идти», и он прав.
    Repeater {
        model: root.view.rumors || []
        delegate: Item {
            required property var modelData
            visible: !modelData.resolved
            x: root.worldLeft + modelData.areaX * root.worldWidth
            y: root.worldTop + modelData.areaY * root.worldHeight
            z: 6

            Rectangle {
                anchors.centerIn: parent
                width: 15
                height: 15
                rotation: 45
                color: modelData.narrowed ? "#7ec0b4" : "#e2c684"
                border.color: "#3b4a44"
                border.width: 1
                opacity: rumorTouch.containsMouse ? 1.0 : 0.85
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top
                anchors.topMargin: 12
                text: modelData.title + (modelData.narrowed ? "" : " · примерно")
                color: "#3b4a44"
                font.pixelSize: 10
                style: Text.Outline
                styleColor: "#ede4d0"
            }

            MouseArea {
                id: rumorTouch
                anchors.centerIn: parent
                width: 30
                height: 30
                hoverEnabled: true
                onClicked: root.activateRumor(modelData.areaX, modelData.areaY)
            }
        }
    }

    Rectangle {
        id: destinationMark
        visible: root.destination.set
        width: 14
        height: 14
        radius: 7
        color: "transparent"
        border.color: "#a97b32"
        border.width: 1
        x: root.worldLeft + root.destination.x * root.worldWidth - 7
        y: root.worldTop + root.destination.y * root.worldHeight - 7
        z: 7
    }

    Repeater {
        model: root.draftWaypoints
        delegate: Rectangle {
            required property int index
            required property var modelData
            width: 24
            height: 24
            radius: 12
            x: root.worldLeft + modelData.x * root.worldWidth - width / 2
            y: root.worldTop + modelData.y * root.worldHeight - height / 2
            color: root.draftEstimate.suppliesEnough ? "#e5d4a2" : "#c48775"
            border.color: "#344f49"
            border.width: 2
            z: 9

            Label {
                anchors.centerIn: parent
                text: index + 1
                color: "#30453f"
                font.pixelSize: 11
                font.bold: true
            }
        }
    }

    Item {
        id: hero
        width: 34
        height: 42
        x: root.worldLeft + root.player.x * root.worldWidth - 17
        y: root.worldTop + root.player.y * root.worldHeight - 42
        z: 20

        Rectangle {
            x: -5
            y: -5
            width: 44
            height: 44
            radius: 22
            color: "transparent"
            border.color: "#5d8e82"
            border.width: 1
            opacity: root.view.moving ? 0.55 : 0.2
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 29
            width: 10
            height: 10
            rotation: 45
            color: "#314f49"
            border.color: "#b98a3c"
            border.width: 1
        }

        Rectangle {
            width: 34
            height: 34
            radius: 17
            color: "#f4ead3"
            border.color: "#314f49"
            border.width: 2

            Rectangle {
                anchors.fill: parent
                anchors.margins: 4
                radius: 13
                color: "#314f49"
                border.color: "#b98a3c"
                border.width: 1

                Label {
                    anchors.centerIn: parent
                    text: "人"
                    color: "#f3e5bf"
                    font.pixelSize: 17
                    font.family: "Microsoft YaHei"
                }
            }
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: -14
            width: 28
            height: 13
            radius: 6
            color: "#e8dfcd"
            border.color: "#806032"

            Label {
                anchors.centerIn: parent
                text: "ВЫ"
                color: "#30453f"
                font.pixelSize: 8
                font.bold: true
                font.letterSpacing: 0.8
            }
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        z: 1
        property real pressX: 0
        property real pressY: 0
        property real lastX: 0
        property real lastY: 0
        property bool dragged: false

        onPressed: function(mouse) {
            if (mouse.button === Qt.RightButton) {
                if (root.routePlanning)
                    root.cancelDraft();
                else
                    mecultivateBridge.stopTravel();
                return;
            }
            area.pressX = mouse.x;
            area.pressY = mouse.y;
            area.lastX = mouse.x;
            area.lastY = mouse.y;
            area.dragged = false;
        }

        onReleased: function(mouse) {
            if (mouse.button === Qt.LeftButton && !area.dragged) {
                var targetX = root.screenToWorldX(mouse.x);
                var targetY = root.screenToWorldY(mouse.y);
                if (root.routePlanning) {
                    root.addDraftPoint(root.screenToWorldX(mouse.x),
                                       root.screenToWorldY(mouse.y));
                    return;
                }
                mecultivateBridge.selectPlace("");
                root.followHero = true;
                mecultivateBridge.setDestination(
                    targetX, targetY);
            }
        }

        onPositionChanged: function(mouse) {
            root.hoverScreenX = mouse.x;
            root.hoverScreenY = mouse.y;
            root.hoverX = root.screenToWorldX(mouse.x);
            root.hoverY = root.screenToWorldY(mouse.y);
            if (!(area.pressedButtons & Qt.LeftButton))
                return;
            if (Math.abs(mouse.x - area.pressX) > 6
                    || Math.abs(mouse.y - area.pressY) > 6)
                area.dragged = true;
            if (!area.dragged)
                return;
            root.followHero = false;
            root.cameraX -= (mouse.x - area.lastX) / root.worldWidth;
            root.cameraY -= (mouse.y - area.lastY) / root.worldHeight;
            root.clampCamera();
            area.lastX = mouse.x;
            area.lastY = mouse.y;
        }

        onWheel: function(wheel) {
            var worldX = root.screenToWorldX(wheel.x);
            var worldY = root.screenToWorldY(wheel.y);
            var screenNX = wheel.x / root.width;
            var screenNY = wheel.y / root.height;
            var factor = wheel.angleDelta.y > 0 ? 1.12 : 1.0 / 1.12;
            root.worldScale = Math.max(1.0, Math.min(3.15,
                                                     root.worldScale * factor));
            root.cameraX = worldX - (screenNX - 0.5) * root.width / root.worldWidth;
            root.cameraY = worldY - (screenNY - 0.5) * root.height / root.worldHeight;
            root.followHero = false;
            root.clampCamera();
            wheel.accepted = true;
        }

        onExited: root.hoverDays = -1
    }

    // The price of a route has to be visible before it is paid, otherwise the
    // player learns the cost of time only in hindsight.
    Timer {
        id: hoverTimer
        interval: 140
        repeat: true
        running: area.containsMouse
        onTriggered: {
            root.hoverDays = mecultivateBridge.estimateDays(root.hoverX, root.hoverY);
            root.hoverSupplies = mecultivateBridge.estimateSupplies(root.hoverX, root.hoverY);
        }
    }

    Rectangle {
        id: hoverTip
        visible: !root.routePlanning && root.hoverDays >= 0 && area.containsMouse
        x: Math.min(root.width - width - 8, root.hoverScreenX + 16)
        y: Math.max(8, root.hoverScreenY - height - 12)
        width: hoverLabel.width + 18
        height: hoverLabel.height + 12
        radius: 4
        color: "#f3eee5d3"
        border.color: "#a89065"
        border.width: 1
        z: 30

        Label {
            id: hoverLabel
            anchors.centerIn: parent
            text: "путь ≈ " + root.hoverDays + " д. · " + root.hoverSupplies + " прип."
            color: "#765925"
            font.pixelSize: 12
        }
    }

    Rectangle {
        id: routePlanner
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: 14
        width: root.routePlanning ? 344 : 122
        height: root.routePlanning ? 96 : 40
        radius: 5
        color: "#edeee6d6"
        border.color: root.routePlanning ? "#5d8e82" : "#a89065"
        border.width: 1
        z: 45

        Behavior on width { NumberAnimation { duration: 120 } }
        Behavior on height { NumberAnimation { duration: 120 } }

        Button {
            id: routeModeButton
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.margins: 5
            width: 110
            height: 30
            text: root.routePlanning ? "ОТМЕНА" : "МАРШРУТ"
            onClicked: {
                if (root.routePlanning)
                    root.cancelDraft();
                else {
                    root.routePlanning = true;
                    root.followHero = false;
                }
            }
        }

        Column {
            visible: root.routePlanning
            anchors.left: routeModeButton.right
            anchors.leftMargin: 10
            anchors.right: parent.right
            anchors.rightMargin: 8
            anchors.top: parent.top
            anchors.topMargin: 8
            spacing: 4

            Label {
                width: parent.width
                // Не хватает — так и сказать словами. Цветной шрифт игрок
                // читает как оформление, а не как отказ.
                text: root.draftWaypoints.length === 0
                      ? "Отметьте до четырёх точек"
                      : (root.draftWaypoints.length + " т. · ≈ "
                         + root.draftEstimate.days + " д. · "
                         + root.draftEstimate.supplies + " прип."
                         + (root.draftEstimate.suppliesEnough
                            ? "" : " — столько не унести"))
                color: root.draftEstimate.suppliesEnough ? "#4e544b" : "#9a554b"
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }

            Row {
                spacing: 6

                Button {
                    width: 91
                    height: 30
                    text: "ИДТИ"
                    enabled: root.draftWaypoints.length > 0
                             && root.draftEstimate.suppliesEnough
                    onClicked: root.confirmDraft()
                }

                Button {
                    width: 91
                    height: 30
                    text: "ОЧИСТИТЬ"
                    enabled: root.draftWaypoints.length > 0
                    onClicked: {
                        root.draftWaypoints = [];
                        root.draftEstimate = ({ "days": 0, "supplies": 0,
                                                "waypoints": 0,
                                                "suppliesEnough": true });
                        canvas.requestPaint();
                    }
                }
            }
        }
    }

    // IR4: короткая запись о том, что случилось в дороге или за работой.
    // Одна, немодальная, уходит сама. Всё остальное — на странице занятия.
    QuietEventToast {
        objectName: "quietEventToast"
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 16
        situations: root.view.situations || ({})
    }

    Label {
        visible: !root.routePlanning
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 14
        horizontalAlignment: Text.AlignRight
        text: root.routePlanning
              ? "щелчок — точка · до четырёх точек · подтвердить слева · правый — отмена\n"
              : "щелчок — идти · перетащить — камера · колесо — масштаб · правый — стоп · F11 — окно\n"
              + (((root.province.origin || ({})).name) || "неизвестное рождение")
              + " · исследовано "
              + Math.round((root.view.exploredFraction || 0) * 100) + "%"
        color: "#706756"
        font.pixelSize: 11
        z: 30
    }
}
