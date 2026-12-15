#version 450
// Pass 2 — the glass beaker bong, the one dielectric in the scene.
//   refraction  the scene behind, sampled through bong_refract_normal and softened a little, so
//               the couch's floral print does not compete with the glass
//   paint       Astra's gouache glass (wall streaks, highlights) and the contact shadow under
//               the base, laid over the refraction by their own coverage
//   water       cool tint + the looping bubble atlas, strictly inside the water mask
//   milk        fills the chamber from the meniscus up. Its lower edge is the curved chamber
//               mask; its upper edge is the ellipse a level ring makes under the render camera,
//               with the top surface a touch lighter than the body
//   ember       HDR cone ember in the bowl aperture, and its halo in the air around the cone
//   ink         the Freestyle outline, last and at full strength: nothing is laid over it
//
// The quad is larger than the bong's textures (uQuad contains uRect with a margin): the ember
// halo decays to nothing inside the margin and is faded to exactly zero at the quad's edge, so no
// edge of the quad can show. Outside uRect every texture reads as zero.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uQuad;         // this quad's rect on the canvas (uv)
    vec4 uRect;         // the bong textures' rect on the canvas (uv)
    vec4 uBong;         // x milk fill 0..1, y bubble intensity 0..1, z ember intensity (HDR), w time (s)
    vec4 uAtlas;        // x columns, y rows, z frame (fractional), w opacity of the glass paint
    vec4 uGlass;        // x chamber top, y chamber bottom (texture v), z refraction strength (u), w canvas aspect
    vec4 uLight;        // rgb light on the glass (key + fill), w ember spill on the glass body
    vec4 uEmberAt;      // xy cone ember (canvas uv), z halo radius (u)
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;       // refraction normal x, y; ink
layout(binding = 3) uniform sampler2D uMasks;     // water (with meniscus), chamber above the water, bowl aperture
layout(binding = 4) uniform sampler2D uScene;     // the canvas behind the bong
layout(binding = 5) uniform sampler2D uBubbles;
layout(binding = 6) uniform sampler2D uPaper;
layout(binding = 7) uniform sampler2D uBody;      // glass thickness; chamber cross-section (see pack-assets.py)
//#include common

vec4 bubbles(vec2 tc, float frame) {
    vec2 cell = vec2(mod(frame, uAtlas.x), floor(frame / uAtlas.x));
    vec2 q = vec2(tc.x, tc.y * uRect.w / (uRect.z * uGlass.w));       // one atlas cell across the bong: ~10 px bubbles at 4K
    return texture(uBubbles, (cell + fract(q)) / uAtlas.xy);
}

void main() {
    vec2 cuv = uQuad.xy + qt_TexCoord0 * uQuad.zw;
    vec2 tc = (cuv - uRect.xy) / uRect.zw;
    float on = step(0.0, tc.x) * step(tc.x, 1.0) * step(0.0, tc.y) * step(tc.y, 1.0);
    vec4 a = texture(uAlbedo, tc) * on;             // premultiplied by Qt on load
    vec3 aux = texture(uAux, tc).rgb;
    vec3 m = texture(uMasks, tc).rgb * on;
    vec3 body = texture(uBody, tc).rgb;
    float ink = aux.b * on;
    vec2 n = (aux.xy * 2.0 - 1.0) * on;
    float glass = smoothstep(0.0, 0.06, body.r * on);

    // the scene through the glass: refracted, and averaged over a small cross
    vec2 at = cuv + n * vec2(1.0, -uGlass.w) * uGlass.z * glass;
    vec2 r = vec2(1.0, uGlass.w) * 0.0016 * glass;
    vec3 behind = (texture(uScene, at).rgb * 2.0 + texture(uScene, at + vec2(r.x, 0.0)).rgb + texture(uScene, at - vec2(r.x, 0.0)).rgb
                   + texture(uScene, at + vec2(0.0, r.y)).rgb + texture(uScene, at - vec2(0.0, r.y)).rgb) / 6.0;

    // gouache glass and the contact shadow: highlights and the shadow at their full coverage,
    // the wall tint a little under it so the refraction still shows
    vec3 paint = a.a > 0.003 ? clamp(a.rgb / a.a, 0.0, 1.0) : vec3(0.0);
    float highlight = smoothstep(0.55, 0.85, luma(paint));
    float opacity = mix(uAtlas.w, 1.0, max(highlight, 1.0 - glass));
    vec3 lit = toLinear(paint) * 1.45 * (uLight.rgb + EMBER_RGB * uLight.w * 0.6);     // pale glass, as in the key art
    vec3 c = mix(behind, lit, a.a * opacity);
    c += uLight.rgb * smoothstep(0.4, 0.9, body.r * on) * 0.06;     // the thick walls catch the sky

    // water, and bubbles only in it
    c = mix(c, c * vec3(0.62, 0.82, 0.94), m.r * 0.7);
    float frames = uAtlas.x * uAtlas.y;
    vec4 b0 = bubbles(tc, mod(floor(uAtlas.z), frames)), b1 = bubbles(tc, mod(floor(uAtlas.z) + 1.0, frames));
    vec4 bub = mix(b0, b1, fract(uAtlas.z));
    c = mix(c, uLight.rgb * 1.3 + EMBER_RGB * uLight.w * 0.5 + vec3(0.10), bub.a * m.r * min(uBong.y * 2.0, 1.0));

    // milk. `level` is the height of the milk's surface on the chamber's axis; across the chamber
    // the surface is a ring seen from above: its far rim (the top edge of the milk) bows up, its
    // near rim bows down, and between the two the surface itself shows.
    float level = uGlass.y - (uGlass.y - uGlass.x) * uBong.x * 1.06;
    float xn = body.g * 2.0 - 1.0;
    float arc = sqrt(max(1.0 - xn * xn, 0.0)) * body.b / 8.0;
    float wob = (texture(uPaper, cuv * vec2(uGlass.w, 1.0) * 5.0 + vec2(0.0, uBong.w * 0.07)).g - 0.5) * 0.012
              + sin(uBong.w * 2.3 + xn * 2.6) * 0.0035 * (1.0 - uBong.x);
    float under = smoothstep(-0.004, 0.004, tc.y - (level - arc) - wob);
    float filled = m.g * under * step(0.002, uBong.x);
    float surface = filled * (1.0 - smoothstep(-0.004, 0.004, tc.y - (level + arc) - wob));
    vec3 milk = (uLight.rgb * 0.82 + EMBER_RGB * uLight.w * 0.5 + vec3(0.035, 0.036, 0.04))
              * (0.86 + 0.28 * texture(uPaper, cuv * vec2(uGlass.w, 1.0) * 9.0 - vec2(0.0, uBong.w * 0.11)).r);
    c = mix(c, milk * (1.0 + 0.16 * surface), filled * 0.92);

    // ember spill on the glass body, then the ember itself
    c += EMBER_RGB * uLight.w * glass * 0.30;
    c += EMBER_RGB * vec3(7.0, 6.0, 5.0) * m.b * uBong.z;

    // the ember's own halo: light in the air around the cone, additive, zero at the quad's edge
    vec2 de = (cuv - uEmberAt.xy) * vec2(uGlass.w, 1.0);
    float near = exp(-dot(de, de) / (uEmberAt.z * uEmberAt.z * uGlass.w * uGlass.w));
    vec2 q = min(qt_TexCoord0, 1.0 - qt_TexCoord0);
    float halo = near * min(uBong.z, 1.5) * smoothstep(0.0, 0.15, min(q.x, q.y));

    // ink, last: full strength, with only a warm kiss on the strokes right at the lit bowl
    vec3 inkColor = INK_RGB + EMBER_RGB * 0.10 * sqrt(near) * min(uBong.z, 1.0);
    c = mix(c, inkColor, ink);

    float alpha = clamp(max(max(a.a, glass), max(ink, m.b * min(uBong.z, 1.0))), 0.0, 1.0);
    // the halo is light in the air: it does not lift the ink it passes over
    fragColor = (vec4(c * alpha, alpha) + vec4(EMBER_RGB * halo * 0.9 * (1.0 - 0.9 * ink), 0.0)) * qt_Opacity;
}
