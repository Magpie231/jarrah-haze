import QtQuick

// Real-time 2D Eulerian Navier-Stokes solver, one tick per step():
//
//   velocity (+ heat)   advect (MacCormack: fluid_advect_velocity -> fluid_correct_velocity)
//                       -> vorticity (fluid_curl) -> forces (fluid_force: confinement, buoyancy,
//                          beak jet, speaker impulses, curl noise, breeze, window coupling)
//                       -> divergence -> N Jacobi pressure iterations -> projection (fluid_project)
//   density (2 layers)  advect through the new velocity (MacCormack) + emitters + sinks (fluid_density)
//
// Grid and iteration count come from fluid_calibration.json (480x270, RGBA16F). The open KWin
// windows are rasterised into the obstacle texture below: r = solid, g, b = the window's own
// velocity, so every pass sees them as solid no-slip bodies and a dragged one stirs a wake.
//
// The three state textures (velocity, pressure, density) are recursive ShaderEffectSources:
// inside its own update each still shows the previous tick, the "ping" of the ping-pong. They
// are live: false and updated by scheduleUpdate(), so a tick happens exactly when step() is
// called and never otherwise: no step(), no GPU work at all (fullscreen power save).
// Do not turn `projected` or the last Jacobi pass into layers: the feedback wiring depends on
// the state sources owning them.
Item {
    id: fluid

    property url textures
    property var fluidCue                   // cue.fluid
    property var calibration                // meta.fluid
    property var windows: []                // [{x, y, w, h, vx, vy}] on DP-1, uv and uv / s
    property real aspect: 16 / 9
    property real time: 0
    property real dt: 1 / 120
    property int tick: 0
    readonly property int gw: calibration.grid[0]
    readonly property int gh: calibration.grid[1]
    readonly property int jacobiIterations: calibration.jacobi_iters
    readonly property bool ready: curlNoise.done
    readonly property var velocity: sVelocity
    readonly property var density: sDensity
    readonly property var forced: forces
    readonly property var obstacle: obstacleMap

    width: gw; height: gh
    visible: false

    function step(seconds) {
        dt = seconds
        tick += 1
        sVelocity.scheduleUpdate(); sPressure.scheduleUpdate(); sDensity.scheduleUpdate()
    }
    function restart() { tick = 0 }

    readonly property var c: fluidCue
    readonly property vector4d grid: Qt.vector4d(1 / gw, 1 / gh, gw / gh, dt)
    // the first two ticks write rest: a fresh state texture has undefined contents
    readonly property vector4d stepInfo: Qt.vector4d(tick, time, tick <= 2 ? 1 : 0, 0)

    ShaderEffectSource {
        id: curlNoise
        property bool done: img.status === Image.Ready || img.status === Image.Error
        width: 1; height: 1; visible: false
        wrapMode: ShaderEffectSource.Repeat
        live: false
        textureSize: Qt.size(Math.max(1, img.implicitWidth), Math.max(1, img.implicitHeight))
        sourceItem: Image { id: img; visible: false; source: fluid.textures + "curl_noise.png"; onStatusChanged: curlNoise.scheduleUpdate() }
        onTextureSizeChanged: scheduleUpdate()
    }

    // ---- the windows, one grid cell per texel
    Item {
        id: obstacleMap
        width: fluid.gw; height: fluid.gh
        visible: false
        layer.enabled: true
        layer.smooth: false
        Rectangle { anchors.fill: parent; color: Qt.rgba(0, 0.5, 0.5, 1) }
        Repeater {
            model: fluid.windows
            Rectangle {
                required property var modelData
                antialiasing: false
                x: Math.round(modelData.x * fluid.gw); y: Math.round(modelData.y * fluid.gh)
                width: Math.round(modelData.w * fluid.gw); height: Math.round(modelData.h * fluid.gh)
                // velocity in canvas heights / s, +-4 full scale
                color: Qt.rgba(1, 0.5 + Math.max(-0.5, Math.min(0.5, modelData.vx * fluid.aspect / 8)),
                               0.5 + Math.max(-0.5, Math.min(0.5, modelData.vy / 8)), 1)
            }
        }
    }

    component Pass: ShaderEffect {
        width: fluid.gw; height: fluid.gh
        visible: false
        blending: false
        property vector4d uGrid: fluid.grid
        property vector4d uStep: fluid.stepInfo
    }
    component Stage: Pass {
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
    }
    component State: ShaderEffectSource {
        width: fluid.gw; height: fluid.gh
        visible: false
        live: false
        recursive: true
        hideSource: true
        smooth: true
        format: ShaderEffectSource.RGBA16F
        textureSize: Qt.size(fluid.gw, fluid.gh)
    }

    // ---- velocity
    Stage { id: vHat; property var uVel: sVelocity; fragmentShader: "shaders/fluid_advect_velocity.frag.qsb" }
    Stage { id: vAdvected; property var uField: sVelocity; property var uHat: vHat; fragmentShader: "shaders/fluid_correct_velocity.frag.qsb" }
    Stage { id: curl; property var uVel: vAdvected; fragmentShader: "shaders/fluid_curl.frag.qsb" }
    Stage {
        id: forces
        property var uVel: vAdvected
        property var uCurl: curl
        property var uObstacle: obstacleMap
        property var uCurlNoise: curlNoise
        property vector4d uPhysics: Qt.vector4d(fluid.c.buoyancy, fluid.c.vorticity, fluid.c.cooling, fluid.c.drag)
        property vector4d uLimits: Qt.vector4d(fluid.c.speedLimit, fluid.c.curlForce, fluid.c.breeze, fluid.c.windowDrag)
        property vector4d uBeak: Qt.vector4d(fluid.c.beak[0], fluid.c.beak[1], fluid.c.beak[2], fluid.c.beak[3])
        property vector4d uBeakJet: Qt.vector4d(fluid.c.beakJet[0], fluid.c.beakJet[1], fluid.c.beakJet[2], 0)
        property vector4d uEmber: Qt.vector4d(fluid.c.ember[0], fluid.c.ember[1], fluid.c.ember[2], fluid.c.ember[3])
        property vector4d uSpkL: Qt.vector4d(fluid.c.spkL[0], fluid.c.spkL[1], fluid.c.spkL[2], fluid.c.spkL[3])
        property vector4d uSpkLDir: Qt.vector4d(fluid.c.spkLDir[0], fluid.c.spkLDir[1], 0, 0)
        property vector4d uSpkR: Qt.vector4d(fluid.c.spkR[0], fluid.c.spkR[1], fluid.c.spkR[2], fluid.c.spkR[3])
        property vector4d uSpkRDir: Qt.vector4d(fluid.c.spkRDir[0], fluid.c.spkRDir[1], 0, 0)
        property vector4d uNoise: Qt.vector4d(fluid.c.noiseScroll[0], fluid.c.noiseScroll[1], fluid.c.noiseScale, fluid.c.breezePhase)
        fragmentShader: "shaders/fluid_force.frag.qsb"
    }
    Stage { id: divergence; property var uVel: forces; fragmentShader: "shaders/fluid_divergence.frag.qsb" }

    // ---- pressure: Chebyshev-weighted Jacobi, the first sweep warm-started from the previous tick
    readonly property real spectralRadius: 0.97       // measured best on this stencil; 0.996 is unstable
    readonly property var omega: {
        const rho2 = spectralRadius * spectralRadius, w = [1, 1 / (1 - rho2 / 2)]
        while (w.length < jacobiIterations)
            w.push(1 / (1 - rho2 * w[w.length - 1] / 4))
        return w
    }
    component Jacobi: Pass {
        property int k: 0
        property var uPressure                      // p_(k-1)
        property var uBefore                        // p_(k-2)
        property var uDivergence: divergence
        property var uObstacle: obstacleMap
        property vector4d uOmega: Qt.vector4d(fluid.omega[k], 0, 0, 0)
        fragmentShader: "shaders/fluid_jacobi.frag.qsb"
    }
    Repeater {
        id: relax
        model: fluid.jacobiIterations - 1
        Jacobi {
            required property int index
            k: index
            layer.enabled: true
            layer.format: ShaderEffectSource.RGBA16F
            uPressure: index === 0 ? sPressure : relax.itemAt(index - 1)
            uBefore: index < 2 ? sPressure : relax.itemAt(index - 2)
        }
    }
    Jacobi {
        id: pressureLast
        readonly property bool wired: relax.count === fluid.jacobiIterations - 1
        k: fluid.jacobiIterations - 1
        uPressure: wired ? relax.itemAt(relax.count - 1) : sPressure
        uBefore: wired ? relax.itemAt(relax.count - 2) : sPressure
    }
    State { id: sPressure; sourceItem: pressureLast }

    Pass {
        id: projected
        property var uVel: forces
        property var uPressure: sPressure
        property var uObstacle: obstacleMap
        fragmentShader: "shaders/fluid_project.frag.qsb"
    }
    State { id: sVelocity; sourceItem: projected }

    // ---- density, through the velocity just projected
    Stage { id: dHat; property var uField: sDensity; property var uVel: sVelocity; fragmentShader: "shaders/fluid_advect.frag.qsb" }
    Pass {
        id: densityNew
        property var uField: sDensity
        property var uHat: dHat
        property var uVel: sVelocity
        property var uObstacle: obstacleMap
        property var uCurlNoise: curlNoise
        property vector4d uBeak: Qt.vector4d(fluid.c.beak[0], fluid.c.beak[1], fluid.c.beak[2], fluid.c.beak[4])
        property vector4d uEmber: Qt.vector4d(fluid.c.ember[0], fluid.c.ember[1], fluid.c.ember[2], fluid.c.ember[4])
        property vector4d uSpkL: Qt.vector4d(fluid.c.spkL[0], fluid.c.spkL[1], fluid.c.spkL[2], fluid.c.spkL[4])
        property vector4d uSpkR: Qt.vector4d(fluid.c.spkR[0], fluid.c.spkR[1], fluid.c.spkR[2], fluid.c.spkR[4])
        property vector4d uHaze: Qt.vector4d(fluid.c.haze[0], fluid.c.haze[1], fluid.c.haze[2], fluid.c.haze[3])
        property vector4d uFade: Qt.vector4d(fluid.c.coolFade, fluid.c.warmFade, fluid.c.topSink, 0)
        fragmentShader: "shaders/fluid_density.frag.qsb"
    }
    State { id: sDensity; sourceItem: densityNew }
}
