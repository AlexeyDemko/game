import QtQuick
import QtQuick.Controls

ComboBox {
    id: control
    property string enabledRole: ""
    implicitHeight: 38

    delegate: ItemDelegate {
        required property var modelData
        required property int index
        width: control.width
        height: 38
        enabled: control.enabledRole === "" ? true : modelData[control.enabledRole] !== false
        highlighted: control.highlightedIndex === index
        contentItem: Text {
            text: control.textRole ? (modelData[control.textRole] || "") : String(modelData)
            color: parent.enabled ? "#dce5f3" : "#667187"
            font.pixelSize: 10
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            color: parent.highlighted ? "#223b5d" : "#101c30"
        }
    }

    indicator: Text {
        x: control.width - width - 12
        y: (control.height - height) / 2
        text: "▾"
        color: "#8fa0bb"
        font.pixelSize: 12
    }

    contentItem: Text {
        leftPadding: 12
        rightPadding: 30
        text: control.displayText
        color: "#e4ebf7"
        font.pixelSize: 10
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 8
        color: control.hovered ? "#172944" : "#101d32"
        border.color: control.activeFocus ? "#6d87b8" : "#314563"
    }

    popup: Popup {
        y: control.height + 3
        width: control.width
        implicitHeight: Math.min(contentItem.implicitHeight + 2, 250)
        padding: 1

        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator { }
        }

        background: Rectangle {
            radius: 8
            color: "#0e192b"
            border.color: "#334966"
        }
    }
}
