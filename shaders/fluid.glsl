// ---- shared by the fluid_*.frag solver passes -----------------------------------------------
// Grid: square cells over the 16:9 canvas (default 480x270, from fluid_calibration.json), uv with
// v down. Velocity is in canvas heights per second (x right, y down).
//
// The velocity is STAGGERED (a MAC grid, Harlow & Welch 1965): texel (i, j) holds
//   r  u on the cell's LEFT face      g  v on the cell's TOP face
//   b  heat at the cell centre        a  |vorticity force| (unused by the renderer)
// With face velocities the divergence of a cell and the pressure gradient across a face are both
// compact differences, so the Jacobi-solved pressure projects the divergence out; on a collocated
// grid the two stencils disagree and a checkerboard of divergence survives any iteration count.
//   pressure texture  r = pressure at the cell centre (cell size and dt folded into the units)
//   density texture   r = cool haze, g = warm exhaled / cone smoke, b = age      (cell centres)
//   obstacle texture  r = solid (an open KWin window on DP-1), g, b = that window's velocity,
//                     0.5 + v / 8 (canvas heights / s)

// uGrid: x, y cell size in uv; z aspect; w dt
vec2 travel(vec2 vel, vec4 grid) { return vec2(vel.x / grid.z, vel.y) * grid.w; }

// the full velocity vector at any point: each component read on its own lattice
vec2 velocityAt(sampler2D v, vec2 uv, vec4 grid) {
    return vec2(texture(v, uv + vec2(0.5 * grid.x, 0.0)).r, texture(v, uv + vec2(0.0, 0.5 * grid.y)).g);
}

// MacCormack (Selle et al. 2008), given phiHat = phi(x - d), the semi-Lagrangian predictor:
//   phiNew = phiHat + (phi - phiHat(x + d)) / 2
// clamped to the range of the four cells the predictor interpolated from, which is what keeps it
// unconditionally stable while the wisps stay sharp.
vec4 maccormack(sampler2D field, sampler2D hat, vec2 uv, vec2 d, vec4 grid) {
    vec4 corrected = texture(hat, uv) + 0.5 * (texture(field, uv) - texture(hat, uv + d));
    vec2 base = (floor((uv - d) / grid.xy - 0.5) + 0.5) * grid.xy;
    vec4 qa = texture(field, base), qb = texture(field, base + vec2(grid.x, 0.0));
    vec4 qc = texture(field, base + vec2(0.0, grid.y)), qe = texture(field, base + grid.xy);
    return clamp(corrected, min(min(qa, qb), min(qc, qe)), max(max(qa, qb), max(qc, qe)));
}

float solidAt(sampler2D obstacle, vec2 uv) { return step(0.5, texture(obstacle, uv).r); }
vec2 solidVelocity(sampler2D obstacle, vec2 uv) { return (texture(obstacle, uv).gb - 0.5) * 8.0; }

// Face openness around a cell, x left, y right, z top, w bottom. The left, right and floor walls
// are closed (0); the ceiling is open (1, with p = 0 beyond it); a face that touches a window
// cell is closed: windows are solid, no-slip obstacles.
vec4 faces(sampler2D obstacle, vec2 uv, vec4 grid) {
    float c = solidAt(obstacle, uv);
    vec4 w = 1.0 - max(vec4(c), vec4(solidAt(obstacle, uv - vec2(grid.x, 0.0)), solidAt(obstacle, uv + vec2(grid.x, 0.0)),
                                     solidAt(obstacle, uv - vec2(0.0, grid.y)), solidAt(obstacle, uv + vec2(0.0, grid.y))));
    if (uv.x < grid.x) w.x = 0.0;
    if (uv.x > 1.0 - grid.x) w.y = 0.0;
    if (uv.y > 1.0 - grid.y) w.w = 0.0;
    return w;
}

// Divergence of a cell from its four face velocities (the right and floor walls carry none).
float divergence(sampler2D v, vec2 uv, vec4 grid) {
    vec2 c = texture(v, uv).rg;
    float r = uv.x > 1.0 - grid.x ? 0.0 : texture(v, uv + vec2(grid.x, 0.0)).r;
    float b = uv.y > 1.0 - grid.y ? 0.0 : texture(v, uv + vec2(0.0, grid.y)).g;
    return r - c.r + b - c.g;
}

float blob(vec2 p, vec4 e, float aspect) {
    vec2 d = (p - e.xy) * vec2(aspect, 1.0);
    return exp(-dot(d, d) / (e.z * e.z));
}
