import QtQuick
import QtQuick.Window
import "ui" as Haze
import "ui/cues.js" as Cues

// Offscreen harness for tools/snap-stage.sh: the wallpaper's own Hero.qml / Side.qml and
// CUES(timeOfDay, t, fft), one frame saved as PNG. The fluid starts from rest and is stepped
// snapPrestep ticks of 1/60 s through the cues of the seconds LEADING UP to t (so an exhale that
// began two seconds earlier has two seconds of plume), then the frame at exactly t is taken.
Window {
    id: win
    width: snapWidth; height: snapHeight
    visible: true
    color: "black"

    property real now: snapSide ? snapT : snapT - snapPrestep / 60
    readonly property var cue: Cues.at(snapTod, now, snapFft)
    readonly property url build: Qt.resolvedUrl("ui/build/")

    Loader {
        id: view
        anchors.fill: parent
        sourceComponent: snapDebug !== "" ? debugView : snapSide ? sideView : heroView
    }
    Component { id: heroView; Haze.Hero { textures: win.build; cue: win.cue; windows: snapWindows; bongOn: snapBong } }
    Component { id: sideView; Haze.Side { textures: win.build; cue: win.cue; heroDirection: snapHeroDirection } }
    Component {
        id: debugView
        Item {
            property real ditherFrame: 0
            property bool warming: false
            readonly property bool ready: fluid.ready
            readonly property size renderSize: Qt.size(fluid.gw, fluid.gh)
            function tick(dt) { fluid.step(dt) }
            Haze.Fluid { id: fluid; textures: win.build; fluidCue: win.cue.fluid; calibration: Cues.meta.fluid; windows: snapWindows; time: win.cue.t }
            ShaderEffect {
                anchors.fill: parent
                blending: false
                property var uVel: fluid.velocity
                property var uForced: fluid.forced
                property var uDensity: fluid.density
                property var uObstacle: fluid.obstacle
                property vector4d uGrid: Qt.vector4d(1 / fluid.gw, 1 / fluid.gh, fluid.gw / fluid.gh, fluid.tick)
                property vector4d uScale: Qt.vector4d(120, 1.5, snapDebug === "divergence" ? 1 : 0, 0)
                fragmentShader: "ui/shaders/fluid_debug.frag.qsb"
            }
        }
    }

    // Frames are driven from frameSwapped, not from an animation timer: each swap asks for the
    // next tick. Exactly one solver tick per rendered frame: two ticks before one render would be
    // one solver step with the tick counter two ahead.
    property int ticks: 0
    property int settle: 0
    property bool done: false
    property bool awaiting: false
    function advance() {
        const v = view.item
        if (done || awaiting)
            return
        if (!v || !v.ready) {
            retry.start()
            return
        }
        if (!snapSide && ticks < snapPrestep) {
            v.warming = !snapBench && ticks < snapPrestep - 1     // the 4K passes are not drawn until the last tick
            ticks += 1
            now = snapT - (snapPrestep - ticks) / 60
            v.tick(1 / 60)
            awaiting = true
            win.update()
            return
        }
        if (settle < 4) {                   // nested layers: let each see this frame's inputs
            settle += 1
            v.ditherFrame = settle * 0.6180339887 % 1
            awaiting = true
            win.update()
            return
        }
        done = true
        if (!snapSide)
            console.log("SNAP_BUFFER " + Math.round(v.renderSize.width * Screen.devicePixelRatio) + "x" + Math.round(v.renderSize.height * Screen.devicePixelRatio))
        console.log("SNAP_TICKS " + ticks)
        console.log("SNAP_CUE " + JSON.stringify({ tod: cue.timeOfDay, t: cue.t, elevation: cue.solar.sun_elevation_deg, stars: cue.sky.starVisibility,
            pose: cue.magpie.poseB, poseWeight: cue.magpie.poseWeight, milk: cue.bong.milk, bubbles: cue.bong.bubbles, ember: cue.bong.ember,
            exhale: cue.exhaleImpulse, speakers: cue.speakers.level, wildlife: Object.keys(cue.wildlife).filter(k => cue.wildlife[k].active) }))
        v.grabToImage(result => {
            if (!result.saveToFile(snapOut))
                console.error("snap-stage: could not write " + snapOut)
            Qt.exit(0)
        })
    }
    onFrameSwapped: { awaiting = false; advance() }
    Component.onCompleted: advance()
    Timer { id: retry; interval: 15; onTriggered: { win.advance(); win.requestUpdate() } }
    Timer { interval: snapTimeout; running: true; onTriggered: { console.error("snap-stage: timed out"); Qt.exit(3) } }
}
