.pragma library
.import "build/meta.js" as Data

// CUES(timeOfDay, t, fft) -> CueState                                   (CONTRACT.md 5.3.1)
//
// The one function every animated value comes from. It is pure: no clock, no state, no
// randomness; the same three arguments give the same CueState, which is what lets
// tools/snap-stage.sh render any moment as a still and the live wallpaper show the same thing.
//   timeOfDay   local solar hour, [0, 24)
//   t           monotonic seconds
//   fft         16 bands 0..1 from the Audacious daemon (all 0 unless Audacious is playing), or
//               { bands, sub_bass, nod_env, high_sparkle } to use the daemon's own envelopes
// Data.meta carries what the function reads besides its arguments, all of it constant: the
// CONTRACT.md section 3 anchor table, the 24 hourly solar_params_24h records and the fluid
// calibration (see plasma/tools/pack-assets.py).

var meta = Data.meta
var A = meta.anchors
var SITE = { lat: -33.5, lon: 115.6 }

// The sesh cycle, seconds within CYCLE: lean in and rip, hold, exhale, settle.
var CYCLE = 70
var INHALE = [53.0, 60.6]
var EXHALE = [61.0, 67.0]

// Sky dome projection shared with sky_sw_wa.frag: the camera looks due south.
var DOME = { altSpan: 78 * Math.PI / 180, azSpan: 120 * Math.PI / 180 }

// Crux and the Pointers: [name, RA (h), Dec (deg), visual magnitude], J2000
var STARS = [
    ["Acrux", 12.4433, -63.0991, 0.77], ["Mimosa", 12.7953, -59.6888, 1.25], ["Gacrux", 12.5194, -57.1132, 1.59],
    ["Imai", 12.2524, -58.7489, 2.79], ["Ginan", 12.3560, -60.4011, 3.59],
    ["Rigil Kentaurus", 14.6600, -60.8339, -0.27], ["Hadar", 14.0637, -60.3730, 0.61]
]

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)) }
function mix(a, b, f) { return a + (b - a) * f }
function mix3(a, b, f) { return [mix(a[0], b[0], f), mix(a[1], b[1], f), mix(a[2], b[2], f)] }
function ramp(a, b, x) { const f = clamp((x - a) / (b - a), 0, 1); return f * f * (3 - 2 * f) }
function norm3(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l] }
function mean(a, from, to) { let s = 0; for (let i = from; i <= to; ++i) s += a[i] || 0; return s / (to - from + 1) }
// deterministic value noise in time, 0..1
function hash(n) { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s) }
function noise(x) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return mix(hash(i), hash(i + 1), u) }

// the live clock: mean local solar hour at the site's longitude
function solarHourNow(msSinceEpoch) {
    return ((msSinceEpoch / 3600000 + SITE.lon / 15) % 24 + 24) % 24
}

// solar_params_24h, interpolated continuously between its hourly records
function solar(timeOfDay) {
    const h = ((timeOfDay % 24) + 24) % 24, i = Math.floor(h), f = h - i
    const a = meta.solar[i % 24], b = meta.solar[(i + 1) % 24], o = {}
    for (const k in a) {
        if (k === "hour") continue
        o[k] = typeof a[k] === "number" ? mix(a[k], b[k], f) : mix3(a[k], b[k], f)
    }
    o.sun_dir = norm3(o.sun_dir)
    return o
}

// catalogue star -> canvas uv under the dome projection, or null when it is out of the band
function projectStar(raHours, decDeg, lstHours, horizonV) {
    const phi = SITE.lat * Math.PI / 180, dec = decDeg * Math.PI / 180
    const H = (lstHours - raHours) * 15 * Math.PI / 180
    const sinAlt = Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.cos(H)
    const alt = Math.asin(clamp(sinAlt, -1, 1))
    const az = Math.atan2(-Math.cos(dec) * Math.sin(H), Math.sin(dec) * Math.cos(phi) - Math.cos(dec) * Math.sin(phi) * Math.cos(H))
    let d = az - Math.PI                       // from due south
    d = Math.atan2(Math.sin(d), Math.cos(d))
    return { u: 0.5 + d / DOME.azSpan, v: horizonV * (1 - alt / DOME.altSpan), alt: alt }
}

function bands(fft) {
    // (a list handed over from C++ or Python is array-like without being an Array)
    const list = !!fft && fft.length !== undefined
    const b = list ? fft : (fft && fft.bands) || []
    const o = { bands: [] }
    for (let i = 0; i < 16; ++i) o.bands.push(clamp(b[i] || 0, 0, 1))
    const given = fft && !list ? fft : {}
    o.sub = given.sub_bass !== undefined ? clamp(given.sub_bass, 0, 1) : mean(o.bands, 0, 2)
    o.nod = given.nod_env !== undefined ? clamp(given.nod_env, 0, 1) : mean(o.bands, 0, 3)
    o.sparkle = given.high_sparkle !== undefined ? clamp(given.high_sparkle, 0, 1) : mean(o.bands, 6, 15)
    return o
}

// one wildlife cameo: active for `span` seconds out of every `period`, offset by `phase`
function cameo(t, period, span, phase) {
    const x = ((t + phase) % period + period) % period
    return x < span ? x / span : -1
}

function at(timeOfDay, t, fft) {
    const s = solar(timeOfDay), f = bands(fft)
    const aspect = A.canvas.width / A.canvas.height
    const dayness = ramp(-3, 12, s.sun_elevation_deg)
    const night = s.star_visibility
    const morning = ((timeOfDay % 24) + 24) % 24 < 12

    // ---- light
    const sunUp = ramp(-5, 4, s.sun_elevation_deg)
    const moon = norm3([-0.46, 0.62, 0.64])
    const key = norm3(mix3(moon, [s.sun_dir[0], Math.max(s.sun_dir[1], 0.04), s.sun_dir[2]], sunUp))
    const moonColor = [0.085 * night, 0.115 * night, 0.20 * night]
    const keyColor = [s.sun_color_linear[0] + moonColor[0], s.sun_color_linear[1] + moonColor[1], s.sun_color_linear[2] + moonColor[2]]
    const fill = mix3(s.sky_zenith_linear, s.sky_horizon_linear, 0.35).map(v => v * 0.62 + 0.004)
    const lowSun = ramp(-8, 1, s.sun_elevation_deg) * (1 - ramp(6, 22, s.sun_elevation_deg))
    // the sun's azimuth from due south, as a canvas u (west is right when looking south)
    const sunAz = Math.atan2(s.sun_dir[0], -s.sun_dir[2])
    const glowU = clamp(0.5 + sunAz / DOME.azSpan, -0.6, 1.6)

    // ---- sky: sidereal time for an equinox sun (RA 0 h on the meridian at solar noon)
    const lst = ((timeOfDay + 12) % 24 + 24) % 24
    const horizonV = A.horizon.darling_scarp_ridge_v
    const stars = STARS.map(st => {
        const p = projectStar(st[1], st[2], lst, horizonV)
        const bright = clamp(1.0 - (st[3] + 0.3) * 0.17, 0.35, 1)
        return [p.u, p.v, p.alt > 0.01 ? bright : 0, 2.2 + 3.2 * bright]
    })

    // ---- the sesh cycle
    const ph = ((t % CYCLE) + CYCLE) % CYCLE
    const inhale = ramp(INHALE[0], INHALE[0] + 1.2, ph) * (1 - ramp(INHALE[1] - 0.4, INHALE[1] + 0.6, ph))
    const exhale = ramp(EXHALE[0] - 0.4, EXHALE[0] + 0.6, ph) * (1 - ramp(EXHALE[1] - 0.5, EXHALE[1] + 1.5, ph))
    const jet = ramp(EXHALE[0], EXHALE[0] + 0.4, ph) * (1 - ramp(EXHALE[1] - 1.5, EXHALE[1], ph))
    const milk = ph < INHALE[1] + 0.5 ? ramp(INHALE[0] + 0.5, INHALE[1] - 0.5, ph)
                                      : Math.exp(-(ph - INHALE[1] - 0.5) / 4.0)
    const bubbles = ramp(INHALE[0] + 0.3, INHALE[0] + 1.0, ph) * (1 - ramp(INHALE[1] - 0.2, INHALE[1] + 4.6, ph))
    const sinceHit = ph >= INHALE[1] ? ph - INHALE[1] : ph + CYCLE - INHALE[1]
    const hit = Math.max(ramp(INHALE[0] + 0.2, INHALE[0] + 1.5, ph) * (ph < INHALE[1] ? 1 : 0), Math.exp(-sinceHit / 9))
    const flicker = 0.86 + 0.14 * noise(t * 7.3) + f.sparkle * 0.55 * noise(t * 23.0 + 9)
    const ember = clamp(Math.max(0.16, hit) * flicker, 0, 1.6)

    // ---- magpie
    const hasNod = !!meta.plates.magpie_head_nod_down, hasRip = !!meta.plates.magpie_rip_inhale
    const beat = 0.5 + 0.5 * Math.sin(2 * Math.PI * 1.9 * t)
    const nod = f.nod * beat
    const idleSway = 0.012 * Math.sin(0.41 * t) + 0.006 * Math.sin(1.07 * t + 1.3)
    const blinkPh = (t % 6.7) / 0.22
    const blink = blinkPh < 1 ? Math.sin(Math.PI * blinkPh) : 0
    let poseB = "magpie_exhale", poseW = exhale
    if (hasRip && inhale > exhale) { poseB = "magpie_rip_inhale"; poseW = inhale }
    else if (hasNod && nod > Math.max(inhale, exhale)) { poseB = "magpie_head_nod_down"; poseW = nod }
    const magpie = {
        poseB: poseB, poseWeight: poseW,
        // rigid warps standing in for plates that are not delivered yet (0 once they are)
        nodAngle: idleSway + (hasNod ? 0 : 0.085 * nod) + (hasRip ? 0 : 0.11 * inhale),
        talonAngle: 0.09 * f.nod * Math.pow(Math.max(0, Math.sin(2 * Math.PI * 1.9 * t + 1.0)), 3),
        blink: blink, idle: 1 - poseW, nod: nod, rip: inhale, exhale: exhale
    }

    // ---- speakers: the cone rides the sub-bass, always visibly off rest while it plays
    const pump = 0.55 + 0.45 * Math.sin(2 * Math.PI * 23 * t)
    const speakers = { left: f.sub * pump, right: f.sub * (0.55 + 0.45 * Math.sin(2 * Math.PI * 23 * t + 0.6)), level: f.sub }

    // ---- wildlife: ids on stage, each with a normalised progress
    const z = A.wildlife_zones
    const day = s.sun_elevation_deg > 2, dark = night > 0.5
    const wildlife = {}
    function stage(id, p, x, y, h, flip, light) { wildlife[id] = { active: p >= 0, progress: Math.max(0, p), x: x, y: y, h: h, flip: flip, light: light || 0 } }
    let p = day ? cameo(t, 150, 46, 120) : -1
    stage("roo", p, z.roo_corridor_uvwh[0] + z.roo_corridor_uvwh[2] * p, z.roo_corridor_uvwh[1] + z.roo_corridor_uvwh[3] * (0.62 - 0.05 * Math.abs(Math.sin(p * 40))), 0.075, false)
    p = day ? cameo(t, 64, 18, 24) : -1
    stage("fairywren", p, z.fairywren_bush_uvwh[0] + z.fairywren_bush_uvwh[2] * (0.2 + 0.6 * noise(Math.floor(p * 6) + 3)),
          z.fairywren_bush_uvwh[1] + z.fairywren_bush_uvwh[3] * (0.3 + 0.4 * noise(Math.floor(p * 6) + 11)), 0.030, noise(Math.floor(p * 6)) > 0.5)
    p = day ? cameo(t, 210, 60, 190) : -1
    stage("cockatoo", p, z.cockatoo_sky_uvwh[0] + z.cockatoo_sky_uvwh[2] * (1 - p), z.cockatoo_sky_uvwh[1] + z.cockatoo_sky_uvwh[3] * (0.5 + 0.3 * Math.sin(p * 5)), 0.050, true)
    p = day ? cameo(t, 300, 120, 160) : -1
    stage("bobtail", p, z.bobtail_dirt_uvwh[0] + z.bobtail_dirt_uvwh[2] * p, z.bobtail_dirt_uvwh[1] + z.bobtail_dirt_uvwh[3] * 0.6, 0.040, false)
    p = dark ? cameo(t, 120, 7, 30) : -1
    stage("sugarglider", p, mix(z.sugarglider_arc_start_uv[0], z.sugarglider_arc_end_uv[0], p),
          mix(z.sugarglider_arc_start_uv[1], z.sugarglider_arc_end_uv[1], p) + 0.05 * p * (1 - p), 0.045, false)
    stage("frogmouth", dark ? (t % 40) / 40 : -1, z.frogmouth_perch_uv[0], z.frogmouth_perch_uv[1], 0.085, false)
    const orbit = t * (1.3 + 0.8 * f.sparkle)
    stage("moths", dark && ember > 0.3 ? (t % 1) : -1, A.bong.ember_point_uv[0] + z.moth_orbit_radius_u * Math.cos(orbit),
          A.bong.ember_point_uv[1] + z.moth_orbit_radius_u * aspect * 0.6 * Math.sin(orbit * 1.3), 0.022, Math.sin(orbit) > 0, ember)

    // ---- fluid: emitters and constants for one solver tick
    const cal = meta.fluid
    const dawnMist = morning ? lowSun : 0
    const sl = A.speakers.left_armrest, sr = A.speakers.right_armrest
    const fluid = {
        buoyancy: cal.buoyancy_y, vorticity: cal.vorticity_eps, cooling: 0.55, drag: cal.velocity_dissipation,
        speedLimit: 3.0, curlForce: 0.035 + 0.05 * f.sparkle, breeze: 0.012 + 0.02 * dawnMist, windowDrag: cal.window_drag_gain,
        // beak: nozzle, radius (heights), heat rate, smoke rate, exit velocity (heights / s)
        beak: [A.magpie.beak_exhale_nozzle_uv[0] + 0.012, A.magpie.beak_exhale_nozzle_uv[1] - 0.004, 0.030, 4.5 * jet, 7.0 * jet * cal.beak_exhale_gain],
        beakJet: [A.magpie.beak_exhale_dir_xy[0] * 0.55 * cal.beak_exhale_gain, A.magpie.beak_exhale_dir_xy[1] * 0.55 * cal.beak_exhale_gain, jet],
        // the cone: a thin wisp whenever it glows, a column during the rip
        ember: [A.bong.ember_point_uv[0], A.bong.ember_point_uv[1] - 0.012, 0.010, 1.6 * ember + 2.5 * inhale, 0.9 * ember + 2.6 * inhale],
        spkL: [sl.center_uv[0], sl.center_uv[1], sl.radius_u * aspect * 1.25, 5.0 * f.sub * cal.speaker_impulse_gain, 0.55 * f.sub],
        spkLDir: sl.impulse_dir_xy,
        spkR: [sr.center_uv[0], sr.center_uv[1], sr.radius_u * aspect * 1.25, 5.0 * f.sub * cal.speaker_impulse_gain, 0.55 * f.sub],
        spkRDir: sr.impulse_dir_xy,
        // ground mist over the clearing: heavy at dawn, a trace at night, none at noon
        haze: [A.horizon.clearing_ground_line_v + 0.05, 0.075, 0.06 * dawnMist + 0.012 * night, 0.13 * dawnMist + 0.05 * night + 0.01],
        coolFade: cal.density_dissipation * 0.45, warmFade: cal.density_dissipation, topSink: A.foreground_canopy.top_gum_leaves_max_v * 0.9,
        noiseScroll: [t * 0.013, t * 0.008], noiseScale: 1.6, breezePhase: t * 0.21
    }

    // ---- smoke look
    // (at night smoke is the palest thing in the clearing: it scatters what moon and sky there is)
    const lit = [keyColor[0] * 0.42 + fill[0] * 1.5 + 0.17 * night, keyColor[1] * 0.42 + fill[1] * 1.5 + 0.18 * night, keyColor[2] * 0.42 + fill[2] * 1.5 + 0.22 * night]
    const shadow = [fill[0] * 0.9 + 0.06 * night, fill[1] * 0.9 + 0.064 * night, fill[2] * 0.95 + 0.09 * night]

    return {
        timeOfDay: timeOfDay, t: t, fft: f.bands, aspect: aspect, solar: s, dayness: dayness,
        key: key, keyColor: keyColor, fill: fill, ground: s.ambient_ground_linear, fogTint: s.fog_tint_linear,
        fog: 0.10 + 0.22 * dawnMist + 0.06 * night,                 // aerial perspective scale for the far plates
        tam: s.tam_shadow_strength, goboStrength: 0.85 * ramp(8, 30, s.sun_elevation_deg),
        goboScroll: [t * 0.0031, t * 0.0017],
        breezePhase: t * 0.9, sway: 0.0010 + 0.0016 * f.sparkle + 0.0008 * Math.sin(t * 0.17),
        sky: { zenith: s.sky_zenith_linear, horizon: s.sky_horizon_linear, glow: mix3([0, 0, 0], s.sun_color_linear, lowSun * 0.55),
               glowU: glowU, starVisibility: night, lst: lst * 15 * Math.PI / 180, horizonV: horizonV,
               altSpan: DOME.altSpan, azSpan: DOME.azSpan, stars: stars },
        magpie: magpie, speakers: speakers,
        bong: { milk: clamp(milk, 0, 1), bubbles: bubbles, ember: ember, emberSpill: ember * s.ember_spill_gain,
                frame: t * meta.bong.bubbles.fps },
        exhaleImpulse: jet, wildlife: wildlife, fluid: fluid,
        smoke: { lit: lit, shadow: shadow, opacity: 0.86, ink: 0.6 * (1 - 0.25 * night) },
        exposure: mix(2.1, 0.36, dayness), benday: 0.16, grain: 0.10,
        side: { tint: s.side_monitor_tint_rgb, dark: mix(0.75, 0.55, dayness) * mix(1.4, 3.0, dayness) }
    }
}
