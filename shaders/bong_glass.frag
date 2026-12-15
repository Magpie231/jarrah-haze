#version 450
// Pass 2 — the glass beaker bong, the one dielectric in the scene.
//   refraction  the scene behind (everything below the bong in depth order) sampled through
//               bong_refract_normal, tinted by the glass albedo
//   water       bong_masks water volume: cool tint + the looping bubble atlas, rising, gated by
//               the rip cue
//   milk        chamber fill: the milk mask fills from the waterline up to the cue's level,
//               with a soft noisy meniscus
//   ember       HDR cone ember, flickering with bands 6-15 (the flicker is in the cue)
//   ink         the Freestyle outline last, unlit
// A Fresnel edge brightening taken from the refraction normal is the only "specular": no
// highlight lobe, the comic line carries the form.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uRect;         // the bong textures' rect on the canvas (uv)
    vec4 uBong;         // x milk fill 0..1, y bubble intensity 0..1, z ember intensity (HDR), w time (s)
    vec4 uAtlas;        // x columns, y rows, z frame (fractional), w glass tint opacity
    vec4 uGlass;        // x waterline v, y mouthpiece v, z refraction strength (u), w canvas aspect
    vec4 uLight;        // rgb light on the glass (key + fill), w ember spill on the glass body
    vec4 uEmberAt;      // xy cone ember (canvas uv), z halo radius (u)
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;       // refraction normal x, y; ink
layout(binding = 3) uniform sampler2D uMasks;     // water, milk chamber, ember
layout(binding = 4) uniform sampler2D uScene;     // the canvas behind the bong
layout(binding = 5) uniform sampler2D uBubbles;
layout(binding = 6) uniform sampler2D uPaper;
//#include common

vec4 bubbles(vec2 cuv, float frame) {
    vec2 cell = vec2(mod(frame, uAtlas.x), floor(frame / uAtlas.x));
    vec2 q = vec2((cuv.x - uRect.x) / uRect.z * 2.2, (cuv.y - uGlass.x) / (uRect.z * uGlass.w) * 2.2);
    return texture(uBubbles, (cell + fract(q)) / uAtlas.xy);
}

void main() {
    vec2 tc = qt_TexCoord0;
    vec2 cuv = uRect.xy + tc * uRect.zw;
    vec4 a = texture(uAlbedo, tc);
    vec3 aux = texture(uAux, tc).rgb;
    vec3 m = texture(uMasks, tc).rgb;
    vec2 n = aux.xy * 2.0 - 1.0;
    float cover = a.a;

    vec3 behind = texture(uScene, cuv + n * vec2(1.0, -uGlass.w) * uGlass.z * cover).rgb;
    vec3 tint = toLinear(cover > 0.003 ? clamp(a.rgb / cover, 0.0, 1.0) : vec3(1.0)) * uLight.rgb;
    float fresnel = clamp(dot(n, n), 0.0, 1.0);
    vec3 c = mix(behind, tint, clamp(uAtlas.w + 0.35 * fresnel, 0.0, 1.0) * cover);
    c += uLight.rgb * fresnel * 0.08 * cover;            // the glass edge catches the sky: no lobe, just the rim

    // water
    c = mix(c, c * vec3(0.72, 0.86, 0.94), m.r * 0.5);
    float frames = uAtlas.x * uAtlas.y;
    vec4 b0 = bubbles(cuv, mod(floor(uAtlas.z), frames)), b1 = bubbles(cuv, mod(floor(uAtlas.z) + 1.0, frames));
    vec4 bub = mix(b0, b1, fract(uAtlas.z));
    c = mix(c, uLight.rgb * 1.15 + vec3(0.05), bub.a * m.r * uBong.y * 0.85);

    // milk: fills the chamber from the waterline upward
    float span = max(uGlass.x - uGlass.y, 1e-3);
    float h = (uGlass.x - cuv.y) / span;                       // 0 at the water, 1 at the mouthpiece
    float wob = (texture(uPaper, cuv * vec2(uGlass.w, 1.0) * 5.0 + vec2(0.0, uBong.w * 0.07)).g - 0.5) * 0.22;
    float filled = m.g * smoothstep(0.0, 0.14, uBong.x * 1.25 - h + wob) * step(0.002, uBong.x);
    vec3 milk = (uLight.rgb * 0.82 + EMBER_RGB * uLight.w * 0.5 + vec3(0.035, 0.036, 0.04)) * (0.86 + 0.28 * texture(uPaper, cuv * vec2(uGlass.w, 1.0) * 9.0 - vec2(0.0, uBong.w * 0.11)).r);
    c = mix(c, milk, filled * 0.9);

    // ember spill on the glass body, then the ember itself
    c += EMBER_RGB * uLight.w * cover * 0.5;
    c += EMBER_RGB * vec3(7.0, 6.0, 5.0) * m.b * uBong.z;

    // the ember's own halo: light in the air around the cone, additive
    vec2 de = (cuv - uEmberAt.xy) * vec2(uGlass.w, 1.0);
    float halo = exp(-dot(de, de) / (uEmberAt.z * uEmberAt.z * uGlass.w * uGlass.w)) * min(uBong.z, 1.5);

    // inside the glass the scene was already replaced by its refraction: opaque. Outside, only the
    // outline, the ember and its halo are laid over the scene.
    float inside = step(0.003, cover);
    float alpha = clamp(max(inside, max(aux.b * 0.95, m.b * min(uBong.z, 1.0))), 0.0, 1.0);
    c = mix(c, INK_RGB, aux.b * 0.95);
    fragColor = (vec4(c * alpha, alpha) + vec4(EMBER_RGB * halo * 0.9, 0.0)) * qt_Opacity;
}
