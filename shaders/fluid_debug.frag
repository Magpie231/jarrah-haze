#version 450
// Solver state for tools/snap-stage.sh --debug: density, or |divergence| before and after the
// projection (left half / right half would hide the windows, so: r = before, g = after).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uGrid;
    vec4 uScale;        // x divergence gain, y density gain, z 1 = divergence view
};
layout(binding = 1) uniform sampler2D uVel;
layout(binding = 2) uniform sampler2D uForced;
layout(binding = 3) uniform sampler2D uDensity;
layout(binding = 4) uniform sampler2D uObstacle;
//#include fluid

void main() {
    vec2 uv = qt_TexCoord0;
    float solid = solidAt(uObstacle, uv);
    if (uScale.z > 0.5) {
        // inside and against a window the faces are prescribed, not projected: not counted
        float open = step(3.5, dot(faces(uObstacle, uv, uGrid), vec4(1.0)) + (uv.x < uGrid.x || uv.x > 1.0 - uGrid.x || uv.y > 1.0 - uGrid.y ? 1.0 : 0.0));
        fragColor = vec4(abs(divergence(uForced, uv, uGrid)) * uScale.x * open, abs(divergence(uVel, uv, uGrid)) * uScale.x * open, solid, 1.0);
    } else {
        vec3 d = texture(uDensity, uv).rgb;
        fragColor = vec4(d.r * uScale.y, d.g * uScale.y, solid, 1.0);
    }
}
