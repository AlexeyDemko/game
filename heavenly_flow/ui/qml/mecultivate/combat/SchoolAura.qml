import QtQuick

// Постоянный тихий силуэт направления. Он не изображает конкретный приём:
// тело опирается на землю, Ци обращается вокруг корпуса, кровь поднимается.
// Все слои — cached SVG/geometry; собственного таймера и Canvas здесь нет.
Item {
    id: aura
    objectName: "schoolAura"

    property string school: "body"
    property real phase: 0
    property bool performing: false
    property bool down: false
    property bool darkScene: false
    readonly property real pulse: 0.96 + Math.sin(phase / 390) * 0.04
    readonly property real energy: performing ? 1.0 : 0.72
    readonly property string motif: school === "qi" ? "orbit"
                                    : (school === "blood" ? "flow" : "ground")
    readonly property string artRoot: "../../../assets/mecultivate/combat/vfx/shapes/"

    visible: !down
    opacity: down ? 0 : 1

    Item {
        id: bodyGround
        objectName: "bodyAuraGround"
        visible: aura.school === "body"
        anchors.fill: parent

        Image {
            width: parent.width * 0.92; height: parent.height * 0.30
            x: (parent.width - width) / 2; y: parent.height * 0.73
            source: aura.artRoot + "warm_halo.svg"
            opacity: 0.25 * aura.energy
        }
        Rectangle {
            width: parent.width * 0.80 * aura.pulse; height: parent.height * 0.11
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.84
            radius: height / 2; color: "transparent"
            border.width: Math.max(1, parent.width * 0.006)
            border.color: aura.darkScene ? "#eacb87" : "#8d642e"
            opacity: 0.60 * aura.energy
        }
        Rectangle {
            width: parent.width * 0.56; height: parent.height * 0.055
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.875
            radius: height / 2; color: "#b37a31"
            opacity: 0.24 * aura.energy
        }
        Repeater {
            model: 5
            Rectangle {
                required property int index
                width: aura.width * (0.035 + (index % 2) * 0.012)
                height: width * 0.48
                x: aura.width * (0.29 + index * 0.105)
                y: aura.height * (0.845 - (aura.performing ? Math.abs(Math.sin(aura.phase / 180 + index)) * 0.035 : 0))
                rotation: -18 + index * 9
                radius: 1; color: index % 2 ? "#d3a052" : "#76512a"
                opacity: (0.40 + (index % 2) * 0.15) * aura.energy
            }
        }
    }

    Item {
        id: qiOrbit
        objectName: "qiAuraOrbit"
        visible: aura.school === "qi"
        anchors.fill: parent

        Image {
            width: parent.width * 0.88; height: width
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.17
            source: aura.artRoot + "halo.svg"
            opacity: 0.17 * aura.energy
            scale: aura.pulse
        }
        Rectangle {
            width: parent.width * 0.56; height: parent.height * 0.73
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.16
            radius: width / 2; color: "transparent"; rotation: 17
            border.width: Math.max(1, parent.width * 0.007)
            border.color: aura.darkScene ? "#8ee1d3" : "#237d75"
            opacity: 0.49 * aura.energy
        }
        Rectangle {
            width: parent.width * 0.39; height: parent.height * 0.64
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.21
            radius: width / 2; color: "transparent"; rotation: -19
            border.width: Math.max(1, parent.width * 0.005)
            border.color: aura.darkScene ? "#a8eee2" : "#3b968c"
            opacity: 0.30 * aura.energy
        }
        Repeater {
            model: 4
            Image {
                required property int index
                readonly property real angle: aura.phase / 620 + index * Math.PI / 2
                width: Math.max(5, aura.width * 0.045); height: width
                x: aura.width / 2 + Math.cos(angle) * aura.width * 0.29 - width / 2
                y: aura.height * 0.51 + Math.sin(angle) * aura.height * 0.31 - height / 2
                source: aura.artRoot + "halo.svg"
                opacity: (0.48 + (index % 2) * 0.18) * aura.energy
            }
        }
    }

    Item {
        id: bloodFlow
        objectName: "bloodAuraFlow"
        visible: aura.school === "blood"
        anchors.fill: parent

        Image {
            width: parent.width * 0.84; height: width
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.24
            source: aura.artRoot + "blood_halo.svg"
            opacity: 0.28 * aura.energy
            scale: aura.pulse
        }
        Rectangle {
            width: parent.width * 0.66 * aura.pulse; height: parent.height * 0.105
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.85
            radius: height / 2; color: "transparent"
            border.width: Math.max(1, parent.width * 0.006)
            border.color: aura.darkScene ? "#e08383" : "#7d2931"
            opacity: 0.62 * aura.energy
        }
        Repeater {
            model: 2
            Image {
                required property int index
                width: aura.width * 0.78; height: aura.height * 0.25
                x: aura.width * (index === 0 ? -0.08 : 0.30)
                y: aura.height * (0.43 + Math.sin(aura.phase / 320 + index * 2) * 0.035)
                rotation: index === 0 ? -67 : -113
                mirror: index === 1
                source: aura.artRoot + "blood_ribbon.svg"
                opacity: (index === 0 ? 0.62 : 0.46) * aura.energy
            }
        }
        Repeater {
            model: 3
            Image {
                required property int index
                width: Math.max(6, aura.width * (0.035 + index * 0.008)); height: width
                x: aura.width * (0.37 + index * 0.13)
                y: aura.height * (0.70 - ((aura.phase / 800 + index / 3) % 1) * 0.40)
                source: aura.artRoot + "blood_halo.svg"
                opacity: Math.sin(((aura.phase / 800 + index / 3) % 1) * Math.PI) * 0.68 * aura.energy
            }
        }
    }
}
