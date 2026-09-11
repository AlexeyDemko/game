import QtQuick
import QtQuick.Controls

// Stable keys keep delegates and scroll alive across simulation snapshots.
Item {
    id: root
    property var rows: []
    property var action: ({})
    property string selectedId: ""
    signal chosen(string activityId)
    signal picked(string activityId)
    function row(key) {
        for (var i = 0; i < rows.length; ++i)
            if (rows[i].id === key) return rows[i];
        return {};
    }
    function syncKeys() {
        var keys = rows.map(function(r) { return r.id; });
        for (var i = identities.count - 1; i >= 0; --i)
            if (keys.indexOf(identities.get(i).key) < 0) identities.remove(i);
        for (var j = 0; j < keys.length; ++j) {
            if (j < identities.count && identities.get(j).key === keys[j]) continue;
            var found = -1;
            for (var k = j; k < identities.count; ++k)
                if (identities.get(k).key === keys[j]) { found = k; break; }
            if (found >= 0) identities.move(found, j, 1);
            else identities.insert(j, {key: keys[j]});
        }
    }
    onRowsChanged: syncKeys()
    Component.onCompleted: syncKeys()
    ListModel { id: identities }
    ListView {
        id: list
        objectName: "activityListScroll"
        anchors.fill: parent; model: identities; spacing: 10; clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        delegate: ActivityCard {
            required property string key
            objectName: "activityCard_" + key
            width: list.width - 16
            activity: root.row(key)
            selected: root.selectedId === key
            running: root.action.type === "activity" && root.action.id === key
            progress: running ? root.action.progress || 0 : 0
            phaseKey: running ? root.action.phaseKey || "" : ""
            paused: root.action.paused === true
            onChosen: function(id) { root.chosen(id); }
            onPicked: function(id) { root.picked(id); }
        }
    }
}
