#version 450
// One visible pixel that reads the solver's density. The state textures are live: false and are
// only rendered when something that is drawn samples them; while the 4K passes are hidden
// (headless warm-up) this is that something, so every step() really is a solver tick.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uTick;
};
layout(binding = 1) uniform sampler2D uDensity;

void main() {
    fragColor = vec4(texture(uDensity, qt_TexCoord0).rgb * 0.0 + uTick.x * 0.0, 0.0);
}
