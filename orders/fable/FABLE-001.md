---
order_id: FABLE-001
agent: fable
status: DONE
priority: P0
version: 2
issued_at: 2026-12-15T17:12:00Z
updated_at: 2026-12-15T18:18:36Z
contract_ref: CONTRACT.md
parallel_bringup_allowed: true
completed_at: 2026-12-15T18:18:36Z
commit_sha: 13fcf921884eca729022605be53c5d9e9d830077
---

# Order `FABLE-001` — Plasma 6 `qsb` Compositor, 2D Navier-Stokes Solver, KWin 6 Bridge, Click-Through `layer-shell` Wisp Overlay & Audacious FFT Daemon

> **Agent:** Claude Fable 5.2 (`agent: fable`)
> **Single Source of Truth:** Read [`CONTRACT.md`](../../CONTRACT.md) and [`AGENTS.md`](../../AGENTS.md) before executing.
> **Owned Paths:** `shaders/`, `plasma/`, `kwin/`, `overlay/`, `audio/`, `tools/snap-stage.sh`, `tools/install.sh`.

---

## 1. Mission & Parallel Bring-Up Rule

Build the complete runtime graphics and Wayland systems stack for **`jarrah-haze`** (`Magpie231/jarrah-haze`) on **Debian `forky/sid`**, **KDE Plasma 6 Wayland**, **AMD Radeon RX 7900 XT** (RDNA 3 / Mesa RADV), and **AMD Ryzen 7 9800X3D**:
- **`DP-1`** (`3840x2160` @ 120Hz HDR, 43" primary): Full hero compositor, 2D Navier-Stokes smoke solver, glass bong refraction/bubbles/ember, embedded speaker cones, wildlife cameos, click-through top wisp overlay (**target GPU frame time <= 4.0 ms**).
- **`DP-2`** (`1920x1080` landscape) & **`HDMI-A-1`** (`1080x1920` portrait): Lightweight dark SW WA bush edge extensions synced to the exact same 24-hour `solar_params_24h` LUT & ambient tint (**zero fluid solver or wisp overlay overhead**).

- **`CONTRACT.md` §3 ANCHORS ARE NOW LOCKED (Wave 1 Art Delivered)!**
  - Read all exact normalized `(u, v)` speaker centers/radii, beak exhale nozzle, bong/ember coordinates, and wildlife zones directly from `CONTRACT.md` §3.
  - While Astra 6.3 executes `ASTRA-001` v2 to generate `assets/processed/MANIFEST.json`, build and test against `--dev-placeholders` (auto-binding real `assets/processed/` outputs the instant Astra pushes them, and gracefully falling back for Wave 2 secondary poses/side extensions/wildlife until Wave 2 drops).

---

## 2. Mandatory Ban List & Guardrails (Hard Rejection Gates)

1. **NEVER draw organic wildlife, trees, gum leaves, balga fronds, or the magpie procedurally in raw GLSL.** Organic silhouettes come strictly from Astra's processed `albedo_pm.png`, `ink_mask.png`, `normal.png`, `sdf.png`, and flow/sprite sheets.
2. **NEVER degrade text legibility inside open windows.** On the top click-through `layer-shell` overlay, SDF distance `d_px < 0` (window interior below titlebar) MUST clamp strictly to **`alpha = 0.0`**. Foreground wisps curl ONLY within a `~60–100 px` halo around window borders/titlebars.
3. **NEVER react to non-Audacious audio.** The FFT daemon MUST bind strictly to Audacious via MPRIS (`org.mpris.MediaPlayer2.audacious`) + PipeWire stream matching (`audacious`) and smoothly decay all bands to `0.0` within `250 ms` whenever Audacious is paused, stopped, or closed.
4. **NEVER block the Plasma render thread.** All IPC reads (KWin NDJSON & Audacious FFT) must be non-blocking/async.
5. **Fullscreen Power Save:** When a fullscreen window covers `DP-1`, pause the fluid solver and clear/sleep the wisp overlay (`0%` wasted GPU).
6. **UV & Normal Parity:** Verify top-left `(0, 0)` UV convention between Qt `ShaderEffect`, OpenGL/Vulkan FBO passes, KWin rects, and `CONTRACT.md` §3 anchors; convert `v = 1.0 - gl_FragCoord.y / res.y` in FBO passes where origin is bottom-left.

---

## 3. Required Deliverables

### 3.1 Pure-Function-of-Time Cue Engine (`CUES(timeOfDay, t, fft)`)
Implement a deterministic, side-effect-free `CUES(timeOfDay, t, fft) -> CueState` shared identically by the live Plasma 6 wallpaper and headless `tools/snap-stage.sh`:
- `timeOfDay ∈ [0.0, 24.0)` (real local solar time at `33.5°S, 115.6°E` by default; overridable by Plasma config scrubber or CLI env vars).
- Interpolates `assets/processed/luts/solar_params_24h.json` continuously across all 24 hours.
- Evaluates magpie pose/nod/rip/exhale/blink weights, bong bubble/milk/ember states, speaker excursion scalars, daytime vs. dusk/night wildlife cameo schedules, and gum-leaf breeze.

### 3.2 Multi-Pass Qt6 QML + `qsb` GLSL Compositor (`shaders/` + `plasma/org.magpie231.jarrahhaze/`)
Compile every shader via the native Debian `forky/sid` Qt 6 `qsb` binary with zero errors/warnings:
1. **Pass 0 — SW WA Sky & Southern Cross (`shaders/sky_sw_wa.frag`):** 24h Hosek-Wilkie sky dome + accurate 33.5°S Southern Cross (*Crux*) & Alpha/Beta Centauri starfield at night (subtle comic stipple).
2. **Pass 1 — Relit Inked Environment & 6-Level TAM Cross-Hatching (`shaders/plate_ink_lit.frag`):**
   - Depth-ordered premultiplied plates (`albedo_pm.png`) lit via ink-free `normal.png` + red laterite ground bounce + midday dappled `canopy_gobo_atlas.png`.
   - Dynamic 6-level TAM cross-hatching (`tam_pack_0123.png`, `tam_pack_45.png`) in shadow wells ramping with `tam_shadow_strength` at dusk/night.
   - 1-bounce orange cone-ember rim light spill around `bong.ember_point_uv` modulated by `sdf.png` + normal facing.
   - Crisp unlit `ink_mask.png` composited last so comic linework stays razor-sharp.
3. **Pass 2 — Hero Props & Live Deformations:**
   - **Armrest Speakers (`shaders/couch_speakers.frag`):** Sample `speaker_excursion_map.png` to drive radial cone UV displacement & normal tilt from `bands 0–2`.
   - **Modular Magpie (`shaders/magpie_morph.frag`):** Optical-flow blend (`assets/processed/motion/`) between `idle_slouch`, `head_nod_down` (heavily damped `bands 0–3`), `rip_inhale`, `exhale`, plus `magpie_blink`.
   - **Glass Beaker Bong (`shaders/bong_glass.frag`):** Screen-space scene refraction via `bong_refract_normal.png`, animated `bong_bubbles_atlas.png` in water mask, milky chamber fill, HDR pulsing cone ember (`bands 6–15` flicker), topped with crisp Freestyle `bong_ink.png`.
4. **Pass 3 — Real-Time 2D Navier-Stokes Fluid Solver (`shaders/fluid_*.frag`):**
   - Ping-pong `RGBA16F` FBO pipeline configured by `assets/processed/fluid/fluid_calibration.json` (default `480x270`): advection, curl-noise (`curl_noise_256.png`) + buoyancy + beak exhale + dual armrest speaker directional acoustic impulses (`bands 0–2`) + KWin dragged-window wake velocities, vorticity confinement, divergence + Jacobi pressure projection enforcing **solid no-slip obstacles** on open KWin window rects.
   - Composite with subtle graphic-novel ink-edge contouring (smoke density gradient + blue noise + cold-press grain).
5. **Pass 4 — Final Comic Stock & HDR Grade (`shaders/final_grade.frag`):** Cold-press paper grain, subtle Ben-Day midtone screen, blue-noise dithering, ACES/AgX HDR output (`sw_wa_solar_lut_24h.png`).
6. **Secondary Outputs (`shaders/side_extension.frag`):** Lightweight dark SW WA bush edge shader for `DP-2` (`1920x1080`) and `HDMI-A-1` (`1080x1920`) locked to the exact same `solar_params_24h` tint.

### 3.3 KWin 6 Window-Rect NDJSON Bridge (`kwin/`)
- Package as a valid KWin 6 script (`kwin/jarrah-haze-bridge/`) + lightweight local relay daemon broadcasting NDJSON over **`$XDG_RUNTIME_DIR/jarrah-haze-kwin.sock`** conforming strictly to `CONTRACT.md` §5.3.2 (up to 16 visible `DP-1` windows, normalized top-left `[0, 1]` rects, smoothed clamped drag velocities `(vx, vy)`, `titlebar_h`, and `fullscreen` flag).

### 3.4 Top Click-Through `layer-shell` Wisp Overlay (`overlay/`)
- Native Wayland client targeting **`DP-1`** only on `ZWLR_LAYER_SHELL_V1_LAYER_OVERLAY` (`exclusive_zone = -1`), anchored to all 4 edges with an **empty `wl_region` input mask** (100% click-through).
- Consumes `$XDG_RUNTIME_DIR/jarrah-haze-kwin.sock` to compute per-frame multi-rect SDF `d_px`:
  - `d_px < 0` (window interior below titlebar): **`alpha = 0.0`** (strict zero contrast loss).
  - `0 <= d_px <= 90` (outer border halo & delicate titlebar lip curl): smooth translucent comic-contoured smoke wisps.
  - `d_px > 100` or no windows / fullscreen active: transparent / sleep (`0%` GPU).

### 3.5 Audacious-Only PipeWire 16-Band FFT Daemon (`audio/`)
- Monitors D-Bus MPRIS **`org.mpris.MediaPlayer2.audacious`** (`PlaybackStatus == "Playing"`) and captures **exclusively** the Audacious PipeWire node (`application.name` / `application.process.binary == "audacious"`).
- Emits 16 log-spaced FFT bands + `sub_bass` (`0–2`), `nod_env` (heavily damped `0–3`), and `high_sparkle` (`6–15`) at 60–120Hz over **`$XDG_RUNTIME_DIR/jarrah-haze-audio.sock`** per `CONTRACT.md` §5.3.4.
- Smoothly decays to `0.0` within `250 ms` and detaches capture when Audacious pauses/stops/exits. Include `--synthetic-beat` debug mode.

### 3.6 Headless Golden-State Capture Harness (`tools/snap-stage.sh`)
- Renders deterministic headless native **`3840x2160` PNG** captures to `qa_out/stage/<state>.png` executing the exact `qsb` shaders & `CUES()` logic for all 6 canonical states in `CONTRACT.md` §5.3.5:
  `dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`.
- Asserts file existence, exact `3840x2160` dimensions, non-blank variance, and distinct luminance/color separation across time-of-day states.

### 3.7 Idempotent Installer & `--rollback` (`tools/install.sh`)
- Checks Debian `forky/sid` dependencies, builds shaders (`qsb`) & native helpers (`overlay`, `audio`), backs up existing Plasma desktop wallpaper & KWin config to `~/.local/state/jarrah-haze/backup.json` (preserving baseline on re-runs), installs Plasma 6 plugin + KWin 6 script + user `systemd` units (`jarrah-haze-kwin-relay.service`, `jarrah-haze-audio.service`, `jarrah-haze-wisp-overlay.service`), and supports **`--rollback`** cleanly restoring baseline / `BreezeDark`.

---

## 4. Acceptance Checklist

- [x] All `shaders/*.frag|*.vert` compile cleanly via `qsb` with zero errors.
- [x] `tools/snap-stage.sh` generates and validates all 6 native `3840x2160` PNGs (`dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`).
- [x] KWin 6 NDJSON bridge schema matches `CONTRACT.md` §5.3.2 verbatim (verified with unit/mock test).
- [x] `layer-shell` overlay builds cleanly, sets empty input region, and passes SDF interior `alpha == 0.0` verification.
- [x] Audacious-only FFT daemon ignores non-Audacious streams, decays to `0.0` within `250 ms` on pause/stop, and supports `--synthetic-beat`.
- [x] `tools/install.sh` passes dry-run / idempotency check and `--rollback` cleanly restores baseline / `BreezeDark`.
- [x] Updated `orders/fable/FABLE-001.md` frontmatter, `orders/INDEX.md`, and `orders/orders.json` on completion.

---

## Revision Log

- `v2` (`2026-12-15T17:25Z`): `CONTRACT.md` §3 normalized anchors locked from Wave 1 Key Art (`assets/raw/key_art_master_4k.png`). Bind real anchor coordinates directly; keep graceful Wave 2 fallbacks for pending secondary poses/wildlife/side plates.
- `v1` (`2026-12-15T17:12Z`): Initial order issued by Tech Art & Engineering Lead.

---

## Completion Receipt

- **Completed At (UTC):** 2026-12-15T18:18:36Z
- **Commit SHA / Branch:** [13fcf92](https://github.com/Magpie231/jarrah-haze/commit/13fcf921884eca729022605be53c5d9e9d830077) on `main`.
- **Built Components & Shader Timings:**
  - `shaders/`: 20 sources, 20 compiled by `shaders/build.sh` with 0 `qsb` errors or warnings (any `qsb` output fails the build).
  - `plasma/org.magpie231.jarrahhaze`: wallpaper plugin. `contents/ui/cues.js` is the single `CUES(timeOfDay, t, fft)`; the live wallpaper (`main.qml`) and the headless harness (`plasma/tools/snap.qml`) both call it. The solver is a 480x270 RGBA16F staggered-grid Navier-Stokes with windows as obstacles. `plasma/tools/pack-assets.py` binds all 31 runtime inputs to Astra's processed files (0 placeholders, 0 absent after Wave 2).
  - Frame time: about 1.3 to 1.7 ms per frame for the full 4K pipeline, estimated offscreen (`snap-stage.sh --bench`, the difference between a 60-tick and a 240-tick run). This is not a measurement on the live 120 Hz display.
  - `kwin/`: `jarrah-haze-bridge` script and `jarrah-haze-kwin-relay`. `kwin/test_bridge.py` passes: output and script keys match the §5.3.2 example key for key, 16-window cap, clamps, 60 NDJSON frames per second on the socket. Live on KWin 6.7 it reported the real `DP-1` windows.
  - `overlay/`: C `zwlr_layer_shell_v1` client, OVERLAY layer, exclusive zone -1, empty input region. `make selftest` passes: 36,444,384 interior pixels checked over 4 layouts, 0 with any non-zero channel; 0 non-zero pixels beyond the 96 px halo.
  - `audio/`: `jarrah-haze-audio`. `audio/test_audio.py` passes: only the `audacious` binary's `Stream/Output/Audio` node is selected, full scale to exactly 0.0 in 250 ms, `--synthetic-beat` at 121 frames per second. Live, with Audacious, Firefox and Discord all playing, it captured the Audacious node only.
  - `tools/install.sh`: `--dry-run`, a real install, a second run (0 changes, baseline backup kept), and a real `--rollback` were all run on the target machine. Rollback restored the three previous wallpapers and left no files, units or `kwinrc` keys behind. The machine is currently rolled back; `tools/install.sh` applies it.
- **`tools/snap-stage.sh` Verification Summary:** PASS. All six states (`dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`) render at native 3840x2160, are non-blank (luminance std 0.106 to 0.190), and the four time-of-day states are pairwise distinct (mean luminance 0.454 / 0.401 / 0.469 / 0.232). The state cues are asserted from the capture logs: stars at `night`, exhale, milk and ember at `mid_rip`, speaker level at `high_bass`.
- **Open Blockers / Notes for Lead & Astra 6.3:** No blockers. Not yet checked on the live desktop:
  - The fullscreen pause and the overlay's sleep and wake transitions (no fullscreen window was opened during the live test).
  - Window-drag wakes, speaker cones under real bass, and the two side screens by eye (they were covered by windows in the live screenshot; headless side captures render correctly).
  - Live frame pacing at 120 Hz and long-run stability. The live install ran for about five minutes.
  - Notes for the lead:
    - On the target machine the side connectors are the reverse of `CONTRACT.md` (`HDMI-A-1` is the 1920x1080 landscape, `DP-2` the 1080x1920 portrait). The wallpaper chooses the hero by width and the side plate by orientation, never by connector name.
    - The wallpaper surface is 8-bit SDR; the HDR sky LUT is tone-mapped in `final_grade.frag`. True HDR output is not implemented.
    - Three units are installed (the order's list); §5.3.6 names two and omits `jarrah-haze-kwin-relay.service`.
    - Because QML and KWin scripts have no sockets, each daemon also mirrors its NDJSON line as a D-Bus signal (`org.magpie231.JarrahHaze.KWin` / `.Audio`, `Frame(s)`).
    - Compiled `.qsb` files and packed textures are git-ignored; `tools/install.sh` and `tools/snap-stage.sh` build them.
    - Assets are bound by contract path, not through `MANIFEST.json`.
