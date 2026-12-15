// ---- shared by the colour passes (spliced in by build.sh) -----------------------------------
// Scene-referred linear light in RGBA16F targets, premultiplied alpha. Canvas uv: (0, 0) top
// left, v down (CONTRACT.md section 3.1); every pass is a Qt Quick ShaderEffect, whose
// qt_TexCoord0 already has that origin on every backend, so no pass reads gl_FragCoord.
vec3 toLinear(vec3 c) {
    return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}
vec3 toDisplay(vec3 c) {
    c = max(c, vec3(0.0));
    return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float hash21(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}
vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy);
}
const vec3 EMBER_RGB = vec3(1.0, 0.36, 0.07);      // cone-piece orange, scene-linear
const vec3 INK_RGB = vec3(0.010, 0.009, 0.012);
