import QtQuick 2.15

// Portrait with two independent ageing mechanisms.
//
// The discrete one swaps the image file when the age stage or realm changes and
// cross-fades over ~2.6 s, slow enough that the player never catches the swap.
// The continuous one (ageTone, 0..1) desaturates, warms and vignettes the frame
// a little more every tick, so the hero is visibly older long before the file
// changes. Art is resolved from a candidate list, so a half-filled asset folder
// degrades to the shipped portraits instead of showing a hole.
Item {
    id: root

    property var candidates: []
    property string assetsRoot: "../../assets/"
    property real ageTone: 0
    property bool monochrome: false
    property int crossfadeMs: 2600

    property int probeIndex: 0
    property string resolvedSource: ""

    function _url(index) {
        if (!candidates || index < 0 || index >= candidates.length) return ""
        return assetsRoot + candidates[index]
    }

    function _restart() {
        probeIndex = 0
        probe.source = _url(0)
    }

    onCandidatesChanged: _restart()
    Component.onCompleted: _restart()

    // Invisible resolver: walks the candidate list until a file actually loads.
    Image {
        id: probe
        visible: false
        asynchronous: true
        cache: true
        sourceSize.width: 640
        sourceSize.height: 640
        onStatusChanged: {
            if (status === Image.Ready) {
                root.resolvedSource = source
            } else if (status === Image.Error) {
                root.probeIndex += 1
                var next = root._url(root.probeIndex)
                if (next !== "") source = next
            }
        }
    }

    onResolvedSourceChanged: {
        if (resolvedSource === "" || front.source == resolvedSource) return
        if (front.source == "") {
            front.source = resolvedSource
            front.opacity = 1
            return
        }
        back.source = front.source
        back.opacity = 1
        front.source = resolvedSource
        front.opacity = 0
        crossfade.restart()
    }

    Image {
        id: back
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        verticalAlignment: Image.AlignTop
        asynchronous: true
        cache: true
        sourceSize.width: 640
        sourceSize.height: 640
        opacity: 0
    }

    Image {
        id: front
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        verticalAlignment: Image.AlignTop
        asynchronous: true
        cache: true
        sourceSize.width: 640
        sourceSize.height: 640
        opacity: 0
        // The breath slows down with age: a young cultivator's portrait drifts
        // wider than an old one's.
        SequentialAnimation on scale {
            loops: Animation.Infinite
            NumberAnimation { from: 1; to: 1 + 0.012 * (1 - root.ageTone * 0.6); duration: 4200 + root.ageTone * 3200; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1; duration: 4200 + root.ageTone * 3200; easing.type: Easing.InOutSine }
        }
    }

    ParallelAnimation {
        id: crossfade
        NumberAnimation { target: front; property: "opacity"; to: 1; duration: root.crossfadeMs; easing.type: Easing.InOutQuad }
        NumberAnimation { target: back; property: "opacity"; to: 0; duration: root.crossfadeMs; easing.type: Easing.InOutQuad }
    }

    // Warm paper tone of old age.
    Rectangle {
        anchors.fill: parent
        color: "#c7a374"
        opacity: 0.13 * root.ageTone
        Behavior on opacity { NumberAnimation { duration: 900 } }
    }

    // Colour draining away — a cheap, stable substitute for a desaturation
    // shader, and it keeps the window free of GraphicalEffects dependencies.
    Rectangle {
        anchors.fill: parent
        color: "#8b877c"
        opacity: (root.monochrome ? 0.52 : 0.20 * root.ageTone)
        Behavior on opacity { NumberAnimation { duration: root.monochrome ? 2600 : 900 } }
    }

    // Vignette: drawn once per tone step, never per frame.
    Canvas {
        id: vignette
        anchors.fill: parent
        opacity: 0.35 + 0.45 * root.ageTone
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            var gradient = ctx.createRadialGradient(width / 2, height * 0.42, Math.min(width, height) * 0.24,
                                                    width / 2, height * 0.42, Math.max(width, height) * 0.78)
            gradient.addColorStop(0, "#00332b24")
            gradient.addColorStop(1, "#88332b24")
            ctx.fillStyle = gradient
            ctx.fillRect(0, 0, width, height)
        }
        Behavior on opacity { NumberAnimation { duration: 900 } }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    // Ink grain: a single static pass whose visibility grows with age.
    Canvas {
        id: grain
        anchors.fill: parent
        opacity: 0.22 * root.ageTone
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.fillStyle = "#4a4238"
            for (var i = 0; i < 260; ++i) {
                var x = Math.random() * width
                var y = Math.random() * height
                ctx.globalAlpha = 0.05 + Math.random() * 0.12
                ctx.fillRect(x, y, 1, 1)
            }
        }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Behavior on opacity { NumberAnimation { duration: 1200 } }
    }
}
