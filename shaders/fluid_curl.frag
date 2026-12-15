#version 450
// Navier-Stokes solver: vorticity w = dv/dx - du/dy of the advected velocity. On the staggered
// grid it lives on cell corners: texel (i, j) is the corner at the top left of cell (i, j).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;
};
layout(binding = 1) uniform sampler2D uVel;

void main() {
    vec2 uv = qt_TexCoord0;
    vec2 c = texture(uVel, uv).rg;
    float w = c.g - texture(uVel, uv - vec2(uGrid.x, 0.0)).g - c.r + texture(uVel, uv - vec2(0.0, uGrid.y)).r;
    fragColor = vec4(w, abs(w), 0.0, 1.0);
}
