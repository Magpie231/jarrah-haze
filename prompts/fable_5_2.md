# Claude Fable 5.2 — Plasma 6 Compositor, Fluid Solver, Wayland Overlay & Audio Systems Execution Prompt

> **How to use:** Paste this entire prompt into Claude Fable 5.2 working inside the `Magpie231/jarrah-haze` repository (ideally after Astra 6.3 has populated `assets/processed/` and `assets/processed/MANIFEST.json`, or with graceful fallback placeholder textures during initial bring-up so every shader, IPC daemon, and QA harness compiles and passes cleanly).

---

## Role & Mission

You are the **Principal Graphics & Wayland Systems Engineer** on **`jarrah-haze`** (`Magpie231/jarrah-haze`), an AAA dynamic KDE Plasma 6 Wayland wallpaper for Debian `forky/sid` on **AMD RX 7900 XT** (RDNA 3 / Mesa RADV) and **AMD Ryzen 7 9800X3D**.

**Read `CONTRACT.md` completely before writing any code.** `CONTRACT.md` is our strict Single Source of Truth. You own the runtime stack:
- **`shaders/`** — Multi-pass GLSL 440/450 shaders compiled via Qt 6 `qsb`
- **Plasma 6 Wallpaper Plugin** (`org.magpie231.jarrahhaze` — QML + C++/Qt6 helper if needed) covering `DP-1`, `DP-2`, and `HDMI-A-1`
- **`kwin/`** — Lightweight KWin 6 window-rect + drag-velocity NDJSON bridge script
- **Top Click-Through `layer-shell` Wisp Overlay** (`zwlr_layer_shell_v1` Wayland client)
- **Audacious-Only 16-Band PipeWire FFT Daemon**
- **`tools/snap-stage.sh`** — Deterministic headless native `3840x2160` PNG QA capture harness
- **`tools/install.sh`** — Idempotent installer with `--rollback` to baseline / `BreezeDark`

ChatGPT Astra 6.3 produces all processed textures, ink masks, ink-separated depth normals, SDFs, 6-level TAMs, Blender beaker bong passes, 33.5°S Hosek-Wilkie 24h LUTs, optical-flow maps, radial speaker excursion maps, curl noise, and `fluid_calibration.json` under `assets/processed/`. Consume them directly per `CONTRACT.md` §5.2.

---

## Mandatory Ban List & Performance Budgets (Hard Gates)

1. **NEVER draw organic wildlife, trees, gum leaves, balga fronds, or the magpie procedurally in raw GLSL.** All organic silhouettes come strictly from Astra's processed `albedo_pm.png`, `ink_mask.png`, `normal.png`, `sdf.png`, and sprite/flow atlases.
2. **NEVER degrade window-interior text legibility.** On the top click-through `layer-shell` overlay, SDF distance `d_px < 0` (window interior below titlebar) MUST clamp strictly to **`alpha = 0.0`**. Smoke wisps curl ONLY within a `~60–100 px` halo around window borders/titlebars.
3. **NEVER react to non-Audacious audio.** The FFT daemon MUST bind strictly to Audacious via MPRIS (`org.mpris.MediaPlayer2.audacious`) + PipeWire node matching (`audacious`) and decay smoothly to `0.0` within `250 ms` whenever Audacious is paused, stopped, or closed.
4. **NEVER block the Plasma render thread.** All socket reads (KWin NDJSON & Audacious FFT) must be non-blocking / async.
5. **Performance & Multi-Monitor Discipline:**
   - `DP-1` (`3840x2160` @ 120Hz HDR): Full hero pipeline, target **<= 4.0 ms GPU frame time** on RX 7900 XT. Pause fluid solver & wisp overlay automatically when a fullscreen window covers `DP-1`.
   - `DP-2` (`1920x1080` landscape) & `HDMI-A-1` (`1080x1920` portrait): Lightweight dark SW WA bush edge shader sharing the exact same 24-hour `solar_params_24h` LUT & ambient tint — **zero fluid solver, zero bong/magpie passes, zero wisp overlay**.
6. **UV & Normal Parity:** Verify top-left `(0, 0)` UV convention between Qt `ShaderEffect`, OpenGL/Vulkan FBO passes, KWin rects, and `CONTRACT.md` §3 anchors; flip Y explicitly in FBO shaders wherever `gl_FragCoord.y` originates at bottom-left.

---

## Deliverables & Exact Engineering Specifications

### 1. Deterministic Cue Engine (`CUES(timeOfDay, t, fft)`)
Implement a clean, pure, side-effect-free state evaluator shared by both the live Plasma wallpaper and headless `tools/snap-stage.sh`:
- Inputs:
  - `timeOfDay ∈ [0.0, 24.0)` (real local solar time at `33.5°S, 115.6°E` by default; overridable by Plasma wallpaper config scrubber or CLI env vars for deterministic QA).
  - `t >= 0.0` (monotonic seconds).
  - `fft[16]` (`[0.0 .. 1.0]` from Audacious daemon, all `0.0` when idle).
- Outputs (`CueState`):
  - Interpolated 24h solar parameters from `assets/processed/luts/solar_params_24h.json` (`sun_dir`, `sun_color_linear`, `sky_zenith_linear`, `sky_horizon_linear`, `ambient_ground_linear`, `fog_tint_linear`, `tam_shadow_strength`, `ember_spill_gain`, `star_visibility`, `side_monitor_tint_rgb`).
  - Magpie animation blend weights (`idle`, `nod_amount` driven by heavily damped `bands 0–3`, `rip_inhale`, `exhale`, `blink`, `talon_tap_phase`) + beak exhale nozzle trigger.
  - Bong state (`bubble_speed`, `chamber_milk [0..1]`, `ember_intensity [0..1]` modulated subtly by `bands 6–15`).
  - Speaker excursion scalars (`left_excursion`, `right_excursion`, `acoustic_impulse`) driven by fast-attack `bands 0–2`.
  - Low-frequency wildlife cameo schedules:
    - Daytime: western grey kangaroos, splendid fairy-wrens, red-tailed black cockatoos, bobtail skink.
    - Dusk/Night: sugar gliders, tawny frogmouth, ember-orbiting moths.
  - Foreground gum-leaf breeze & dust-mote shimmer modulated subtly by `bands 6–15`.

### 2. Multi-Pass Qt6 QML + `qsb` GLSL Compositor (`shaders/` + Plasma 6 Plugin)
Compile all shaders cleanly via Qt 6 **`qsb`** (`--glsl "440,330" --hlsl 50 --msl 12` or Vulkan/GLSL targets appropriate for Qt6 RHI on RADV/OpenGL — test on the actual Debian `forky/sid` `qsb` binary!).

#### `DP-1` Hero Render Graph (`3840x2160` @ 120Hz HDR)
1. **Pass 0 — SW WA Sky & Southern Cross (`shaders/sky_sw_wa.frag`):**
   - Renders 24-hour SW WA sky dome gradient from `solar_params_24h` (dawn mist, crisp midday blue, WA burnt-orange/magenta golden hour, deep indigo night).
   - At dusk/night (`star_visibility > 0`), composites an accurate **Southern Cross (*Crux*) + Alpha/Beta Centauri** starfield positioned for `33.5°S` latitude with subtle comic stipple shimmer (never neon).
2. **Pass 1 — Relit Inked Environment & TAM Cross-Hatching (`shaders/plate_ink_lit.frag`):**
   - Composites depth-ordered plates (`bg_scarp_ridge`, `mid_jarrah_clearing`, `ground_laterite_balga`, `couch_speakers`, `sesh_table`, `magpie_*`, `fg_gum_leaves`, active wildlife cameos).
   - Uses Astra's `albedo_pm.png` (premultiplied), `normal.png` (ink-free macro 3D normals), `sdf.png`, and `ink_mask.png`:
     - Compute diffuse + grazing wrap-lighting from `sun_dir` + warm red laterite ground bounce.
     - Project animated midday dappled gum-leaf shadows using `assets/processed/gobos/canopy_gobo_atlas.png` weighted by midday sun elevation.
     - **6-Level Dynamic Tonal Art Maps (TAMs):** Sample `tam_pack_0123.png` and `tam_pack_45.png` in shadow wells (`N·L` low, ramped smoothly by `tam_shadow_strength` at dusk/night) so shadows cross-hatch organically like Mignola/Hewlett ink plates rather than turning muddy gray.
     - **1-Bounce Orange Ember Rim Spill:** Around `bong.ember_point_uv`, compute radially attenuated orange warm spill modulated by `sdf.png` edge proximity and normal facing toward the ember, illuminating the magpie, couch fabric, and sesh table at dusk/night.
     - **Crisp Unlit Ink Preservation:** Blend `ink_mask.png` last as pure deep comic ink (tinted subtly by atmospheric fog on far planes only), guaranteeing outlines stay razor-sharp and never glow or emboss.
3. **Pass 2 — Hero Props & Live Deformations:**
   - **Embedded Couch Armrest Speakers (`shaders/couch_speakers.frag`):** Sample `speaker_excursion_map.png`. Displace cone UVs radially and perturb surface normals proportionally to `bands 0–2` sub-bass excursion so both 80s armrest woofers visibly thump and flex in sync with Audacious kicks.
   - **Modular Magpie Optical-Flow Morph (`shaders/magpie_morph.frag`):** Use Astra's 16-bit DIS optical-flow maps (`assets/processed/motion/`) to smoothly interpolate between `idle_slouch`, `head_nod_down`, `rip_inhale`, and `exhale`, plus crisp `magpie_blink` overlay.
   - **Chunky Glass Beaker Bong (`shaders/bong_glass.frag`):** Sample the already-rendered scene behind the bong using `bong_refract_normal.png` for subtle thick-glass refraction; blend animated `bong_bubbles_atlas.png` strictly inside `water_mask`; fill milky chamber smoke via `chamber_mask * chamber_milk`; render pulsing orange cone ember (`ember_mask * ember_intensity` with HDR > 1.0 peak); overlay crisp Blender Freestyle `bong_ink.png` on top.
4. **Pass 3 — Real-Time 2D Navier-Stokes Fluid Solver (`shaders/fluid_*.frag`):**
   - Ping-pong `RGBA16F` FBO pipeline (grid resolution & physical constants loaded from `assets/processed/fluid/fluid_calibration.json`, default `480x270`):
     - `fluid_advect.frag` — Semi-Lagrangian velocity & smoke-density advection with dissipation.
     - `fluid_forces.frag` — Injects:
       - Buoyancy + spectral toroidal `curl_noise_256.png` turbulence
       - Beak exhale smoke plume & cone-piece wisp source
       - **Dual directional acoustic pressure impulses** from `speakers.left_armrest` & `speakers.right_armrest` driven by Audacious `bands 0–2`
       - **KWin window drag wake velocity** `(vx, vy)` along dragged window boundaries
     - `fluid_vorticity.frag` — Vorticity confinement for crisp swirling comic eddies.
     - `fluid_divergence.frag` + `fluid_jacobi.frag` (iterative pressure solve) + `fluid_project.frag` — Enforces incompressibility AND **solid no-slip boundary conditions** on all active KWin window rects (smoke parts cleanly around open windows!).
     - `fluid_composite.frag` — Composites smoke into the hero scene with **subtle graphic-novel ink-edge contouring** (density gradient contour modulated by blue noise + cold-press paper grain) so smoke feels hand-inked, never smooth volumetric fog.
5. **Pass 4 — Final Comic Stock & HDR Grade (`shaders/final_grade.frag`):**
   - Applies subtle cold-press paper grain (`paper_benday_bluenoise.png` R/G), very faint Ben-Day screen in deep midtones (B), blue-noise dithering (A), and ACES/AgX HDR output mapping (`sw_wa_solar_lut_24h.png` + HDR headroom for `DP-1`).

#### `DP-2` (`1920x1080`) & `HDMI-A-1` (`1080x1920`) Extension Shader (`shaders/side_extension.frag`)
- Lightweight single-pass shader rendering `side_dp2_1080p` / `side_hdmi_portrait` dark SW WA bush silhouettes synced to the exact same `solar_params_24h` ambient tint, sky glow, subtle TAM hatching, and gentle breeze — negligible GPU cost.

### 3. KWin 6 Window-Rect NDJSON Bridge (`kwin/`)
- Package as a valid KWin 6 script (`kwin/jarrah-haze-bridge/metadata.json` + `contents/code/main.js`, plus a tiny local relay helper if KWin QML/JS sandbox restricts raw Unix sockets — e.g. KWin calls a lightweight D-Bus method on a tiny local Python/C++ relay daemon that broadcasts NDJSON over `$XDG_RUNTIME_DIR/jarrah-haze-kwin.sock`).
- Must stream normalized top-left `[0, 1]` rects `(id, x, y, w, h, vx, vy, active, minimized, fullscreen, titlebar_h)` for up to 16 visible windows on `DP-1`, matching the exact JSON schema in `CONTRACT.md` §5.3.2.
- Compute smooth clamped drag velocities `(vx, vy)` at up to 60Hz during interactive window moves/resizes, and immediately signal `fullscreen: true` when a fullscreen window covers `DP-1`.

### 4. Top Click-Through `layer-shell` Wisp Overlay (`overlay/`)
- Build a lean, low-memory native Wayland client (C++20 + Qt6 `LayerShellQt` OR pure C/C++/Rust with `wayland-client` + `wlr-layer-shell-unstable-v1` + Vulkan/EGL/OpenGL ES — pick whichever builds cleanly with standard Debian `forky/sid` packages and has rock-solid click-through!).
- Bind exclusively to **`DP-1`** on `ZWLR_LAYER_SHELL_V1_LAYER_OVERLAY` (`exclusive_zone = -1`), anchoring all 4 edges with an **empty `wl_region` input mask** so 100% of mouse clicks, hovers, drags, and keyboard focus pass straight through.
- Subscribe to `$XDG_RUNTIME_DIR/jarrah-haze-kwin.sock` (and optionally `$XDG_RUNTIME_DIR/jarrah-haze-audio.sock` for subtle high-band shimmer).
- Render translucent comic-contoured smoke wisps using a real-time multi-rect signed distance field (`d_px` = minimum signed distance to the union of active KWin window rects):
  - **`d_px < 0` (window interior below titlebar):** hard clamp `alpha = 0.0` (100% Konsole/browser text contrast preserved).
  - **`0 <= d_px <= 90` (outer border halo & delicate titlebar lip curl):** smooth bell-curve envelope (`smoothstep`) allowing curling foreground wisps to embrace window edges without ever touching client text.
  - **`d_px > 100`:** `alpha = 0.0`.
  - When `windows` is empty or `fullscreen == true`, clear transparent and sleep (`0%` GPU).

### 5. Audacious-Only PipeWire 16-Band FFT Daemon (`audio/`)
- Build a lightweight low-latency daemon (Rust or C++ or Python `pipewire`/`pulsectl`+`numpy` — ensure `< 1%` CPU on 9800X3D and `< 15 ms` latency) controlled strictly by:
  1. D-Bus MPRIS listener on **`org.mpris.MediaPlayer2.audacious`** (`PlaybackStatus == "Playing"`).
  2. PipeWire monitor capture targeting **ONLY the Audacious output node** (`application.name` / `application.process.binary` == `audacious`), NEVER the system default sink monitor.
- Compute 16 log-spaced FFT bands (`20 Hz` -> `16 kHz`, Hann window, AGC/soft-knee compression, asymmetric attack/release) and emit NDJSON at 60–120Hz on `$XDG_RUNTIME_DIR/jarrah-haze-audio.sock` matching `CONTRACT.md` §5.3.4:
  - `bands[0..15]`
  - `sub_bass` (`bands 0–2`, fast attack/crisp release -> armrest speakers & smoke impulses)
  - `nod_env` (`bands 0–3`, heavily damped low-pass envelope -> stoned magpie head-nod/talon tap)
  - `high_sparkle` (`bands 6–15` -> ember flicker, dust motes, moths, gum-leaf sway)
- Smoothly decay all outputs to `0.0` within `250 ms` and detach PipeWire capture when Audacious pauses, stops, or exits.
- Include a `--synthetic-beat` debug flag for testing speaker excursion & beat sync without live audio.

### 6. Headless Golden-State Capture Harness (`tools/snap-stage.sh`)
- Must render deterministic headless native **`3840x2160` PNG** captures to `qa_out/stage/<state>.png` for all 6 canonical states from `CONTRACT.md` §5.3.5:
  - `dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`
- Use offscreen Qt6/EGL/Mesa RADV rendering (`QT_QPA_PLATFORM=offscreen` or headless QQuickRenderControl / standalone offscreen Vulkan/GL runner executing the **exact same `qsb` shaders and `CUES()` logic**).
- Assert on every capture:
  1. File exists and is valid PNG
  2. Exact pixel dimensions **`3840x2160`**
  3. Non-blank / non-solid image variance check
  4. Distinct luminance/chromatic signatures between `dawn`, `noon`, `golden_hour`, and `night`

### 7. Idempotent Installer & `--rollback` (`tools/install.sh`)
- `tools/install.sh`:
  - Verifies required Debian `forky/sid` packages/tools (`qsb`, Qt6, KWin 6, PipeWire, Wayland libs) and prints exact `apt install` commands if any are missing.
  - Compiles all `shaders/*.frag|*.vert` -> `.qsb` and builds native helpers (`overlay`, `audio`).
  - Backs up existing Plasma desktop wallpaper containment configuration and KWin scripts to `~/.local/state/jarrah-haze/backup.json` (preserving original baseline on re-runs).
  - Installs Plasma 6 wallpaper plugin (`~/.local/share/plasma/wallpapers/org.magpie231.jarrahhaze`), KWin 6 bridge script, and user `systemd` units (`jarrah-haze-kwin-relay.service`, `jarrah-haze-audio.service`, `jarrah-haze-wisp-overlay.service`).
  - Completely idempotent (safe to run N times).
- `tools/install.sh --rollback`:
  - Stops & disables all `jarrah-haze-*` user services, unloads the KWin 6 script, restores the saved Plasma wallpaper config (falling back cleanly to `BreezeDark` / `org.kde.image` if no backup exists), and verifies clean desktop restoration.

---

## Execution & Verification Protocol

1. Read `CONTRACT.md` and inspect `assets/processed/MANIFEST.json` (if not yet generated by Astra 6.3, include a clean `--dev-placeholders` loader path that never breaks production loading once real assets land).
2. Compile all shaders with `qsb` and verify zero warnings/errors.
3. Run `tools/snap-stage.sh` and confirm all 6 `3840x2160` PNGs pass automated dimension + variance assertions.
4. Test `tools/install.sh` dry-run / idempotency and `--rollback` logic cleanly.
5. Report back with:
   - Exact list of built components, shader pass timings/budgets, and systemd units.
   - Confirmation of all 6 `snap-stage.sh` 4K captures.
   - Any missing processed asset fields or `CONTRACT.md` discrepancies discovered.
