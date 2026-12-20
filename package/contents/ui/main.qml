import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasma5support as PlasmaSupport
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.kde.plasma.components 3.0 as PlasmaComponents3
import "../code/timeUtils.js" as TimeUtils
import "../code/usage.js" as Usage


PlasmoidItem {
    id: root

    Kirigami.Theme.inherit: true
    Kirigami.Theme.colorSet: Kirigami.Theme.Window

    toolTipMainText: i18n("Codex Usage")
    toolTipSubText: {
        const lines = []
        if (session) lines.push(i18n("5 hours: %1% used, %2% left", session.percent, session.remaining))
        if (weekly) lines.push(i18n("Weekly: %1% used, %2% left", weekly.percent, weekly.remaining))
        return lines.length ? lines.join("\n") : statusText
    }

    readonly property bool inPanel: Plasmoid.formFactor === PlasmaCore.Types.Horizontal
                                    || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    preferredRepresentation: inPanel ? compactRepresentation : fullRepresentation
    Layout.minimumWidth: inPanel ? Kirigami.Units.gridUnit * 2 : 380
    Layout.minimumHeight: inPanel ? Kirigami.Units.gridUnit : 220
    Layout.preferredWidth: inPanel ? Kirigami.Units.gridUnit * 3 : 480
    Layout.preferredHeight: inPanel ? Kirigami.Units.gridUnit * 2 : 300
    implicitWidth: Layout.preferredWidth
    implicitHeight: Layout.preferredHeight

    // Replace both readings together so a partial response clears obsolete data.
    property var usage: ({})
    readonly property var session: plasmoid.configuration.showRing5h ? usage.session || null : null
    readonly property var weekly: plasmoid.configuration.showRing7d ? usage.weekly || null : null
    readonly property var compactLimit: session || weekly
    readonly property string statusText: {
        switch (usage.error) {
            case undefined: return i18n("Loading…")
            case "": return compactLimit ? "" : i18n("No visible limits")
            case "no_data": return i18n("No usage data")
            case "missing_cli": return i18n("Codex CLI was not found in PATH")
            case "auth": return i18n("Sign in with ChatGPT using codex login")
            case "network": return i18n("Could not connect to Codex. Check your connection.")
            case "parse error": return i18n("Could not read Codex usage")
            case "http_429": return i18n("Rate limited — retry in %1 min", root._rateLimitRetry)
            default: return i18n("Could not load Codex usage")
        }
    }

    readonly property int kTickInterval:  60000   // 1 min

    property int  _pollInterval: TimeUtils.nextPollInterval(0, "")
    property int  _tick: 0               // cycles 0–1439, triggers time-label re-eval each minute
    property bool _fetching: false       // guard against concurrent fetches
    property double _retryAt: 0
    readonly property int _rateLimitRetry: {
        root._tick
        return TimeUtils.retryMinutes(root._retryAt, Date.now())
    }

    readonly property var usageColorThresholds: ({
        green: 0.7,
        yellow: 0.75,
        orange: 0.9
    })

    ThemeAdapter {
        id: themeAdapter
    }

    function colorFor(pct) {
        const thresholds = usageColorThresholds
        if (pct < thresholds.green) return themeAdapter.green
        if (pct < thresholds.yellow) return themeAdapter.yellow
        if (pct < thresholds.orange) return themeAdapter.orange
        return themeAdapter.red
    }

    function computeResetIn5h() {
        root._tick  // read to establish reactive dependency; re-evaluates each minute
        const locale = Qt.locale()
        return plasmoid.configuration.session5hResetMode === "exactTime"
            ? TimeUtils.formatResetTime(root.session.resetsAt, locale)
            : TimeUtils.formatTimeLeft(root.session.resetsAt)
    }

    function computeResetIn7d() {
        root._tick  // read to establish reactive dependency; re-evaluates each minute
        const locale = Qt.locale()
        return plasmoid.configuration.session1wResetMode === "timeLeft"
            ? TimeUtils.formatTimeLeftWeekly(root.weekly.resetsAt)
            : TimeUtils.formatResetDate(root.weekly.resetsAt, locale)
    }

    // ── DataSource — runs Python script via shell ─────────────────────────────
    PlasmaSupport.DataSource {
        id: ds
        engine: "executable"
        connectedSources: []

        onNewData: function(source, data) {
            const out = (data["stdout"] || "").trim()
            disconnectSource(source)
            root._fetching = false
            try {
                root.usage = Usage.parseUsage(JSON.parse(out))
            } catch (e) {
                root.usage = { error: "parse error" }
            }
            root._pollInterval = TimeUtils.nextPollInterval(root._pollInterval, root.usage.error)
            root._retryAt = root.usage.error === "http_429" ? Date.now() + root._pollInterval : 0
            pollTimer.restart()
        }
    }

    function doFetch() {
        if (root._fetching) return
        root._fetching = true
        const script = decodeURIComponent(Qt.resolvedUrl("../code/fetch_usage.py").toString().replace(/^file:\/\//, ""))
        // Shell-safe: wrap in single quotes and escape any embedded single quotes.
        const escaped = script.replace(/'/g, "'\\''")
        ds.connectSource("python3 '" + escaped + "'")
    }

    // ── Timers ───────────────────────────────────────────────────────────────
    Timer {
        id: pollTimer
        interval: root._pollInterval
        repeat:   true
        running:  true
        onTriggered: doFetch()
    }

    Timer {
        interval: root.kTickInterval
        repeat:   true
        running:  true
        onTriggered: {
            root._tick = (root._tick + 1) % 1440
        }
    }

    Component.onCompleted: doFetch()

    // ── Full representation ──────────────────────────────────────────────────
    fullRepresentation: Item {
        id: card
        Layout.minimumWidth: 380
        Layout.minimumHeight: 220
        Layout.preferredWidth: 480
        Layout.preferredHeight: 300

        ColumnLayout {
            anchors.fill: parent
            anchors.topMargin:    Kirigami.Units.smallSpacing
            anchors.leftMargin:   Kirigami.Units.gridUnit
            anchors.rightMargin:  Kirigami.Units.gridUnit
            anchors.bottomMargin: Kirigami.Units.gridUnit
            spacing: Kirigami.Units.smallSpacing

            // ── Header ───────────────────────────────────────────────────────
            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Rectangle {
                    color: root.compactLimit ? themeAdapter.green : themeAdapter.subText
                    Behavior on color { ColorAnimation { duration: 600 } }
                    width: Kirigami.Units.smallSpacing; height: Kirigami.Units.smallSpacing; radius: width / 2
                }

                PlasmaComponents3.Label {
                    color: themeAdapter.text
                    font.pixelSize: Kirigami.Theme.defaultFont.pixelSize
                    font.weight: Font.Medium
                    font.family: themeAdapter.monoFamily
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: i18n("Codex Usage")
                }

                PlasmaComponents3.ToolButton {
                    icon.name: "view-refresh"
                    enabled: !root._fetching
                    onClicked: doFetch()
                }
            }

            // ── Rings row ────────────────────────────────────────────────────
            RowLayout {
                Layout.fillWidth:  true
                Layout.fillHeight: true
                spacing: Kirigami.Units.gridUnit

                visible: root.compactLimit !== null

                RingGauge {
                    visible: root.session !== null
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    label: i18n("5 hours")
                    percent: root.session ? root.session.percent : 0
                    value: root.session ? root.session.value : 0
                    resetIn: root.session ? root.computeResetIn5h() : ""
                    accent: root.colorFor(value)
                    ringBg: themeAdapter.ring
                    subColor: themeAdapter.subText
                    textColor: themeAdapter.text
                }

                Rectangle {
                    color: themeAdapter.separator
                    Layout.fillHeight: true
                    width: 1
                    visible: root.session !== null && root.weekly !== null
                }

                RingGauge {
                    visible: root.weekly !== null
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    label: i18n("Weekly")
                    percent: root.weekly ? root.weekly.percent : 0
                    value: root.weekly ? root.weekly.value : 0
                    resetIn: root.weekly ? root.computeResetIn7d() : ""
                    accent: root.colorFor(value)
                    ringBg: themeAdapter.ring
                    subColor: themeAdapter.subText
                    textColor: themeAdapter.text
                }
            }

            PlasmaComponents3.Label {
                color: root.usage.error ? themeAdapter.error : themeAdapter.subText
                font.family: themeAdapter.monoFamily
                Layout.fillWidth: true
                Layout.fillHeight: true
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: root.statusText
                visible: text !== ""
                wrapMode: Text.Wrap
            }
        }
    }

    // ── Compact representation (panel icon) ──────────────────────────────────
    compactRepresentation: Item {
        MouseArea {
            anchors.fill: parent
            onClicked: root.expanded = !root.expanded
        }
        PlasmaComponents3.Label {
            anchors.centerIn: parent
            color: root.compactLimit ? root.colorFor(root.compactLimit.value) : themeAdapter.subText
            font.pixelSize: Kirigami.Theme.smallFont.pixelSize
            font.weight: Font.Bold
            font.family: themeAdapter.monoFamily
            text: root.compactLimit ? root.compactLimit.percent + "%" : (root.usage.error ? "!" : "…")
        }
    }
}
