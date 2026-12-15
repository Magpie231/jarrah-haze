import QtQuick
import org.kde.plasma.workspace.dbus as DBus

// The two live inputs, CONTRACT.md 5.3.2 and 5.3.4. QML has no sockets, so each daemon mirrors
// its NDJSON line as a D-Bus signal carrying the same string; both arrive on the GUI thread's
// event loop and are parsed there. Nothing here waits on anything: the render thread never
// touches IPC, and a daemon that is absent or has gone quiet simply reads as "no windows" /
// "silence".
Item {
    id: feed
    property bool hidden: false             // this screen's wallpaper is not being shown

    property var windows: []                // open DP-1 windows, top of the stack first
    property bool fullscreen: false         // a fullscreen window covers DP-1
    property var fft: silence
    readonly property var silence: ({ playing: false, bands: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                                      sub_bass: 0, nod_env: 0, high_sparkle: 0 })
    property real windowsSeen: 0            // Date.now() of each feed's latest frame
    property real audioSeen: 0

    DBus.SignalWatcher {
        service: "org.magpie231.JarrahHaze.KWin"
        path: "/org/magpie231/JarrahHaze/KWin"
        iface: "org.magpie231.JarrahHaze.KWin"
        function dbusFrame(payload) {
            let f
            try { f = JSON.parse(payload) } catch (e) { return }
            if (!f || !Array.isArray(f.windows))
                return
            const full = f.windows.some(w => w.fullscreen)
            feed.windowsSeen = Date.now()
            if (full !== feed.fullscreen)
                feed.fullscreen = full
            if (!full && !feed.hidden)      // while paused, touch nothing: a changed property is a repaint
                feed.windows = f.windows
        }
    }
    DBus.SignalWatcher {
        service: "org.magpie231.JarrahHaze.Audio"
        path: "/org/magpie231/JarrahHaze/Audio"
        iface: "org.magpie231.JarrahHaze.Audio"
        function dbusFrame(payload) {
            if (feed.hidden || feed.fullscreen)
                return
            let f
            try { f = JSON.parse(payload) } catch (e) { return }
            if (!f || !Array.isArray(f.bands) || f.bands.length !== 16)
                return
            feed.audioSeen = Date.now()
            feed.fft = f
        }
    }

    // Watchdog. The relay sends a keepalive every 2 s and the audio daemon twice a second, so
    // silence for longer means the process is gone: drop its last frame rather than hold a
    // stale window, a stale fullscreen pause or a stuck bass level.
    Timer {
        interval: 1000; repeat: true; running: true
        onTriggered: {
            const now = Date.now()
            if (now - feed.windowsSeen > 6000 && (feed.windows.length > 0 || feed.fullscreen)) {
                feed.fullscreen = false
                feed.windows = []
            }
            if (now - feed.audioSeen > 1500 && feed.fft !== feed.silence)
                feed.fft = feed.silence
        }
    }
}
