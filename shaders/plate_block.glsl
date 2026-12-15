    vec4 uRect;         // this plate's crop on the canvas: x, y, w, h (uv)
    vec4 uSun;          // xyz key-light direction (view space: +X right, +Y up, +Z to viewer), w gobo strength
    vec4 uSunColor;     // rgb key light, w TAM shadow strength
    vec4 uSkyAmbient;   // rgb sky fill, w aerial fog amount of this plate
    vec4 uGround;       // rgb laterite bounce, w TAM tile scale (tiles across the canvas height)
    vec4 uFog;          // rgb fog tint, w time (s)
    vec4 uEmber;        // xy ember (canvas uv), z reach (u), w intensity x ember_spill_gain
    vec4 uPlate;        // x gobo weight, y sway amplitude (u), z breeze phase, w canvas aspect
    vec4 uGobo;         // xy gobo scroll, z gobo scale (tiles across the canvas height), w atlas frame (fractional)
    vec4 uGoboAtlas;    // x columns, y rows, z half a texel as a fraction of a cell
