import QtQuick
import "cues.js" as Cues

// DP-2 / HDMI-A-1: the bush edge extension. One ShaderEffect straight to the window: no solver,
// no layers, no overlay. It shows Astra's side plate for this orientation when it has been
// delivered (side_dp2_1080p for a landscape screen, side_hdmi_portrait for a portrait one;
// chosen by orientation, not by connector name, because the connectors on the real desk are the
// other way round from the brief) and until then a crop of the mid-ground jarrah plate. Tint
// and sky come from the same solar_params_24h record as the hero, so the three screens are one
// evening. The owner redraws it a few times a second: the light moves slowly.
Item {
    id: side

    property url textures
    property var cue
    property real heroDirection: 1          // +1: the hero display is to the right of this one
    property real ditherFrame: 0
    property bool warming: false
    readonly property bool portrait: height > width
    readonly property var meta: Cues.meta
    readonly property string own: portrait ? "side_hdmi_portrait" : "side_dp2_1080p"
    readonly property bool hasOwn: meta.plates[own] !== undefined
    readonly property string plate: hasOwn ? own : "mid_jarrah_clearing"
    readonly property var info: meta.plates[plate]
    readonly property bool ready: albedo.done && aux.done && paper.done && blue.done

    function tick(dt) {}

    // the part of the plate texture shown: all of an own plate, else a screen-shaped crop of the
    // clearing plate on the side away from the hero
    readonly property rect src: {
        if (hasOwn)
            return Qt.rect(0, 0, 1, 1)
        const plateAspect = info.size[0] / info.size[1], screenAspect = width / Math.max(1, height)
        const w = Math.min(1, screenAspect / plateAspect)
        return Qt.rect(heroDirection > 0 ? 0.01 : 1 - w - 0.01, 0, w, 1)
    }
    readonly property real horizonV: hasOwn ? 0.34 : meta.anchors.horizon.darling_scarp_ridge_v / info.crop[3]

    component Tex: Image {
        property bool done: status === Image.Ready || status === Image.Error
        visible: false; asynchronous: true; cache: false
    }
    component Tile: ShaderEffectSource {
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
    Tex { id: albedo; source: side.textures + side.plate + "_albedo.png"; sourceSize.width: 1920 }
    Tex { id: aux; source: side.textures + side.plate + "_aux.png"; sourceSize.width: 1920 }
    Tile { id: paper; file: side.textures + "paper.png" }
    Tile { id: blue; file: side.textures + "blue_noise.png"; smooth: false }

    ShaderEffect {
        anchors.fill: parent
        blending: false
        property var uAlbedo: albedo
        property var uAux: aux
        property var uPaper: paper
        property var uBlue: blue
        property vector4d uSrc: Qt.vector4d(side.src.x, side.src.y, side.src.width, side.src.height)
        property vector4d uTint: Qt.vector4d(side.cue.side.tint[0], side.cue.side.tint[1], side.cue.side.tint[2], side.cue.side.dark)
        property vector4d uZenith: Qt.vector4d(side.cue.sky.zenith[0], side.cue.sky.zenith[1], side.cue.sky.zenith[2], side.cue.sky.starVisibility)
        property vector4d uHorizon: Qt.vector4d(side.cue.sky.horizon[0], side.cue.sky.horizon[1], side.cue.sky.horizon[2], side.horizonV)
        property vector4d uSide: Qt.vector4d(side.heroDirection, side.cue.breezePhase % 6283.18, side.cue.sway * 2.5, side.ditherFrame)
        property vector4d uPixels: Qt.vector4d(width, height, side.cue.tam, 0)
        fragmentShader: "shaders/side_extension.frag.qsb"
    }
}
