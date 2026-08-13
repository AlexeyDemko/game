import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        GlassPanel {
            Layout.fillWidth: true
            Layout.preferredHeight: 82

            ColumnLayout {
                anchors.fill: parent
                anchors.leftMargin: 16
                anchors.rightMargin: 16
                anchors.topMargin: 10
                anchors.bottomMargin: 9
                spacing: 3

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16
                    Text { text: "Inventory"; color: "#eef2fa"; font.pixelSize: 18; font.bold: true }
                    Text { text: (gameBridge.inventorySummary.slots || 0) + " / " + (gameBridge.inventorySummary.maxSlots || 100) + " slots"; color: "#6bdcb1"; font.pixelSize: 11; font.bold: true }
                    Text { text: (gameBridge.inventorySummary.items || 0) + " total items"; color: "#8795ae"; font.pixelSize: 10 }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: "Heavenly Debt " + (gameBridge.inventorySummary.pity || 0) + "  •  next pressure " + (gameBridge.inventorySummary.nextPityMilestone || 10)
                        color: "#b9a0e7"; font.pixelSize: 10; font.bold: true
                        ToolTip.visible: debtMouse.containsMouse
                        ToolTip.text: gameBridge.inventorySummary.debtDescription || ""
                        MouseArea { id: debtMouse; anchors.fill: parent; hoverEnabled: true }
                    }
                    Text { text: gameBridge.inventorySummary.eyeReady ? "OMEN READY" : "Heavenly Eye dormant"; color: gameBridge.inventorySummary.eyeReady ? "#efc562" : "#66748e"; font.pixelSize: 10; font.bold: true }
                }
                Text {
                    Layout.fillWidth: true
                    text: "Heavenly Debt is the Eye's pity: missed exceptional omens build pressure toward a better future omen; realm rarity gates still apply."
                    color: "#6f7f9b"; font.pixelSize: 8; elide: Text.ElideRight
                }
            }
        }

        // Category filters are deliberately visible instead of hidden in a
        // combo box: inventory browsing is a primary activity.
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 36
            spacing: 7

            Repeater {
                model: gameBridge.inventoryCategories
                delegate: Button {
                    required property string modelData
                    text: modelData
                    checkable: true
                    checked: gameBridge.inventoryCategory === modelData
                    implicitHeight: 32
                    Layout.preferredWidth: Math.max(82, implicitContentWidth + 26)
                    background: Rectangle {
                        radius: 8
                        color: parent.checked ? "#2a496f" : (parent.hovered ? "#1a2d49" : "#121f36")
                        border.color: parent.checked ? "#5d7cae" : "#2a3d5e"
                    }
                    contentItem: Text {
                        text: parent.text
                        color: parent.checked ? "#edf4ff" : "#7e8fa9"
                        font.pixelSize: 10
                        font.weight: parent.checked ? Font.DemiBold : Font.Normal
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: gameBridge.setInventoryCategory(modelData)
                }
            }

            Item { Layout.fillWidth: true }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 10

            GlassPanel {
                Layout.preferredWidth: Math.min(470, root.width * 0.38)
                Layout.minimumWidth: 350
                Layout.fillHeight: true

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: gameBridge.inventoryCategory; color: "#dbe3f1"; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                        Text { text: gameBridge.inventoryItems.length + " stacks"; color: "#647590"; font.pixelSize: 9 }
                    }

                    ListView {
                        id: inventoryList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 5
                        model: gameBridge.inventoryItems
                        ScrollBar.vertical: ScrollBar { }

                        delegate: Rectangle {
                            required property var modelData
                            width: inventoryList.width
                            height: 60
                            radius: 9
                            color: mouse.containsMouse ? "#203653" : "#111f37"
                            border.color: gameBridge.selectedItem.name === modelData.name ? modelData.color : "#273b5c"
                            border.width: gameBridge.selectedItem.name === modelData.name ? 2 : 1

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 9
                                Rectangle { width: 4; Layout.fillHeight: true; radius: 2; color: modelData.color }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text { text: modelData.name; color: modelData.color; font.pixelSize: 11; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                                    Text { text: modelData.type + "  •  " + modelData.rarity + "  •  x" + modelData.quantity; color: "#71809e"; font.pixelSize: 9 }
                                }
                            }

                            MouseArea {
                                id: mouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: gameBridge.selectItem(modelData.name)
                            }
                        }

                        Text {
                            anchors.centerIn: parent
                            visible: inventoryList.count === 0
                            text: "No items in this category."
                            color: "#657590"
                            font.pixelSize: 11
                        }
                    }
                }
            }

            GlassPanel {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Flickable {
                    id: detailFlick
                    anchors.fill: parent
                    anchors.margins: 18
                    clip: true
                    contentWidth: width
                    contentHeight: detailContent.implicitHeight
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { }

                    ColumnLayout {
                        id: detailContent
                        width: detailFlick.width - 8
                        spacing: 10

                        Text {
                            text: gameBridge.selectedItem.name || "Select an item"
                            color: gameBridge.selectedItem.color || "#dce4f2"
                            font.pixelSize: 21
                            font.weight: Font.DemiBold
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                        }

                        Text {
                            text: gameBridge.selectedItem.name ? ((gameBridge.selectedItem.category || "") + "  •  " + (gameBridge.selectedItem.type || "") + "  •  " + (gameBridge.selectedItem.rarity || "") + "  •  Stage " + (gameBridge.selectedItem.stageRequirement || 1)) : "Select a treasure to inspect its effects, origin, and ownership history."
                            color: "#8090ab"
                            font.pixelSize: 10
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                        }

                        Rectangle { Layout.fillWidth: true; height: 1; color: "#2b3c5e" }

                        SectionTitle { visible: !!gameBridge.selectedItem.name; text: "Main Effect" }
                        Text { visible: !!gameBridge.selectedItem.name; text: gameBridge.selectedItem.effect || "None"; color: "#65d9ae"; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                        SectionTitle { visible: !!gameBridge.selectedItem.name; text: "Secondary Effects" }
                        Text { visible: !!gameBridge.selectedItem.name; text: gameBridge.selectedItem.secondary || "None"; color: "#aeb8cc"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                        SectionTitle { visible: !!gameBridge.selectedItem.name; text: "Origin" }
                        Text { visible: !!gameBridge.selectedItem.name; text: gameBridge.selectedItem.origin || "Unknown"; color: "#9ba7bd"; font.pixelSize: 10; font.italic: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: !!gameBridge.selectedItem.name; text: gameBridge.selectedItem.description || ""; color: "#707f9b"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                        SectionTitle { visible: !!gameBridge.selectedItem.name; text: "Treasure Lineage" }
                        Rectangle {
                            visible: !!gameBridge.selectedItem.name
                            Layout.fillWidth: true
                            Layout.preferredHeight: Math.max(88, lineageText.implicitHeight + 20)
                            radius: 9
                            color: "#0e192d"
                            border.color: "#263a59"
                            Text {
                                id: lineageText
                                anchors.fill: parent
                                anchors.margins: 10
                                text: gameBridge.selectedItem.history || "No recorded history yet."
                                color: "#8290aa"
                                font.family: "Consolas"
                                font.pixelSize: 9
                                wrapMode: Text.WordWrap
                            }
                        }

                        Item { Layout.preferredHeight: 8 }

                        RowLayout {
                            visible: !!gameBridge.selectedItem.name
                            Layout.fillWidth: true
                            spacing: 9

                            Button {
                                visible: gameBridge.selectedItem.usable === true
                                text: gameBridge.selectedItem.type === "Technique" ? "Study Manual" : "Use Item"
                                Layout.fillWidth: true
                                implicitHeight: 40
                                background: Rectangle { radius: 9; color: parent.hovered ? "#378b72" : "#2d735f" }
                                contentItem: Text { text: parent.text; color: "white"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.bold: true; font.pixelSize: 10 }
                                onClicked: gameBridge.useItem(gameBridge.selectedItem.name)
                            }

                            Button {
                                visible: gameBridge.selectedItem.equippable === true
                                text: "Equip"
                                Layout.fillWidth: true
                                implicitHeight: 40
                                background: Rectangle { radius: 9; color: parent.hovered ? "#4b5f8d" : "#3c4e77" }
                                contentItem: Text { text: parent.text; color: "white"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font.bold: true; font.pixelSize: 10 }
                                onClicked: gameBridge.equipItem(gameBridge.selectedItem.name)
                            }
                        }

                        Text {
                            visible: !!gameBridge.selectedItem.name && !gameBridge.selectedItem.usable && !gameBridge.selectedItem.equippable
                            text: "Passive treasure, material, currency, or an item awaiting another system."
                            color: "#667590"
                            font.pixelSize: 9
                        }
                    }
                }
            }
        }
    }
}
