// ---- relit inked plate (shared by plate_ink_lit, couch_speakers, magpie_morph) ---------------
// Flat gouache lighting only: wrapped diffuse from the key light, sky / laterite hemisphere
// fill, dappled canopy gobo, TAM cross-hatching in the shadow wells, the 1-bounce ember rim and
// aerial fog. No specular term anywhere (CONTRACT ban list item 5). The ink line is composited
// last and unlit, so it stays as sharp as the texture.
//   a    premultiplied albedo            aux  normal x, normal y, ink
//   sd   signed distance (0.5 = edge), depth        cuv  canvas uv
float tamTone(vec2 cuv, float tone) {
    vec2 tuv = cuv * vec2(uPlate.w, 1.0) * uGround.w;
    vec3 a = texture(uTamA, tuv).rgb, b = texture(uTamB, tuv).rgb;
    float lvl = clamp((tone - 0.10) / 0.90, 0.0, 1.0) * 6.0;      // the lightest tenth of the range is bare paper
    float h = mix(1.0, a.r, clamp(lvl, 0.0, 1.0));
    h *= mix(1.0, a.g, clamp(lvl - 1.0, 0.0, 1.0));
    h *= mix(1.0, a.b, clamp(lvl - 2.0, 0.0, 1.0));
    h *= mix(1.0, b.r, clamp(lvl - 3.0, 0.0, 1.0));
    h *= mix(1.0, b.g, clamp(lvl - 4.0, 0.0, 1.0));
    h *= mix(1.0, b.b, clamp(lvl - 5.0, 0.0, 1.0));
    return h;
}
float goboFrame(vec2 uv, float frame) {
    vec2 cell = vec2(mod(frame, uGoboAtlas.x), floor(frame / uGoboAtlas.x));
    return texture(uGoboTex, (cell + clamp(fract(uv), uGoboAtlas.z, 1.0 - uGoboAtlas.z)) / uGoboAtlas.xy).r;
}
vec4 shade(vec4 a, vec3 aux, vec2 sd, vec2 cuv) {
    if (a.a < 0.003)
        return vec4(0.0);
    vec3 base = toLinear(clamp(a.rgb / a.a, 0.0, 1.0));
    vec3 n = vec3(aux.xy * 2.0 - 1.0, 0.0);
    n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.05));
    n = normalize(n);

    // canopy gobo: Astra's looping atlas (R = transmission, UV wraps inside each cell), two
    // consecutive frames cross-faded so the 4 fps loop moves continuously
    vec2 guv = cuv * vec2(uPlate.w, 1.0) * uGobo.z + uGobo.xy;
    float frames = uGoboAtlas.x * uGoboAtlas.y, f0 = floor(uGobo.w);
    float gobo = mix(goboFrame(guv, f0), goboFrame(guv, mod(f0 + 1.0, frames)), fract(uGobo.w));
    gobo = mix(1.0, gobo, uPlate.x * uSun.w);

    float wrap = clamp(dot(n, normalize(uSun.xyz)) * 0.5 + 0.5, 0.0, 1.0);
    float direct = wrap * gobo;
    vec3 fill = uSkyAmbient.rgb * (0.6 + 0.4 * n.y) + uGround.rgb * (0.5 - 0.5 * n.y);
    vec3 light = uSunColor.rgb * direct + fill;

    // 1-bounce ember spill: falls off with distance, favours surfaces facing the cone and the
    // silhouette rim (the signed distance field)
    vec2 de = (uEmber.xy - cuv) * vec2(uPlate.w, 1.0);
    float reach = uEmber.z * uPlate.w;
    float fall = clamp(1.0 - length(de) / reach, 0.0, 1.0);
    fall *= fall;
    float facing = clamp(dot(n, normalize(vec3(de.x, -de.y, 0.22 * reach))) * 0.5 + 0.5, 0.0, 1.0);
    float rim = 1.0 - smoothstep(0.5, 0.62, sd.x);
    float spill = uEmber.w * fall * (0.25 + 0.75 * facing) * (0.45 + 0.55 * rim);
    light += EMBER_RGB * spill * 2.4;

    // shadow wells: hatch density follows how little key light the surface gets, and the ember
    // burns the hatching away where it lands
    float well = uSunColor.w * (1.0 - smoothstep(0.18, 0.80, direct)) * (1.0 - clamp(spill * 1.6, 0.0, 1.0));
    vec3 c = base * light * mix(1.0, tamTone(cuv, well), 0.86);

    float grain = texture(uPaper, cuv * vec2(uPlate.w, 1.0) * 4.2).g;
    c *= 0.94 + 0.12 * grain;
    c = mix(c, INK_RGB + fill * 0.012, aux.z * 0.94);
    c = mix(c, uFog.rgb, uSkyAmbient.w);
    return vec4(c, 1.0) * a.a;
}
