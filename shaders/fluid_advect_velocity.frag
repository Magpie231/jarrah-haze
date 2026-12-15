#version 450
// Navier-Stokes solver, velocity advection, MacCormack step 1 of 2: the semi-Lagrangian predictor
//   phi_hat(x) = phi(x - u(x) dt)
// On the staggered grid u, v and the cell-centred heat each sit at a different point of the cell,
// so each is traced back from its own position through the velocity interpolated there.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;       // x, y cell size in uv; z aspect; w dt
    vec4 uStep;       // x tick (every tick re-renders every pass)
};
layout(binding = 1) uniform sampler2D uVel;
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0, hx = vec2(0.5 * uGrid.x, 0.0), hy = vec2(0.0, 0.5 * uGrid.y);
    vec2 du = travel(velocityAt(uVel, uv - hx, uGrid), uGrid);      // at the left face
    vec2 dv = travel(velocityAt(uVel, uv - hy, uGrid), uGrid);      // at the top face
    vec2 dc = travel(velocityAt(uVel, uv, uGrid), uGrid);           // at the centre
    fragColor = vec4(texture(uVel, uv - du).r, texture(uVel, uv - dv).g, texture(uVel, uv - dc).ba);
}
