#version 450
// Wildlife cameo: one frame of a hand-inked sprite strip (Astra's wildlife_*.png), lit flat by
// the scene's light so it sits in the wash. The strip is the only source of the silhouette; with
// no strip there is no cameo (CONTRACT ban list item 1: nothing organic is drawn in GLSL).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uFrame;        // x frame index, y frame count, z mirror (1 = flip), w extra light (moths at the ember)
    vec4 uLight;        // rgb scene light, w fog amount
    vec4 uFog;          // rgb fog tint
};
layout(binding = 1) uniform sampler2D uStrip;
//#include common

void main() {
    vec2 tc = qt_TexCoord0;
    if (uFrame.z > 0.5) tc.x = 1.0 - tc.x;
    vec4 a = texture(uStrip, vec2((floor(uFrame.x) + tc.x) / uFrame.y, tc.y));
    if (a.a < 0.003) { fragColor = vec4(0.0); return; }
    vec3 c = toLinear(clamp(a.rgb / a.a, 0.0, 1.0)) * (uLight.rgb + EMBER_RGB * uFrame.w);
    c = mix(c, uFog.rgb, uLight.w);
    fragColor = vec4(c, 1.0) * a.a * qt_Opacity;
}
