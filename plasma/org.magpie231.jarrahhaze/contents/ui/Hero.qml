import QtQuick
import "cues.js" as Cues

// The DP-1 compositor: 3840x2160, scene-linear, premultiplied, in one RGBA16F stage.
//
//   Fluid                  480x270 Navier-Stokes solver (Fluid.qml)                 RGBA16F state
//   0  sky_sw_wa           24 h sky wash, Crux + Pointers + the southern field at night
//   1  plate_ink_lit       scarp ridge, jarrah clearing, laterite ground: relit, TAM-hatched,
//                          gobo-dappled, ember-rimmed, ink composited last
//   2  couch_speakers      the couch; cones displaced by speaker_excursion_map (bands 0-2)
//      magpie_morph        optical-flow pose morph + blink
//      plate_ink_lit       the sesh table
//      bong_glass          refracts everything above (the `back` layer); bubbles, milk, HDR ember
//   3  smoke_composite     the solver's smoke as inked gouache
//      plate_ink_lit       foreground gum leaves, swaying
//      sprite              wildlife cameos in their depth slots, only where Astra's strips exist
//   4  final_grade         AgX, paper grain, Ben-Day, blue-noise dither: the only pass drawn
//
// Everything animated arrives through `cue` (Cues.at) and tick(); nothing here keeps time, so
// when the caller stops calling tick() nothing changes and nothing is rendered.
Item {
    id: hero

    property url textures                       // build/ (plasma/tools/pack-assets.py)
    property var cue
    property var windows: []                    // open DP-1 windows from the KWin bridge
    property real ditherFrame: 0
    property bool warming: false                // solver ticks without drawing the 4K passes
    property bool bongOn: true                  // false: the scene without the bong pass (seam check reference)
    readonly property var meta: Cues.meta
    readonly property var table: meta.anchors
    readonly property bool ready: fluid.ready && tamA.done && tamB.done && gobo.done && paper.done && blue.done
                                  && loading === 0
    readonly property size renderSize: Qt.size(stage.width, stage.height)
    readonly property var fluidItem: fluid
    property int loading: 0                     // plate images still decoding

    function tick(dt) { fluid.step(dt) }

    readonly property real aspect: width / Math.max(1, height)
    function v4(a, w) { return Qt.vector4d(a[0], a[1], a[2], w) }
    readonly property vector4d uSunV: v4(cue.key, cue.goboStrength)
    readonly property vector4d uSunColorV: v4(cue.keyColor, cue.tam)
    readonly property vector4d uGroundV: v4(cue.ground, 7.5)
    readonly property vector4d uFogV: v4(cue.fogTint, cue.t % 3600)
    readonly property vector4d uEmberV: Qt.vector4d(table.bong.ember_point_uv[0], table.bong.ember_point_uv[1],
                                                    table.bong.ember_light_radius_u, cue.bong.emberSpill)
    readonly property vector4d uGoboV: Qt.vector4d(cue.goboScroll[0] % 1, cue.goboScroll[1] % 1, 1.15, (cue.t * meta.gobo.fps) % (meta.gobo.cols * meta.gobo.rows))
    readonly property vector4d uGoboAtlasV: Qt.vector4d(meta.gobo.cols, meta.gobo.rows, 0.5 / meta.gobo.cell, 0)

    component Tex: Image {
        property bool done: status === Image.Ready || status === Image.Error
        parent: hero                            // a texture needs a place in the scene, wherever it was declared
        visible: false
        asynchronous: true
        cache: false
        Component.onCompleted: if (!done) hero.loading += 1
        onDoneChanged: if (done) hero.loading -= 1
    }
    component Tile: ShaderEffectSource {        // a seamless texture with repeat addressing
        id: tile
        property alias file: img.source
        property bool done: img.status === Image.Ready || img.status === Image.Error
        width: 1; height: 1; visible: false
        wrapMode: ShaderEffectSource.Repeat
        live: false
        textureSize: Qt.size(Math.max(1, img.implicitWidth), Math.max(1, img.implicitHeight))
        sourceItem: Image { id: img; visible: false; onStatusChanged: tile.scheduleUpdate() }
        onTextureSizeChanged: scheduleUpdate()
    }
    component Opt: Loader { id: opt; property string file; sourceComponent: Tex { source: hero.textures + opt.file } }
    Tile { id: tamA; file: hero.textures + "tam_012.png" }
    Tile { id: tamB; file: hero.textures + "tam_345.png" }
    Tex { id: gobo; source: hero.textures + "gobo.png" }
    Tex { id: skyLut; source: hero.textures + "sky_lut.png" }
    Tile { id: paper; file: hero.textures + "paper.png" }
    Tile { id: blue; file: hero.textures + "blue_noise.png"; smooth: false }

    Fluid {
        id: fluid
        textures: hero.textures
        fluidCue: hero.cue.fluid
        calibration: hero.meta.fluid
        windows: hero.windows
        aspect: hero.aspect
        time: hero.cue.t
    }

    ShaderEffect {                              // see fluid_pump.frag
        width: 1; height: 1
        property var uDensity: fluid.density
        property vector4d uTick: Qt.vector4d(fluid.tick, 0, 0, 0)
        fragmentShader: "shaders/fluid_pump.frag.qsb"
    }

    // one relit plate, covering its crop of the canvas
    component Plate: ShaderEffect {
        id: plate
        property string name
        property real fog: 0                    // aerial perspective, x cue.fog
        property real goboWeight: 0
        property real sway: 0
        readonly property var info: hero.meta.plates[name]
        x: info.crop[0] * hero.width; y: info.crop[1] * hero.height
        width: info.crop[2] * hero.width; height: info.crop[3] * hero.height
        property var uAlbedo: Tex { source: hero.textures + plate.name + "_albedo.png" }
        property var uAux: Tex { source: hero.textures + plate.name + "_aux.png" }
        property var uSd: Tex { source: hero.textures + plate.name + "_sd.png" }
        property var uTamA: tamA
        property var uTamB: tamB
        property var uGoboTex: gobo
        property var uPaper: paper
        property vector4d uRect: Qt.vector4d(info.crop[0], info.crop[1], info.crop[2], info.crop[3])
        property vector4d uSun: hero.uSunV
        property vector4d uSunColor: hero.uSunColorV
        property vector4d uSkyAmbient: hero.v4(hero.cue.fill, Math.min(0.9, fog * hero.cue.fog))
        property vector4d uGround: hero.uGroundV
        property vector4d uFog: hero.uFogV
        property vector4d uEmber: hero.uEmberV
        property vector4d uPlate: Qt.vector4d(goboWeight, sway * hero.cue.sway, hero.cue.breezePhase % 6283.18, hero.aspect)
        property vector4d uGobo: hero.uGoboV
        property vector4d uGoboAtlas: hero.uGoboAtlasV
        fragmentShader: "shaders/plate_ink_lit.frag.qsb"
    }
    // a wildlife cameo: exists only if Astra's strip was packed
    component Cameo: Loader {
        id: cameo
        property string species
        readonly property var strip: hero.meta.wildlife[species]
        readonly property var w: hero.cue.wildlife[species]
        active: strip !== undefined
        sourceComponent: ShaderEffect {
            readonly property real h: cameo.w.h * hero.height
            visible: cameo.w.active
            width: h * cameo.strip.aspect; height: h
            x: cameo.w.x * hero.width - width / 2; y: cameo.w.y * hero.height - height / 2
            property var uStrip: Tex { source: hero.textures + "wildlife_" + cameo.species + ".png" }
            property vector4d uFrame: Qt.vector4d(Math.floor(hero.cue.t * cameo.strip.fps) % cameo.strip.frames, cameo.strip.frames,
                                                  cameo.w.flip ? 1 : 0, cameo.w.light)
            property vector4d uLight: Qt.vector4d(hero.cue.keyColor[0] * 0.5 + hero.cue.fill[0], hero.cue.keyColor[1] * 0.5 + hero.cue.fill[1],
                                                  hero.cue.keyColor[2] * 0.5 + hero.cue.fill[2], 0)
            property vector4d uFog: hero.uFogV
            fragmentShader: "shaders/sprite.frag.qsb"
        }
    }

    // ---- everything behind the bong, as one texture the glass can refract and the stage starts from
    Item {
        id: back
        width: hero.width; height: hero.height
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true

        ShaderEffect {      // 0
            anchors.fill: parent
            blending: false
            readonly property var s: hero.cue.sky
            property var uPaper: paper
            property var uLut: skyLut
            property vector4d uLutInfo: Qt.vector4d((hero.cue.timeOfDay / 24 * 256 % 256 + 0.5) / 257, hero.meta.skyLut.scale, 0, 0)
            property vector4d uZenith: hero.v4(s.zenith, s.starVisibility)
            property vector4d uHorizon: hero.v4(s.horizon, hero.aspect)
            property vector4d uGlow: hero.v4(s.glow, s.glowU)
            property vector4d uDome: Qt.vector4d(s.horizonV, s.altSpan, s.azSpan, s.lst)
            property vector4d uSite: Qt.vector4d(Math.sin(Cues.SITE.lat * Math.PI / 180), Math.cos(Cues.SITE.lat * Math.PI / 180), hero.height, hero.cue.t % 3600)
            function star(i) { return Qt.vector4d(s.stars[i][0], s.stars[i][1], s.stars[i][2], s.stars[i][3]) }
            property vector4d uStar0: star(0)
            property vector4d uStar1: star(1)
            property vector4d uStar2: star(2)
            property vector4d uStar3: star(3)
            property vector4d uStar4: star(4)
            property vector4d uStar5: star(5)
            property vector4d uStar6: star(6)
            fragmentShader: "shaders/sky_sw_wa.frag.qsb"
        }
        Cameo { species: "cockatoo" }
        Plate { name: "bg_scarp_ridge"; fog: 3.2 }                              // 1
        Cameo { species: "sugarglider" }
        Plate { name: "mid_jarrah_clearing"; fog: 1.0; goboWeight: 0.35 }
        Cameo { species: "frogmouth" }
        Cameo { species: "roo" }
        Cameo { species: "fairywren" }
        Plate { name: "ground_laterite_balga"; fog: 0.25; goboWeight: 1.0 }
        Cameo { species: "bobtail" }
        Plate {                                                                 // 2
            name: "couch_speakers"; goboWeight: 0.8
            property var uSpeakers: Tex { source: hero.textures + "speakers.png" }
            property vector4d uExcursion: Qt.vector4d(hero.cue.speakers.left, hero.cue.speakers.right, 0.0045, 0.9)
            fragmentShader: "shaders/couch_speakers.frag.qsb"
        }
        Plate {
            id: magpie
            name: "magpie_idle_slouch"; goboWeight: 0.6
            readonly property var m: hero.cue.magpie
            readonly property var a: hero.table.magpie
            // the three pose plates stay loaded; the cue picks which one B is
            readonly property var poses: ({ magpie_exhale: exhaleA, magpie_rip_inhale: ripA.item, magpie_head_nod_down: nodA.item })
            readonly property var poseAux: ({ magpie_exhale: exhaleX, magpie_rip_inhale: ripX.item, magpie_head_nod_down: nodX.item })
            readonly property var poseFlow: ({ magpie_exhale: exhaleF, magpie_rip_inhale: ripF.item, magpie_head_nod_down: nodF.item })
            function flowFile(pose) { return hero.textures + (hero.meta.flows[pose] ? pose + "_flow.png" : "zero_flow.png") }
            Tex { id: exhaleA; source: hero.textures + "magpie_exhale_albedo.png" }
            Tex { id: exhaleX; source: hero.textures + "magpie_exhale_aux.png" }
            Tex { id: exhaleF; source: magpie.flowFile("magpie_exhale") }
            Opt { id: ripA; active: !!hero.meta.plates.magpie_rip_inhale; file: "magpie_rip_inhale_albedo.png" }
            Opt { id: ripX; active: ripA.active; file: "magpie_rip_inhale_aux.png" }
            Loader { id: ripF; active: ripA.active; sourceComponent: Tex { source: magpie.flowFile("magpie_rip_inhale") } }
            Opt { id: nodA; active: !!hero.meta.plates.magpie_head_nod_down; file: "magpie_head_nod_down_albedo.png" }
            Opt { id: nodX; active: nodA.active; file: "magpie_head_nod_down_aux.png" }
            Loader { id: nodF; active: nodA.active; sourceComponent: Tex { source: magpie.flowFile("magpie_head_nod_down") } }
            Opt { id: blinkA; active: !!hero.meta.plates.magpie_blink; file: "magpie_blink_albedo.png" }
            property var uAlbedoB: poses[m.poseB] || exhaleA
            property var uAuxB: poseAux[m.poseB] || exhaleX
            property var uFlow: poseFlow[m.poseB] || exhaleF
            property var uBlink: blinkA.item || exhaleF
            property vector4d uPose: Qt.vector4d(m.poseWeight, m.nodAngle, blinkA.item ? m.blink : 0,
                                                 hero.meta.flows[m.poseB] ? hero.meta.flows[m.poseB].max_disp_u : 0)
            property vector4d uHead: Qt.vector4d(a.head_pivot_uv[0], a.head_pivot_uv[1], 0.075, m.talonAngle)
            property vector4d uTalon: Qt.vector4d(a.talon_tap_pivot_uv[0], a.talon_tap_pivot_uv[1], 0.035, 0)
            fragmentShader: "shaders/magpie_morph.frag.qsb"
        }
        Plate { name: "sesh_table"; goboWeight: 0.8 }
    }

    Item {
        id: stage
        width: hero.width; height: hero.height
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: false

        // the `back` layer, drawn into the stage. (A layer nested inside this invisible stage would
        // never be drawn: an item layer hides its own quad when the item is not effectively visible.)
        ShaderEffect { anchors.fill: parent; blending: false; property var source: back }

        ShaderEffect {
            id: bong
            visible: hero.bongOn
            readonly property var b: hero.meta.bong
            // the quad: the textures' rect plus a margin for the ember halo to die away in
            readonly property real mu: 0.04
            readonly property real mv: mu * hero.aspect
            x: (b.rect[0] - mu) * hero.width; y: (b.rect[1] - mv) * hero.height
            width: (b.rect[2] + 2 * mu) * hero.width; height: (b.rect[3] + 2 * mv) * hero.height
            property vector4d uQuad: Qt.vector4d(b.rect[0] - mu, b.rect[1] - mv, b.rect[2] + 2 * mu, b.rect[3] + 2 * mv)
            property var uAlbedo: Tex { source: hero.textures + "bong_albedo.png" }
            property var uAux: Tex { source: hero.textures + "bong_aux.png" }
            property var uMasks: Tex { source: hero.textures + "bong_masks.png" }
            property var uBody: Tex { source: hero.textures + "bong_body.png" }
            property var uScene: back
            property var uBubbles: Tex { source: hero.textures + "bubbles.png" }
            property var uPaper: paper
            property vector4d uRect: Qt.vector4d(b.rect[0], b.rect[1], b.rect[2], b.rect[3])
            property vector4d uBong: Qt.vector4d(hero.cue.bong.milk, hero.cue.bong.bubbles, hero.cue.bong.ember, hero.cue.t % 3600)
            property vector4d uAtlas: Qt.vector4d(b.bubbles.cols, b.bubbles.rows, hero.cue.bong.frame % (b.bubbles.cols * b.bubbles.rows), 0.62)
            property vector4d uGlass: Qt.vector4d(b.chamber[0], b.chamber[1], 0.005, hero.aspect)
            property vector4d uLight: Qt.vector4d(hero.cue.keyColor[0] * 0.55 + hero.cue.fill[0], hero.cue.keyColor[1] * 0.55 + hero.cue.fill[1],
                                                  hero.cue.keyColor[2] * 0.55 + hero.cue.fill[2], hero.cue.bong.emberSpill)
            property vector4d uEmberAt: Qt.vector4d(hero.table.bong.ember_point_uv[0], hero.table.bong.ember_point_uv[1], 0.011, 0)
            fragmentShader: "shaders/bong_glass.frag.qsb"
        }
        Cameo { species: "moths" }

        ShaderEffect {      // 3
            anchors.fill: parent
            property var uDensity: fluid.density
            property var uPaper: paper
            property var uBlue: blue
            property vector4d uTexel: Qt.vector4d(1 / fluid.gw, 1 / fluid.gh, hero.aspect, hero.cue.t % 3600)
            property vector4d uLit: hero.v4(hero.cue.smoke.lit, hero.cue.smoke.opacity)
            property vector4d uShadow: hero.v4(hero.cue.smoke.shadow, hero.cue.smoke.ink)
            property vector4d uEmber: Qt.vector4d(hero.uEmberV.x, hero.uEmberV.y, hero.uEmberV.z * 0.6, hero.cue.bong.emberSpill)
            property vector4d uLook: Qt.vector4d(0.9, 0, hero.height, 0)
            fragmentShader: "shaders/smoke_composite.frag.qsb"
        }
        Plate { name: "fg_gum_leaves"; sway: 1.0 }
    }

    ShaderEffect {      // 4
        anchors.fill: parent
        visible: !hero.warming
        blending: false
        property var uScene: stage
        property var uPaper: paper
        property var uBlue: blue
        property vector4d uGrade: Qt.vector4d(hero.cue.exposure, hero.cue.benday, hero.ditherFrame, hero.cue.grain)
        property vector4d uPixels: Qt.vector4d(width, height, hero.aspect, 0)
        fragmentShader: "shaders/final_grade.frag.qsb"
    }
}
