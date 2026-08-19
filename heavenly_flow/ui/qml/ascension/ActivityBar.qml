import QtQuick 2.15
import QtQuick.Layouts 1.15

// One activity. The bar must be able to explain itself in three seconds:
// what it is, why it is stopped, and where the missing counter comes from.
Rectangle {
    id: bar

    property string activityIdValue: ""
    property string nameValue: ""
    property string descriptionValue: ""
    property string effectValue: ""
    property string gainValue: ""
    property string unlockValue: ""
    property string statusValue: "available"
    property string blockedValue: ""
    property string sourcesValue: ""
    property string opensValue: ""
    property string priceValue: ""
    property bool activeValue: false
    property real progressValue: 0
    property int levelValue: 0
    property bool masteredValue: false
    // Пояснение к занятию появляется после первого честно отработанного цикла.
    property bool effectVisibleValue: false
    property int cyclesValue: 0
    property real xpValue: 0
    property real secondsValue: 0
    property color accentValue: "#5d8e82"

    readonly property bool unlockedValue: statusValue === "available" || statusValue === "blocked"
    readonly property bool blockedState: statusValue === "blocked"
    readonly property bool rumoredState: statusValue === "rumored"

    signal chosen()

    implicitHeight: details.implicitHeight + 22
    radius: 11
    color: blockedState ? "#e6d3cc" : (activeValue ? "#e0d6bd" : (unlockedValue ? "#e9e1d1" : "#d8d0c1"))
    border.width: activeValue ? 2 : 1
    border.color: blockedState ? "#b4685c" : (activeValue ? accentValue : "#c5b89f")
    opacity: unlockedValue ? 1 : (rumoredState ? .62 : .72)

    Behavior on color { ColorAnimation { duration: 260 } }
    Behavior on border.color { ColorAnimation { duration: 260 } }

    MouseArea {
        anchors.fill: parent
        cursorShape: bar.unlockedValue ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: bar.chosen()
    }

    ColumnLayout {
        id: details
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        anchors.margins: 11
        spacing: 5

        RowLayout {
            Layout.fillWidth: true
            Text {
                text: bar.blockedState ? "!" : (bar.activeValue ? "▶" : (bar.unlockedValue ? "○" : (bar.rumoredState ? "?" : "◇")))
                color: bar.blockedState ? "#a1554a" : (bar.activeValue ? "#3e7265" : "#8d806b")
                font.pixelSize: 10; font.bold: bar.blockedState
            }
            Text {
                text: bar.rumoredState ? "нечто ещё безымянное" : bar.nameValue
                color: bar.unlockedValue ? "#3f4c47" : "#807768"
                font.pixelSize: 11; font.bold: true; font.italic: bar.rumoredState
                Layout.fillWidth: true
            }
            Text { visible: bar.levelValue > 0; text: bar.masteredValue ? "освоено" : ("ур. " + bar.levelValue); color: bar.masteredValue ? "#6d7f5c" : "#7b6e58"; font.pixelSize: 8; font.bold: true }
            Text {
                text: bar.blockedState ? "ОСТАНОВЛЕНО" : (bar.unlockedValue ? bar.secondsValue.toFixed(1) + " с" : "ЗАКРЫТО")
                color: bar.blockedState ? "#a1554a" : (bar.activeValue ? "#3f7467" : "#92846e")
                font.pixelSize: 8; font.bold: true
            }
        }

        Text {
            visible: !bar.unlockedValue || bar.effectVisibleValue || bar.activeValue
            text: bar.unlockedValue ? bar.descriptionValue : (bar.rumoredState ? bar.unlockValue : "Требуется: " + bar.unlockValue)
            color: "#746e61"; font.pixelSize: 8; font.italic: bar.rumoredState
            wrapMode: Text.WordWrap; Layout.fillWidth: true
        }

        // Liquid ink fill instead of a flat rectangle: a soft leading edge and a
        // slight gradient make the same progress read as brushwork.
        Item {
            Layout.fillWidth: true; Layout.preferredHeight: 13
            Rectangle { anchors.fill: parent; radius: 6; color: "#c8bead" }
            Rectangle {
                id: fill
                height: parent.height; radius: 6
                width: parent.width * Math.max(0, Math.min(1, bar.progressValue))
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: bar.blockedState ? "#a86458" : Qt.darker(bar.accentValue, 1.18) }
                    GradientStop { position: 1; color: bar.blockedState ? "#c98274" : bar.accentValue }
                }
                Behavior on width { SmoothedAnimation { velocity: 1200; duration: 180 } }
                Rectangle {
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                    width: 3; height: parent.height; radius: 2
                    color: "#40ffffff"; visible: bar.activeValue && !bar.blockedState
                }
            }
            // A shortage ripple runs once, then the bar simply stays red.
            Rectangle {
                id: ripple
                anchors.left: parent.left; height: parent.height; radius: 6
                width: 0; color: "#66c98274"; opacity: 0
                SequentialAnimation {
                    id: rippleAnimation
                    ParallelAnimation {
                        NumberAnimation { target: ripple; property: "width"; from: 0; to: ripple.parent.width; duration: 1200; easing.type: Easing.OutCubic }
                        SequentialAnimation {
                            NumberAnimation { target: ripple; property: "opacity"; to: .8; duration: 200 }
                            NumberAnimation { target: ripple; property: "opacity"; to: 0; duration: 900 }
                        }
                    }
                }
            }
            Text {
                anchors.centerIn: parent
                text: bar.blockedState ? bar.blockedValue : (bar.activeValue ? "ВЫПОЛНЯЕТСЯ" : (bar.unlockedValue ? "ВЫБРАТЬ" : ""))
                color: "#fffdf5"; style: Text.Outline; styleColor: "#66524736"
                font.pixelSize: bar.blockedState ? 7 : 6; font.bold: true; font.letterSpacing: .8
            }
        }

        Text {
            visible: bar.blockedState && bar.sourcesValue !== ""
            text: bar.sourcesValue; color: "#96594e"; font.pixelSize: 7
            wrapMode: Text.WordWrap; Layout.fillWidth: true
        }

        RowLayout {
            Layout.fillWidth: true
            visible: bar.unlockedValue
            Text { text: bar.gainValue; color: "#517066"; font.pixelSize: 7; font.bold: true; Layout.fillWidth: true }
            Text { visible: bar.effectVisibleValue; text: bar.effectValue; color: "#8a7960"; font.pixelSize: 7; elide: Text.ElideRight; Layout.preferredWidth: Math.min(280, implicitWidth) }
        }

        Text {
            visible: bar.unlockedValue && bar.opensValue !== ""
            text: bar.opensValue; color: "#7d6a8f"; font.pixelSize: 7
            wrapMode: Text.WordWrap; Layout.fillWidth: true
        }

        // Every branch charges for itself somewhere; the bar says where.
        Text {
            visible: bar.unlockedValue && bar.priceValue !== ""
            text: "Цена: " + bar.priceValue; color: "#976a5c"; font.pixelSize: 7
            wrapMode: Text.WordWrap; Layout.fillWidth: true
        }

        Rectangle {
            visible: bar.unlockedValue
            Layout.fillWidth: true; Layout.preferredHeight: 3; radius: 2; color: "#d1c7b5"
            Rectangle { height: parent.height; radius: 2; width: parent.width * Math.max(0, Math.min(1, bar.xpValue)); color: "#b69354" }
        }
    }

    onBlockedStateChanged: if (blockedState) rippleAnimation.restart()
}
