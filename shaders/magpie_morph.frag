#version 450
// Pass 2 — the modular magpie. Two registered pose plates (A = idle_slouch, B = whichever of
// exhale / rip_inhale / head_nod_down the cue is blending toward) are morphed along Astra's
// dense optical flow A -> B: A is pulled forward by w x flow, B back by (1 - w) x flow, then
// cross-dissolved, so features travel instead of ghosting. With a zero flow map (no flow
// delivered yet) this degrades to a plain dissolve.
// Until the head_nod_down plate exists the nod is a small rigid rotation of the delivered art
// about magpie.head_pivot_uv, and the talon tap one about talon_tap_pivot_uv: image warps of
// the hand-inked plate, nothing is drawn.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    //#include plate_block
    vec4 uPose;         // x blend toward pose B, y head-nod warp angle (rad), z blink weight, w flow max displacement (u)
    vec4 uHead;         // xy head pivot (canvas uv), z head radius (u), w talon warp angle (rad)
    vec4 uTalon;        // xy talon pivot (canvas uv), z talon radius (u)
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;
layout(binding = 3) uniform sampler2D uSd;
layout(binding = 4) uniform sampler2D uTamA;
layout(binding = 5) uniform sampler2D uTamB;
layout(binding = 6) uniform sampler2D uGoboTex;
layout(binding = 7) uniform sampler2D uPaper;
layout(binding = 8) uniform sampler2D uAlbedoB;
layout(binding = 9) uniform sampler2D uAuxB;
layout(binding = 10) uniform sampler2D uFlow;
layout(binding = 11) uniform sampler2D uBlink;
//#include common
//#include plate_light

// rotate the canvas point p about pivot by angle x a soft disc of the given radius
vec2 pivotWarp(vec2 p, vec2 pivot, float radius, float angle) {
    vec2 d = (p - pivot) * vec2(uPlate.w, 1.0);
    float w = 1.0 - smoothstep(0.45, 1.0, length(d) / (radius * uPlate.w));
    float s = sin(angle * w), c = cos(angle * w);
    d = vec2(c * d.x - s * d.y, s * d.x + c * d.y);
    return pivot + d / vec2(uPlate.w, 1.0);
}

void main() {
    vec2 cuv = uRect.xy + qt_TexCoord0 * uRect.zw;
    vec2 p = pivotWarp(cuv, uHead.xy, uHead.z, uPose.y);
    p = pivotWarp(p, uTalon.xy, uTalon.z, uHead.w);
    vec2 tc = (p - uRect.xy) / uRect.zw;

    float w = uPose.x;
    vec2 flow = (texture(uFlow, tc).rg - 0.5) * 2.0 * uPose.w * vec2(1.0, uPlate.w) / uRect.zw;
    vec2 ta = tc - w * flow, tb = tc + (1.0 - w) * flow;
    vec4 a = mix(texture(uAlbedo, ta), texture(uAlbedoB, tb), w);
    vec3 aux = mix(texture(uAux, ta).rgb, texture(uAuxB, tb).rgb, w);
    vec4 lid = texture(uBlink, ta) * uPose.z;
    a = lid + a * (1.0 - lid.a);
    fragColor = shade(a, aux, texture(uSd, ta).rg, cuv) * qt_Opacity;
}
