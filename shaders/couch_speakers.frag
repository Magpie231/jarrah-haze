#version 450
// Pass 2 — the couch, with its two armrest woofers alive. speaker_excursion_map (R, G unit
// radial direction, B cone profile) turns the per-speaker excursion scalar into a radial UV
// displacement of the cone art and a tilt of its normal, so the cone visibly pumps and its
// shading breathes with the sub-bass (bands 0-2).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    //#include plate_block
    vec4 uExcursion;    // x left, y right cone excursion (-1..1), z displacement (u) at full excursion, w normal tilt
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;
layout(binding = 3) uniform sampler2D uSd;
layout(binding = 4) uniform sampler2D uTamA;
layout(binding = 5) uniform sampler2D uTamB;
layout(binding = 6) uniform sampler2D uGoboTex;
layout(binding = 7) uniform sampler2D uPaper;
layout(binding = 8) uniform sampler2D uSpeakers;
//#include common
//#include plate_light

void main() {
    vec2 tc = qt_TexCoord0;
    vec2 cuv = uRect.xy + tc * uRect.zw;
    vec3 sp = texture(uSpeakers, cuv).rgb;
    vec2 dir = sp.rg * 2.0 - 1.0;
    float exc = (cuv.x < 0.5 ? uExcursion.x : uExcursion.y) * sp.b;
    // an outward-moving cone magnifies: sample closer to the centre
    tc -= dir * exc * uExcursion.z * vec2(1.0, uPlate.w) / uRect.zw;
    vec3 aux = texture(uAux, tc).rgb;
    aux.xy = clamp(aux.xy + dir * vec2(1.0, -1.0) * exc * uExcursion.w * 0.5, 0.0, 1.0);
    fragColor = shade(texture(uAlbedo, tc), aux, texture(uSd, tc).rg, cuv) * qt_Opacity;
}
