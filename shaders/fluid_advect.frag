#version 450
// Pass 3 - smoke density advection, MacCormack step 1 of 2: the semi-Lagrangian predictor for a
// cell-centred field carried by the staggered velocity.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;
};
layout(binding = 1) uniform sampler2D uField;
layout(binding = 2) uniform sampler2D uVel;
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0;
    fragColor = texture(uField, uv - travel(velocityAt(uVel, uv, uGrid), uGrid));
}
