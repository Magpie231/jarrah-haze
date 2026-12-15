#version 450
// Pass 3 — Navier-Stokes solver: the projection. Each face velocity loses the pressure
// difference across that face, u = u* - k grad(p), which leaves the divergence-free part of u*.
// Faces on a window keep the window's own velocity (the no-slip, no-penetration condition).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;       // x tick, z reset
};
layout(binding = 1) uniform sampler2D uVel;       // forced velocity
layout(binding = 2) uniform sampler2D uPressure;
layout(binding = 3) uniform sampler2D uObstacle;
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0;
    vec4 k = faces(uObstacle, uv, uGrid);
    float c = texture(uPressure, uv).x;
    float l = texture(uPressure, uv - vec2(uGrid.x, 0.0)).x;
    float t = uv.y < uGrid.y ? 0.0 : texture(uPressure, uv - vec2(0.0, uGrid.y)).x;
    vec4 s = texture(uVel, uv);
    fragColor = mix(vec4(s.r - k.x * (c - l), s.g - k.z * (c - t), s.ba), vec4(0.0), uStep.z);
}
