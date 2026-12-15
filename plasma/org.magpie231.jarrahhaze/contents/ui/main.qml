import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
import "cues.js" as Cues

// org.magpie231.jarrahhaze
//
// One wallpaper plugin on every screen. The 4K compositor and the fluid solver (Hero.qml, the
// only file that creates Fluid.qml or a layer) sit behind a Loader that is active only on the
// 3840-wide display; the other two load Side.qml, a single pass, redrawn four times a second.
// (CONTRACT.md names the side outputs by connector; on this machine the connectors are the
// other way round, so the choice is made by size and orientation, never by name.)
//
// Everything on screen is CUES(timeOfDay, t, fft) (cues.js), the same function the headless
// harness calls. It is evaluated once per displayed frame, from the FrameAnimation below, which
// is also the only thing that steps the solver. While a fullscreen window covers DP-1, or the
// wallpaper is hidden, the animation does not run: no uniform changes, so the scene graph has
// nothing to redraw and the solver does not advance.
WallpaperItem {
    id: root

    readonly property url textures: Qt.resolvedUrl("build/")
    readonly property bool hero: Screen.width >= 3840
    readonly property real heroDirection: {         // which way the hero display lies from here
        for (const s of Qt.application.screens)
            if (s.width >= 3840)
                return s.virtualX < Screen.virtualX ? -1 : 1
        return 1
    }
    // Settings > Wallpaper: a fixed solar hour for looking at a time of day; -1 follows the clock
    readonly property real timeOverride: root.configuration.TimeOverride !== undefined ? root.configuration.TimeOverride : -1

    Feed {
        id: feed
        hidden: !root.visible || !(root.Window.window && root.Window.window.visible)
                || Qt.application.state === Qt.ApplicationSuspended
    }
    readonly property bool paused: feed.hidden || feed.fullscreen

    function evaluate() {
        const ms = Date.now()
        const tod = root.timeOverride >= 0 ? root.timeOverride % 24 : Cues.solarHourNow(ms)
        return Cues.at(tod, (ms / 1000) % 86400, feed.fft)
    }
    property var cue: evaluate()
    property real ditherFrame: 0

    function advance(dt) {
        root.cue = evaluate()
        root.ditherFrame = (root.ditherFrame + 0.6180339887) % 1
        if (view.item)
            view.item.tick(dt)                      // one solver tick per displayed frame
    }
    FrameAnimation {
        running: root.hero && !root.paused
        onTriggered: root.advance(Math.min(1 / 30, Math.max(1 / 480, frameTime)))
    }
    Timer {
        interval: 250; repeat: true
        running: !root.hero && !feed.hidden
        onTriggered: root.advance(0.25)
    }
    onTimeOverrideChanged: root.cue = evaluate()

    Rectangle { anchors.fill: parent; color: "#0b0908" }
    Loader {
        id: view
        anchors.fill: parent
        // setSource: the texture directory and a cue are there before the first binding runs
        Component.onCompleted: setSource(root.hero ? "Hero.qml" : "Side.qml", { textures: root.textures, cue: root.cue })
        onLoaded: {
            item.cue = Qt.binding(() => root.cue)
            item.ditherFrame = Qt.binding(() => root.ditherFrame)
            if (root.hero)
                item.windows = Qt.binding(() => feed.windows)
            else
                item.heroDirection = Qt.binding(() => root.heroDirection)
        }
    }
}
