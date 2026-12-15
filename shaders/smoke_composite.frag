#version 450
// Pass 3 (composite) — the solver's smoke as inked gouache, not volumetric fog.
//   density.r  cool haze / ground mist      density.g  warm exhaled and cone smoke      density.b  age
// The 480x270 field is broken up with the paper tooth, laid down in three soft wash steps, lit
// from above by the key light and from the cone by the ember, and edged with a dry-brush ink
// contour: the density iso-lines, drawn where the gradient is steep, and broken by blue noise
// so the line skips like a loaded brush on cold-press paper.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uTexel;        // xy solver cell (uv), z canvas aspect, w time (s)
    vec4 uLit;          // rgb smoke in light, w opacity gain
    vec4 uShadow;       // rgb smoke in shade, w ink contour strength
    vec4 uEmber;        // xy ember (canvas uv), z reach (u), w intensity
    vec4 uLook;         // x paper break-up, y dither frame, z output height (px)
};
layout(binding = 1) uniform sampler2D uDensity;
layout(binding = 2) uniform sampler2D uPaper;
layout(binding = 3) uniform sampler2D uBlue;
//#include common

// The solver state is read with an explicit bicubic B-spline (four bilinear taps): the wash
// thresholds below are hard, and anything coarser shows the 8 px cells as stair-steps.
vec3 field(vec2 uv) {
    vec2 st = uv / uTexel.xy - 0.5, i = floor(st), f = st - i;
    vec2 w0 = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0, w1 = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0;
    vec2 w2 = (1.0 + 3.0 * f + 3.0 * f * f - 3.0 * f * f * f) / 6.0, w3 = f * f * f / 6.0;
    vec2 g0 = w0 + w1, g1 = w2 + w3;
    vec2 h0 = (i - 0.5 + w1 / g0) * uTexel.xy, h1 = (i + 1.5 + w3 / g1) * uTexel.xy;
    return (texture(uDensity, vec2(h0.x, h0.y)).rgb * g0.x + texture(uDensity, vec2(h1.x, h0.y)).rgb * g1.x) * g0.y
         + (texture(uDensity, vec2(h0.x, h1.y)).rgb * g0.x + texture(uDensity, vec2(h1.x, h1.y)).rgb * g1.x) * g1.y;
}
float total(vec2 uv) { vec3 d = field(uv); return d.r * 0.5 + d.g; }

void main() {
    vec2 uv = qt_TexCoord0;
    vec3 d = field(uv);
    float dens = d.r + d.g;
    if (dens < 0.004) { fragColor = vec4(0.0); return; }
    vec2 g = vec2(total(uv + vec2(uTexel.x, 0.0)) - total(uv - vec2(uTexel.x, 0.0)),
                  total(uv + vec2(0.0, uTexel.y)) - total(uv - vec2(0.0, uTexel.y))) * 0.5;

    vec2 puv = uv * vec2(uTexel.z, 1.0);
    vec3 pap = texture(uPaper, puv * 3.1 + vec2(0.0, uTexel.w * 0.004)).rgb;
    float blue = texture(uBlue, uv * vec2(uTexel.z, 1.0) * uLook.z / 512.0 + uLook.y).r;
    // ground mist counts for less than exhaled smoke: it veils, it does not cover
    float body = (d.r * 0.5 + d.g) * (1.0 + (pap.g - 0.5) * uLook.x);

    // three flat gouache steps with crisp, slightly broken shoulders: shapes, not an airbrush
    float j = (blue - 0.5) * 0.012;
    float wash = 0.30 * smoothstep(0.030, 0.042, body + j) + 0.30 * smoothstep(0.150, 0.168, body + j)
               + 0.28 * smoothstep(0.420, 0.450, body + j);
    float alpha = clamp(wash * uLit.w, 0.0, 0.94);

    // top-lit puffs: the gradient points into the smoke, so -g.y > 0 on the upper side
    float top = clamp(0.5 - g.y / (abs(g.x) + abs(g.y) + 0.004) * 0.5, 0.0, 1.0);
    vec3 warm = mix(vec3(1.0), vec3(1.10, 1.00, 0.86), d.g / max(dens, 1e-4));
    vec3 c = mix(uShadow.rgb, uLit.rgb, top * 0.75 + 0.25) * warm;
    vec2 de = (uEmber.xy - uv) * vec2(uTexel.z, 1.0);
    float fall = clamp(1.0 - length(de) / (uEmber.z * uTexel.z), 0.0, 1.0);
    c += EMBER_RGB * uEmber.w * fall * fall * 1.6;
    c *= 0.92 + 0.16 * pap.r;

    // dry-brush contour along the outer wash edge and the first inner step, about 3 px wide
    float w = max(length(g) * 0.5 * 0.42, 0.0015);
    float line = max(1.0 - abs(body - 0.036) / w, (1.0 - abs(body - 0.159) / w) * 0.7);
    line = smoothstep(0.2, 0.8, line) * smoothstep(0.004, 0.016, length(g)) * step(0.30, blue + 0.25 * pap.g);
    float ink = line * uShadow.w;
    c = mix(c, INK_RGB, ink);
    alpha = max(alpha, ink * 0.85);
    fragColor = vec4(c * alpha, alpha) * qt_Opacity;
}
