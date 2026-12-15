#version 450
// Pass 1 — one inked plate of the environment, relit (see plate_light.glsl). The quad covers the
// plate's crop only. uPlate.y sways hanging foliage: the displacement grows with distance below
// the top edge the leaves hang from, so the stems stay put.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    //#include plate_block
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;
layout(binding = 3) uniform sampler2D uSd;
layout(binding = 4) uniform sampler2D uTamA;
layout(binding = 5) uniform sampler2D uTamB;
layout(binding = 6) uniform sampler2D uGoboTex;
layout(binding = 7) uniform sampler2D uPaper;
//#include common
//#include plate_light

void main() {
    vec2 tc = qt_TexCoord0;
    vec2 cuv = uRect.xy + tc * uRect.zw;
    float hang = clamp(cuv.y / 0.22, 0.0, 1.6);
    float sway = sin(uPlate.z + cuv.x * 11.0) + 0.5 * sin(uPlate.z * 1.7 + cuv.x * 23.0 + cuv.y * 9.0);
    tc.x += uPlate.y * hang * hang * sway / uRect.z;
    fragColor = shade(texture(uAlbedo, tc), texture(uAux, tc).rgb, texture(uSd, tc).rg, cuv) * qt_Opacity;
}
