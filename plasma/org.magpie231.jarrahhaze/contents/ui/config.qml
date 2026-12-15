import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// The time-of-day scrubber (CONTRACT.md 5.3.1): hold CUES() at any local solar hour, or follow
// the clock at 33.5 S, 115.6 E.
Kirigami.FormLayout {
    property double cfg_TimeOverride: -1
    property double cfg_TimeOverrideDefault: -1

    QQC2.CheckBox {
        id: live
        Kirigami.FormData.label: "Time of day:"
        text: "Follow local solar time (33.5° S, 115.6° E)"
        checked: cfg_TimeOverride < 0
        onToggled: cfg_TimeOverride = checked ? -1 : scrub.value
    }
    RowLayout {
        enabled: !live.checked
        QQC2.Slider {
            id: scrub
            Layout.preferredWidth: Kirigami.Units.gridUnit * 18
            from: 0; to: 23.99; stepSize: 0.05
            value: cfg_TimeOverride >= 0 ? cfg_TimeOverride : 12
            onMoved: cfg_TimeOverride = value
        }
        QQC2.Label {
            text: Math.floor(scrub.value).toString().padStart(2, "0") + ":" + Math.floor(scrub.value % 1 * 60).toString().padStart(2, "0")
        }
    }
}
