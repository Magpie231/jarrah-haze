#version 450
// Pass 3 — smoke density: MacCormack corrector through the freshly projected velocity, then
// sources and sinks.
//   r  cool haze: ground mist over the clearing, dust puffed off the speaker cones
//   g  warm smoke: the beak exhale and the cone's own wisp
//   b  age tracer
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uStep;         // x tick, z reset
    vec4 uBeak;         // xy nozzle (uv), z radius (heights), w smoke rate (1/s)
    vec4 uEmber;        // xy cone (uv), z radius (heights), w smoke rate (1/s)
    vec4 uSpkL;         // xy cone centre (uv), z radius (heights), w dust rate (1/s)
    vec4 uSpkR;
    vec4 uHaze;         // x band centre v, y band half height (v), z rate (1/s), w ceiling density
    vec4 uFade;         // x cool dissipation (1/s), y warm dissipation (1/s), z top sink start (v)
};
layout(binding = 1) uniform sampler2D uField;     // density before advection
layout(binding = 2) uniform sampler2D uHat;       // predictor
layout(binding = 3) uniform sampler2D uVel;       // this tick's velocity
layout(binding = 4) uniform sampler2D uObstacle;
layout(binding = 5) uniform sampler2D uCurlNoise;
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0;
    float dt = uGrid.w;
    vec4 d = max(maccormack(uField, uHat, uv, travel(velocityAt(uVel, uv, uGrid), uGrid), uGrid), vec4(0.0));

    float warm = blob(uv, uBeak, uGrid.z) * uBeak.w + blob(uv, uEmber, uGrid.z) * uEmber.w;
    float band = exp(-pow((uv.y - uHaze.x) / uHaze.y, 2.0)) * smoothstep(0.02, 0.30, min(uv.x, 1.0 - uv.x));
    // mist pools unevenly: Astra's curl field, slowly drifting, decides where
    band *= smoothstep(0.38, 0.62, texture(uCurlNoise, uv * vec2(uGrid.z, 1.0) * 0.9 + vec2(uStep.y * 0.004, 0.0)).r) * 1.6;
    float cool = blob(uv, uSpkL, uGrid.z) * uSpkL.w + blob(uv, uSpkR, uGrid.z) * uSpkR.w
               + band * uHaze.z * max(0.0, 1.0 - d.r / max(uHaze.w, 1e-3));
    d.r += cool * dt;
    d.g += warm * dt;
    d.b = mix(d.b + dt * 0.2, 0.0, clamp(warm * dt * 4.0, 0.0, 1.0));

    // the sky stays sky: smoke thins out toward the top edge; the side edges are open
    float top = 1.0 - smoothstep(0.0, uFade.z, uv.y);
    float wall = 1.0 - smoothstep(0.0, 0.06, min(uv.x, 1.0 - uv.x));
    float sink = 6.0 * max(top * top, wall) + 40.0 * solidAt(uObstacle, uv);
    d.r *= exp(-(uFade.x + sink) * dt);
    d.g *= exp(-(uFade.y + sink) * dt);
    d = min(d, vec4(4.0, 4.0, 1.0, 1.0));
    fragColor = mix(vec4(d.rgb, 1.0), vec4(0.0, 0.0, 0.0, 1.0), uStep.z);
}
