import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.plasma.components 3.0 as PlasmaComponents3

ColumnLayout {
    id: page
    spacing: Kirigami.Units.smallSpacing * 2

    property string cfg_session5hResetMode
    property string cfg_session1wResetMode
    property bool   cfg_showRing5h
    property bool   cfg_showRing7d

    RingConfigSection {
        title: i18n("5-hour limit")
        Layout.topMargin: 0
        showEnabled: cfg_showRing5h
        mode: cfg_session5hResetMode
        subHeading: i18n("Show reset as")
        options: [
            { value: "timeLeft",  label: i18n("Remaining time"),   example: i18n("e.g. 1h 23m") },
            { value: "exactTime", label: i18n("Exact reset time"),  example: i18n("e.g. 14:30")  }
        ]
        onShowToggled: (val) => cfg_showRing5h = val
        onModeSelected: (val) => cfg_session5hResetMode = val
    }

    RingConfigSection {
        title: i18n("Weekly limit")
        showEnabled: cfg_showRing7d
        mode: cfg_session1wResetMode
        subHeading: i18n("Show reset as")
        options: [
            { value: "timeLeft",  label: i18n("Remaining time"),   example: i18n("e.g. 3d / 12h 30m") },
            { value: "exactDate", label: i18n("Exact reset date"),  example: i18n("e.g. Apr 15")        }
        ]
        onShowToggled: (val) => cfg_showRing7d = val
        onModeSelected: (val) => cfg_session1wResetMode = val
    }
}
