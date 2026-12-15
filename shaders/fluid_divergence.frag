#version 450
// Navier-Stokes solver: divergence of the forced velocity, the right-hand side of the pressure
// Poisson equation: the net outflow through each cell's four faces.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;
};
layout(binding = 1) uniform sampler2D uVel;
//#include fluid

void main() {
    fragColor = vec4(divergence(uVel, qt_TexCoord0, uGrid), 0.0, 0.0, 1.0);
}
