#version 450
// Navier-Stokes solver, velocity advection, MacCormack step 2 of 2: the limited corrector, once
// per staggered component (see maccormack() in fluid.glsl).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;
};
layout(binding = 1) uniform sampler2D uField;     // velocity before advection
layout(binding = 2) uniform sampler2D uHat;       // fluid_advect_velocity's predictor
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0, hx = vec2(0.5 * uGrid.x, 0.0), hy = vec2(0.0, 0.5 * uGrid.y);
    vec2 du = travel(velocityAt(uField, uv - hx, uGrid), uGrid);
    vec2 dv = travel(velocityAt(uField, uv - hy, uGrid), uGrid);
    vec2 dc = travel(velocityAt(uField, uv, uGrid), uGrid);
    fragColor = vec4(maccormack(uField, uHat, uv, du, uGrid).r, maccormack(uField, uHat, uv, dv, uGrid).g,
                     maccormack(uField, uHat, uv, dc, uGrid).ba);
}
