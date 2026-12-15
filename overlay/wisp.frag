#version 300 es
// jarrah-haze wisp overlay — CONTRACT.md 5.3.3 (2).
//
// p is the pixel centre in output pixels, top-left origin. Two distances decide everything:
//   dc  distance to the union of the windows' CLIENT rects (the interior, below the titlebar)
//   s   distance to the union of the windows' FRAME rects
// p inside any client rect            -> exactly vec4(0): written by an early return, no arithmetic
// s >= HALO (96 px)                   -> exactly vec4(0), likewise
// otherwise (border halo, titlebar)   -> wisps under a mask that is 0 at the client edge, rises
//                                        over 28 px (so the titlebar lip only curls), and falls
//                                        to 0 at 96 px
// The colour is premultiplied.
precision highp float;
#define MAX_WINDOWS 16
#define HALO 96.0
uniform vec2 uRes;
uniform float uTime;
uniform int uCount;
uniform vec4 uFrame[MAX_WINDOWS];       // x0, y0, x1, y1 in pixels
uniform vec4 uClient[MAX_WINDOWS];
uniform float uSpeed[MAX_WINDOWS];      // 0..1, how fast the window is being dragged
out vec4 fragColor;

float box(vec2 p, vec4 r) {
    vec2 d = max(r.xy - p, p - r.zw);
    return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}
float hash(vec2 p) {
    p = fract(p * vec2(0.1031, 0.1030));
    p += dot(p, p.yx + 33.33);
    return fract((p.x + p.y) * p.x);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void main() {
    vec2 p = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
    float dc = 1e6, s = 1e6, speed = 0.0;
    for (int i = 0; i < MAX_WINDOWS; ++i) {
        if (i >= uCount) break;
        vec4 c = uClient[i];
        if (p.x > c.x && p.y > c.y && p.x < c.z && p.y < c.w) {
            fragColor = vec4(0.0);      // window interior: nothing, ever
            return;
        }
        dc = min(dc, box(p, c));
        float d = box(p, uFrame[i]);
        if (d < s) { s = d; speed = uSpeed[i]; }
    }
    if (uCount == 0 || s >= HALO || dc <= 0.0) {
        fragColor = vec4(0.0);
        return;
    }
    float mask = smoothstep(0.0, 28.0, dc) * (1.0 - smoothstep(24.0, HALO, max(s, 0.0)));

    // slow rising tendrils: two octaves of value noise, the finer one warped by the coarser
    vec2 q = p / 130.0 + vec2(0.0, uTime * 0.11);
    float a = noise(q + vec2(uTime * 0.03, 0.0));
    float b = noise(q * 2.3 + vec2(a * 1.7, uTime * 0.17));
    float v = (0.62 * a + 0.38 * b) * mask * (0.85 + 0.30 * speed);

    // Only the crests of the noise become smoke (about a third of the halo; more while the
    // window is dragged): separate tendrils, not a ring. Two flat washes and a broken ink
    // contour on the outer one, as on the wallpaper.
    float wash = 0.22 * smoothstep(0.42, 0.445, v) + 0.14 * smoothstep(0.58, 0.61, v);
    float ink = smoothstep(0.405, 0.42, v) * (1.0 - smoothstep(0.445, 0.465, v)) * step(0.35, noise(p / 5.0));
    float alpha = clamp(wash + 0.30 * ink, 0.0, 0.5);
    vec3 col = mix(vec3(0.84, 0.82, 0.88), vec3(0.11, 0.09, 0.12), ink * 0.8);
    fragColor = vec4(col * alpha, alpha);
}
