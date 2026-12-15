#version 450
// Pass 4 — comic stock and the grade; the only pass that leaves scene-linear light.
//   exposure -> AgX (Troy Sobotka's base transform, the usual sigmoid fit) -> display
//   cold-press paper grain (multiplied, so it sits in the wash, not on top of it)
//   Ben-Day screen in the midtones only: gone in the paper white and in the ink
//   triangular blue-noise dither, +-1 LSB of 8 bits, re-offset by the golden ratio every frame
// The Plasma wallpaper surface is 8-bit sRGB: the scene's HDR range (ember, low sun) is
// compressed by AgX's shoulder here rather than sent to the display as HDR.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrade;        // x exposure, y Ben-Day strength, z dither frame 0..1, w paper grain strength
    vec4 uPixels;       // xy output size (px), z aspect
};
layout(binding = 1) uniform sampler2D uScene;
layout(binding = 2) uniform sampler2D uPaper;
layout(binding = 3) uniform sampler2D uBlue;
//#include common

vec3 agx(vec3 v) {
    const mat3 inset = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051,
                            0.0784335999999992, 0.878468636469772, 0.0784336,
                            0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    const mat3 outset = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438,
                             -0.0980208811401368, 1.15190312990417, -0.0980434501171241,
                             -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    const float minEv = -12.47393, maxEv = 4.026069;
    v = inset * max(v, vec3(0.0));
    v = (clamp(log2(max(v, vec3(1e-10))), minEv, maxEv) - minEv) / (maxEv - minEv);
    vec3 v2 = v * v, v4 = v2 * v2;
    v = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + 0.4298 * v2 + 0.1191 * v - 0.00232;
    return clamp(outset * v, 0.0, 1.0);          // display-encoded (2.2)
}

void main() {
    vec2 uv = qt_TexCoord0;
    vec3 c = agx(texture(uScene, uv).rgb * uGrade.x);
    // a touch of the punchier look: AgX's base is flat
    float l = luma(c);
    c = mix(vec3(l), c, 1.18);
    c = clamp(mix(c, c * c * (3.0 - 2.0 * c), 0.35), 0.0, 1.0);

    vec2 px = uv * uPixels.xy;
    vec3 pap = texture(uPaper, px / 512.0).rgb;
    c *= 1.0 + (pap.r - 0.5) * uGrade.w;
    float mid = smoothstep(0.10, 0.38, l) * (1.0 - smoothstep(0.55, 0.86, l));
    c *= 1.0 - (texture(uPaper, px / 512.0 * 1.6).b - 0.5) * uGrade.y * mid;

    float a = texture(uBlue, px / 512.0 + vec2(uGrade.z, uGrade.z * 0.6180339887)).r;
    float b = texture(uBlue, px / 512.0 + vec2(0.5 + uGrade.z * 0.3819660113, 0.25 + uGrade.z)).r;
    c += (a - b) / 255.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
