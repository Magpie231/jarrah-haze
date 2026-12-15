#version 450
// DP-2 / HDMI-A-1 — the bush edge extension. One pass straight to the window: no solver, no
// layers, no overlay. A dark inked plate (Astra's side plate when delivered; until then a crop
// of the mid-ground jarrah plate) over the same sky wash, both under the hero's exact
// solar_params_24h tint, with a slow canopy breeze in the upper foliage. It falls away into
// darkness on the side far from the hero display.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uSrc;          // source rect inside the plate texture (uv): x, y, w, h
    vec4 uTint;         // rgb side_monitor_tint_rgb, w plate darkness (0..1 multiplier)
    vec4 uZenith;       // rgb, w star visibility
    vec4 uHorizon;      // rgb, w horizon v on this screen
    vec4 uSide;         // x hero direction (+1: hero to the right), y breeze phase, z sway (uv), w dither frame
    vec4 uPixels;       // xy size (px), z TAM shadow strength
};
layout(binding = 1) uniform sampler2D uAlbedo;
layout(binding = 2) uniform sampler2D uAux;
layout(binding = 3) uniform sampler2D uPaper;
layout(binding = 4) uniform sampler2D uBlue;
//#include common

void main() {
    vec2 uv = qt_TexCoord0;
    vec2 px = uv * uPixels.xy;
    float up = clamp(1.0 - uv.y / uHorizon.w, 0.0, 1.0);
    vec3 sky = mix(uHorizon.rgb, uZenith.rgb, pow(up, 0.62)) * (0.93 + 0.14 * texture(uPaper, px / 900.0).g);

    vec2 tc = uv;
    float hang = clamp(1.0 - uv.y / 0.5, 0.0, 1.0);
    tc.x += uSide.z * hang * hang * (sin(uSide.y + uv.x * 9.0) + 0.5 * sin(uSide.y * 1.7 + uv.y * 13.0));
    tc = uSrc.xy + clamp(tc, 0.0, 1.0) * uSrc.zw;
    vec4 a = texture(uAlbedo, tc);
    float ink = texture(uAux, tc).b;
    vec3 base = a.a > 0.003 ? toLinear(clamp(a.rgb / a.a, 0.0, 1.0)) : vec3(0.0);
    vec3 plate = base * uTint.rgb * uTint.w;
    plate = mix(plate, INK_RGB, ink * 0.94);
    vec3 c = mix(sky, plate, a.a);

    // away from the hero the bush closes in
    float far = uSide.x > 0.0 ? 1.0 - uv.x : uv.x;
    c *= mix(0.30, 1.0, smoothstep(1.0, 0.0, far));

    // the same finishing as the hero, cheap: Reinhard-ish shoulder, grain, dither
    c = c / (1.0 + c);
    c = pow(c, vec3(1.0 / 2.2));
    c *= 1.0 + (texture(uPaper, px / 512.0).r - 0.5) * 0.10;
    float n1 = texture(uBlue, px / 512.0 + vec2(uSide.w, uSide.w * 0.618)).r;
    float n2 = texture(uBlue, px / 512.0 + vec2(0.5 + uSide.w * 0.382, 0.25 + uSide.w)).r;
    c += (n1 - n2) / 255.0;
    fragColor = vec4(c, 1.0) * qt_Opacity;
}
