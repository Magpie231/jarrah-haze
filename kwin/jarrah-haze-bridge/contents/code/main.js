"use strict";
// jarrah-haze bridge (KWin 6, Wayland) — CONTRACT.md 5.3.2.
//
// Only the compositor knows where the windows are. KWin scripts have D-Bus but no sockets, so
// each frame goes to the relay (kwin/jarrah-haze-kwin-relay) as one JSON string over
// org.magpie231.JarrahHaze.KWin.Push; the relay serves it as NDJSON on
// $XDG_RUNTIME_DIR/jarrah-haze-kwin.sock and mirrors it to the wallpaper.
//
// Cadence: event-driven. Anything that changes the picture (move, resize, open, close,
// minimise, raise, activate, fullscreen, desktop or output change) schedules a frame; frames are
// throttled to 60 Hz, which is also the rate during an interactive drag, where each frame
// carries the window's smoothed velocity. When the motion stops the velocities ease to exactly
// zero over a few frames and then nothing more is sent, apart from a keepalive every 2 s.

const SERVICE = "org.magpie231.JarrahHaze.KWin";
const PATH = "/org/magpie231/JarrahHaze/KWin";
const HERO = "DP-1";
const MAX_WINDOWS = 16;
const FRAME_MS = 16;            // 60 Hz
const KEEPALIVE_MS = 2000;
const V_MAX = 4.0;              // uv / s

const motion = new Map();       // window -> { x, y, t, vx, vy } in output-normalised units
let lastSent = 0;
let pending = false;

function hero() {
    const screens = workspace.screens;
    for (let i = 0; i < screens.length; ++i) {
        if (screens[i].name === HERO) {
            return screens[i];
        }
    }
    return null;
}
function round4(v) { return Math.round(v * 10000) / 10000; }
function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

function shown(w, out) {
    if (!w || w.deleted || w.minimized || !(w.normalWindow || w.dialog || w.utility)) {
        return false;
    }
    // layer-shell clients report themselves as normal windows: the wisp overlay (which would
    // otherwise be one window covering everything) and anything else on the OSD / overlay layers
    if (w.resourceClass === "jarrah-haze-wisp-overlay" || w.layer >= 8) {
        return false;
    }
    if (!(w.onAllDesktops || w.desktops.indexOf(workspace.currentDesktop) !== -1)) {
        return false;
    }
    const g = w.frameGeometry, o = out.geometry;
    return g.x < o.x + o.width && g.x + g.width > o.x && g.y < o.y + o.height && g.y + g.height > o.y;
}

function frame() {
    const out = hero();
    const windows = [];
    let moving = false;
    if (out) {
        const o = out.geometry, now = Date.now();
        const order = workspace.stackingOrder;              // bottom to top
        for (let i = order.length - 1; i >= 0 && windows.length < MAX_WINDOWS; --i) {
            const w = order[i];
            if (!shown(w, out)) {
                continue;
            }
            const g = w.frameGeometry, c = w.clientGeometry;
            // the part of the window that is on the output, normalised to it
            const x0 = clamp((g.x - o.x) / o.width, 0, 1), y0 = clamp((g.y - o.y) / o.height, 0, 1);
            const x1 = clamp((g.x + g.width - o.x) / o.width, 0, 1), y1 = clamp((g.y + g.height - o.y) / o.height, 0, 1);
            // velocity of the frame's origin, low-passed over ~60 ms
            const px = (g.x - o.x) / o.width, py = (g.y - o.y) / o.height;
            let m = motion.get(w);
            if (!m) {
                m = { x: px, y: py, t: now, vx: 0, vy: 0 };
                motion.set(w, m);
            }
            const dt = (now - m.t) / 1000;
            if (dt >= FRAME_MS / 1000 * 0.9) {
                const moved = px !== m.x || py !== m.y;
                if (moved && dt < 0.25) {
                    const k = Math.min(1, dt / 0.06);
                    m.vx += ((px - m.x) / dt - m.vx) * k;
                    m.vy += ((py - m.y) / dt - m.vy) * k;
                } else {                                    // at rest (or the first step after a rest): ease out
                    m.vx *= 0.55;
                    m.vy *= 0.55;
                }
                if (Math.abs(m.vx) < 0.002) { m.vx = 0; }
                if (Math.abs(m.vy) < 0.002) { m.vy = 0; }
                m.x = px; m.y = py; m.t = now;
            }
            if (m.vx !== 0 || m.vy !== 0) {
                moving = true;
            }
            windows.push({
                id: String(w.internalId),
                x: round4(x0), y: round4(y0), w: round4(x1 - x0), h: round4(y1 - y0),
                vx: round4(clamp(m.vx, -V_MAX, V_MAX)), vy: round4(clamp(m.vy, -V_MAX, V_MAX)),
                active: w === workspace.activeWindow,
                minimized: false,
                fullscreen: !!w.fullScreen,
                titlebar_h: round4(clamp((c.y - g.y) / o.height, 0, 1))
            });
        }
    }
    const o = out ? out.geometry : { width: 0, height: 0 };
    callDBus(SERVICE, PATH, SERVICE, "Push", JSON.stringify({
        ts_ms: Date.now(), output: HERO, logical_size: [o.width, o.height], windows: windows
    }));
    lastSent = Date.now();
    return moving;
}

const timer = new QTimer();
timer.singleShot = true;
timer.timeout.connect(() => {
    pending = false;
    if (frame()) {              // something is still moving: keep the 60 Hz cadence until it settles
        schedule();
    }
});
function schedule() {
    if (pending) {
        return;
    }
    pending = true;
    timer.interval = Math.max(1, FRAME_MS - (Date.now() - lastSent));
    timer.start();
}

// connect if this KWin has the signal (names have moved between 6.x releases)
function on(object, name) {
    if (object[name] && object[name].connect) {
        object[name].connect(schedule);
    }
}
function watch(w) {
    ["frameGeometryChanged", "minimizedChanged", "fullScreenChanged", "outputChanged", "desktopsChanged",
     "stackingOrderChanged"].forEach(name => on(w, name));
}
workspace.windowList().forEach(watch);
workspace.windowAdded.connect(w => { watch(w); schedule(); });
workspace.windowRemoved.connect(w => { motion.delete(w); schedule(); });
["windowActivated", "currentDesktopChanged", "screensChanged"].forEach(name => on(workspace, name));

const keepalive = new QTimer();
keepalive.interval = KEEPALIVE_MS;
keepalive.timeout.connect(schedule);
keepalive.start();

schedule();
