#version 450
// Pass 3 — Navier-Stokes solver: body forces on the advected velocity, before the projection.
// u is forced at the left face of each cell and v at the top face, each at its own position.
//   vorticity confinement   f = eps h (N x w), N = grad|w| / |grad|w||  (Fedkiw et al. 2001)
//   buoyancy                heat (injected at the beak and the cone) accelerates smoke upward
//   beak exhale             a directional jet along magpie.beak_exhale_dir_xy during exhale cues
//   armrest speakers        two directional acoustic impulses along speakers.*.impulse_dir_xy,
//                           driven by bands 0-2 (the excursion scalar, signed and already scaled)
//   curl noise              Astra's divergence-free curl_noise_256 field, scrolled: ambient turbulence
//   breeze                  a slow sheared horizontal drift
//   KWin windows            solid, no-slip: fluid inside a window takes the window's velocity, so a
//                           dragged window drags a wake and sheds eddies off its edges
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;         // x tick, y time (s), z reset (1 = start from rest)
    vec4 uPhysics;      // x buoyancy (heights/s^2 per unit heat), y vorticity confinement, z cooling (1/s), w drag (1/s)
    vec4 uLimits;       // x speed limit (heights/s), y curl-noise force (heights/s^2), z breeze force, w window drag gain
    vec4 uBeak;         // xy nozzle (uv), z radius (heights), w heat rate
    vec4 uBeakJet;      // xy exit velocity (heights/s), z coupling 0..1
    vec4 uEmber;        // xy cone (uv), z radius (heights), w heat rate
    vec4 uSpkL;         // xy cone centre (uv), z radius (heights), w impulse (heights/s^2, signed)
    vec4 uSpkLDir;      // xy unit direction
    vec4 uSpkR;
    vec4 uSpkRDir;
    vec4 uNoise;        // xy scroll, z scale (tiles across the canvas height), w breeze phase
};
layout(binding = 1) uniform sampler2D uVel;       // advected velocity + heat
layout(binding = 2) uniform sampler2D uCurl;      // vorticity on cell corners
layout(binding = 3) uniform sampler2D uObstacle;
layout(binding = 4) uniform sampler2D uCurlNoise;
//#include fluid

// confinement force at the centre of the cell whose texel centre is c, from its four corners
vec2 confinement(vec2 c) {
    vec2 a = texture(uCurl, c).xy, b = texture(uCurl, c + vec2(uGrid.x, 0.0)).xy;
    vec2 d = texture(uCurl, c + vec2(0.0, uGrid.y)).xy, e = texture(uCurl, c + uGrid.xy).xy;
    float w = 0.25 * (a.x + b.x + d.x + e.x);
    vec2 eta = 0.5 * vec2(b.y + e.y - a.y - d.y, d.y + e.y - a.y - b.y);
    vec2 n = eta / (length(eta) + 0.004);        // the floor keeps grid noise from being amplified
    return w * vec2(n.y, -n.x);
}
// the acceleration at point p from the speakers, the turbulence and the breeze
vec2 accel(vec2 p) {
    vec2 f = uSpkLDir.xy * uSpkL.w * blob(p, uSpkL, uGrid.z) + uSpkRDir.xy * uSpkR.w * blob(p, uSpkR, uGrid.z);
    f += (texture(uCurlNoise, p * vec2(uGrid.z, 1.0) * uNoise.z + uNoise.xy).rg - 0.5) * 2.0 * uLimits.y;
    float shear = 0.55 + 0.45 * sin(p.y * 5.0 + uNoise.w) + 0.25 * sin(p.x * 7.0 - uNoise.w * 1.7);
    f.x += uLimits.z * shear;
    return f;
}
// everything that pulls the velocity at point p toward another velocity
vec2 coupled(vec2 vel, vec2 p, float dt) {
    vel = mix(vel, uBeakJet.xy, blob(p, uBeak, uGrid.z) * uBeakJet.z * (1.0 - exp(-14.0 * dt)));
    vel = mix(vel, solidVelocity(uObstacle, p) * uLimits.w, solidAt(uObstacle, p));
    return vel * exp(-uPhysics.w * dt);
}

void main() {
    vec2 uv = qt_TexCoord0, dx = vec2(uGrid.x, 0.0), dy = vec2(0.0, uGrid.y);
    vec2 pu = uv - 0.5 * dx, pv = uv - 0.5 * dy;      // where this texel's u and v live
    float dt = uGrid.w;
    vec4 s = texture(uVel, uv);
    float u = s.r, v = s.g, heat = s.b;

    vec2 fc = confinement(uv);
    u += uPhysics.y * dt * 0.5 * (fc.x + confinement(uv - dx).x);
    v += uPhysics.y * dt * 0.5 * (fc.y + confinement(uv - dy).y);

    heat += dt * (blob(uv, uBeak, uGrid.z) * uBeak.w + blob(uv, uEmber, uGrid.z) * uEmber.w);
    v -= uPhysics.x * texture(uVel, pv).b * dt;       // buoyancy (v is down)
    heat *= exp(-uPhysics.z * dt);

    u += accel(pu).x * dt;
    v += accel(pv).y * dt;

    u = coupled(vec2(u, texture(uVel, pu + 0.5 * dy).g), pu, dt).x;
    v = coupled(vec2(texture(uVel, pv + 0.5 * dx).r, v), pv, dt).y;

    u = clamp(u, -uLimits.x, uLimits.x);
    v = clamp(v, -uLimits.x, uLimits.x);
    if (uv.x < uGrid.x) u = 0.0;                      // the left wall's own face
    fragColor = mix(vec4(u, v, heat, abs(fc.x) + abs(fc.y)), vec4(0.0), uStep.z);
}
