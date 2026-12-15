#version 450
// Pass 0 — the SW WA sky: the Hosek-Wilkie zenith-to-horizon wash of sw_wa_solar_lut_24h at this
// hour, a low-sun glow on
// the sun's side of the horizon, and at night the southern sky as seen from 33.5 S.
//
// Projection (the same one cues.js uses to place the named stars): the camera looks due south;
// the sky band above the scarp ridge (v < uDome.x) is a compressed dome,
//   altitude = (1 - v / horizon_v) x uDome.y        azimuth = 180 deg + (u - 0.5) x uDome.z
// The seven named stars (Crux alpha, beta, gamma, delta, epsilon and the Pointers, alpha and
// beta Centauri) arrive already projected from their catalogue RA / Dec at the local sidereal
// time. The faint field is a hash on the celestial sphere: each fragment's direction is turned
// back into a fixed-star direction (hour angle -> right ascension), so the field wheels about
// the south celestial pole with the named stars. Stars are comic stipple: hard little dots, no
// glow, no bloom.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uLutInfo;      // x LUT u for this hour, y LUT decode scale
    vec4 uZenith;       // rgb (fallback tint, unused when the LUT is bound), w star visibility
    vec4 uHorizon;      // rgb, w canvas aspect
    vec4 uGlow;         // rgb low-sun glow, w its centre u (may be off canvas)
    vec4 uDome;         // x horizon v, y altitude span (rad), z azimuth span (rad), w local sidereal angle (rad)
    vec4 uSite;         // x sin(latitude), y cos(latitude), z canvas height (px), w time (s)
    vec4 uStar0;        // xy canvas uv, z brightness 0..1, w radius (px at 2160)
    vec4 uStar1;
    vec4 uStar2;
    vec4 uStar3;
    vec4 uStar4;
    vec4 uStar5;
    vec4 uStar6;
};
layout(binding = 1) uniform sampler2D uPaper;
layout(binding = 2) uniform sampler2D uLut;       // sw_wa_solar_lut_24h: x hour (two columns of wrap padding), y zenith (top) to horizon
//#include common

float dotStar(vec2 uv, vec4 s) {
    vec2 d = (uv - s.xy) * vec2(uHorizon.w, 1.0) * uSite.z;
    float r = s.w * uSite.z / 2160.0;
    // a hard dot with a four-point nib flick
    float core = 1.0 - smoothstep(r - 0.6, r + 0.6, length(d));
    float flick = (1.0 - smoothstep(0.0, r * 0.45, min(abs(d.x), abs(d.y)))) * (1.0 - smoothstep(r, r * 3.2, length(d)));
    return s.z * max(core, flick * 0.8);
}

float field(vec3 e) {
    vec3 a = abs(e);
    vec2 f; float face;
    if (a.z >= a.x && a.z >= a.y) { f = e.xy / a.z; face = e.z > 0.0 ? 0.0 : 1.0; }
    else if (a.x >= a.y) { f = e.yz / a.x; face = e.x > 0.0 ? 2.0 : 3.0; }
    else { f = e.xz / a.y; face = e.y > 0.0 ? 4.0 : 5.0; }
    const float CELLS = 44.0;
    vec2 g = f * CELLS, cell = floor(g);
    vec2 h = hash22(cell + face * 71.0);
    float mag = hash21(cell * 1.7 + face * 13.0 + 5.0);
    float present = step(0.62, mag);                 // ~38 % of cells carry a star
    vec2 c = cell + 0.2 + 0.6 * h;
    float size = mix(0.035, 0.085, pow((mag - 0.62) / 0.38, 3.0));
    return present * (1.0 - smoothstep(size * 0.7, size, length(g - c))) * mix(0.35, 1.0, (mag - 0.62) / 0.38);
}

void main() {
    vec2 uv = qt_TexCoord0;
    float up = clamp(1.0 - uv.y / uDome.x, 0.0, 1.0);          // 0 at the ridge, 1 at the top edge
    // Astra's Hosek-Wilkie strip for this hour, horizon to zenith; stored gamma 2.2 of linear / scale
    vec3 c = pow(texture(uLut, vec2(uLutInfo.x, 1.0 - clamp(up, 0.01, 0.99))).rgb, vec3(2.2)) * uLutInfo.y;
    float du = (uv.x - uGlow.w) * uHorizon.w;
    c += uGlow.rgb * exp(-du * du / 0.55) * pow(1.0 - up, 2.6);
    // gouache wash: the pigment pools unevenly, in two soft steps rather than a clean gradient
    vec3 pap = texture(uPaper, uv * vec2(uHorizon.w, 1.0) * 1.3).rgb;
    c *= 0.93 + 0.14 * pap.g;
    // under the clearing's ground line nothing of the sky may show through holes in a plate: shadowed earth
    c = mix(c, uHorizon.rgb * vec3(0.05, 0.03, 0.025), smoothstep(uDome.x + 0.25, uDome.x + 0.33, uv.y));

    if (uZenith.w > 0.004 && uv.y < uDome.x) {
        float alt = up * uDome.y, az = 3.14159265 + (uv.x - 0.5) * uDome.z;
        float ca = cos(alt);
        float east = ca * sin(az), north = ca * cos(az), zen = sin(alt);
        // local (E, N, U) -> equatorial at hour angle H -> fixed stars at right ascension LST - H
        float x = zen * uSite.y - north * uSite.x, y = -east, z = zen * uSite.x + north * uSite.y;
        float cl = cos(uDome.w), sl = sin(uDome.w);
        float stars = field(vec3(cl * x + sl * y, sl * x - cl * y, z)) * 0.55;
        stars = max(stars, dotStar(uv, uStar0));
        stars = max(stars, dotStar(uv, uStar1));
        stars = max(stars, dotStar(uv, uStar2));
        stars = max(stars, dotStar(uv, uStar3));
        stars = max(stars, dotStar(uv, uStar4));
        stars = max(stars, dotStar(uv, uStar5));
        stars = max(stars, dotStar(uv, uStar6));
        // extinction toward the horizon haze
        c += vec3(0.95, 0.97, 1.0) * stars * uZenith.w * smoothstep(0.02, 0.22, up) * 0.9;
    }
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
