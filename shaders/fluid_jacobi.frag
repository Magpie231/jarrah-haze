#version 450
// Pass 3 — Navier-Stokes solver: one Jacobi relaxation of the pressure Poisson equation
//   div(k grad p) = div(u*)        k = face openness (1 fluid, 0 wall or window)
//   p = (k_l p_l + k_r p_r + k_t p_t + k_b p_b - div(u*)) / (k_l + k_r + k_t + k_b)
// Fluid.qml chains fluid_calibration.jacobi_iters of these per tick, warm-started from the
// previous tick's pressure, with Chebyshev semi-iterative acceleration (Golub & Varga 1961):
//   p_k = p_(k-2) + w_k (jacobi(p_(k-1)) - p_(k-2))
// still one Jacobi sweep per pass, but it damps the long wavelengths plain Jacobi barely touches.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;       // x tick, z reset
    vec4 uOmega;      // x Chebyshev weight w_k (1 = plain Jacobi)
};
layout(binding = 1) uniform sampler2D uPressure;
layout(binding = 2) uniform sampler2D uDivergence;
layout(binding = 3) uniform sampler2D uObstacle;
layout(binding = 4) uniform sampler2D uBefore;    // p_(k-2)
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0;
    vec4 k = faces(uObstacle, uv, uGrid);
    float l = texture(uPressure, uv - vec2(uGrid.x, 0.0)).x, r = texture(uPressure, uv + vec2(uGrid.x, 0.0)).x;
    float t = uv.y < uGrid.y ? 0.0 : texture(uPressure, uv - vec2(0.0, uGrid.y)).x;     // open ceiling: p = 0 beyond it
    float b = texture(uPressure, uv + vec2(0.0, uGrid.y)).x;
    float open = k.x + k.y + k.z + k.w;
    float before = texture(uBefore, uv).x;
    // a cell sealed inside a window has no equation: its pressure relaxes to zero
    float p = open > 0.5 ? (dot(k, vec4(l, r, t, b)) - texture(uDivergence, uv).x) / open : 0.0;
    fragColor = vec4((before + uOmega.x * (p - before)) * (1.0 - uStep.z), 0.0, 0.0, 1.0);
}
