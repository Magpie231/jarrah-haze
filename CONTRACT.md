# `jarrah-haze` — Shared Production Bible (`CONTRACT.md`)

> **Status:** **Wave 1 Raw Art Locked / Wave 2 Assigned to Astra 6.3 (`ASTRA-002`)** — Master Concept Key Art (`assets/raw/key_art_master_4k.png`) and all 8 core hero/environment plates delivered; §3 normalized `(u, v)` anchors **LOCKED**. Wave 2 (secondary magpie poses, side monitor plates, wildlife strips) handed off to Astra 6.3 (`ASTRA-002`) during Nano Banana quota cooldown.
> **Repository:** `Magpie231/jarrah-haze`
> **Single Source of Truth:** Every generator (Gemini), offline tech-art script (Astra 6.3), and runtime system/shader (Fable 5.2) MUST conform strictly to the schemas, coordinate spaces, IPC wire formats, and ban list in this document. Any deviation requires updating `CONTRACT.md` first.

---

## 1. Locked Concept & Art Direction

### 1.1 Subject & Setting
- **Hero Subject:** An anthropomorphic, stoned **white-backed South-Western WA magpie** (*Gymnorhina tibicen dorsalis* — distinctly white nape/mantle/back, jet-black chest/wings/head, pale hooked bill with dark tip, heavy-lidded red-amber eyes) slouching deeply on a sun-bleached, spring-sagging **1980s floral bush couch** abandoned outdoors in a stylized **South-Western Western Australia jarrah/marri forest clearing**.
- **Environment Elements:** Balga grasstrees (*Xanthorrhoea preissii* with charred skirts and flower spikes), gnarled jarrah (*Eucalyptus marginata*) and marri (*Corymbia calophylla*) trunks, banksia cones, iron-rich red laterite dirt and gravel clearing, distant blue-haze **Darling Scarp** ridge line.
- **Art Style (Non-Negotiable):** **Gritty inked comic / graphic-novel illustration** (Mike Mignola / Jamie Hewlett aesthetic):
  - Heavy, expressive hand-inked linework with varied nib weight and dry-brush taper.
  - Deep, stark cross-hatched shadow wells driven dynamically at dusk/night via Tonal Art Maps (TAMs).
  - Rough gouache and watercolor tonal washes with visible pigment pooling.
  - Tactile cold-press watercolor paper grain and subtle print-stock tooth.
  - **STRICTLY FORBIDDEN:** Glossy 3D plastic specular highlights, soft digital airbrush gradients, painterly photorealism, or neon cyberpunk bloom.

### 1.2 Hero Props
1. **Embedded Couch Speakers:** Two battered 1980s hi-fi / car-door woofer cones bolted directly into the front faces of both couch armrests, facing forward toward the viewer. Driven in real time by Audacious sub-bass (`bands 0–2`) for radial cone excursion, normal tilt, and dual directional acoustic impulses into the smoke fluid field.
2. **Sesh Table:** Low weathered jarrah-plank / inverted milk-crate bush table positioned right in front of the couch, dressed with:
   - Stainless/ceramic chop bowl + battered scissors
   - Clip-seal bag of grass
   - Classic Bic lighter
   - Overflowing weathered ashtray
3. **Chunky Beaker Glass Bong:** Positioned prominently on the sesh table (or grasped/set down in the `mid_rip` cycle). Rendered offline in headless Blender (`bpy`) with Freestyle hand-inked outlines and composited live with:
   - Screen-space glass refraction via normal map
   - Real-time animated water bubbles & milky chamber fill during rip cues
   - Glowing orange cone-piece ember driving real-time **1-bounce orange rim light spill** onto the magpie, couch fabric, sesh table, and foreground leaves at dusk/night.

### 1.3 Bespoke Wildlife Cameos (Low-Frequency Loops)
All wildlife are authored as hand-inked sprite/plate loops (never procedural GLSL shapes) scheduled deterministically by `CUES(timeOfDay, t, fft)`:
- **Daytime (Dawn → Golden Hour):**
  - Western grey kangaroos (*Macropus fuliginosus*) grazing/hopping across the distant jarrah clearing.
  - Splendid fairy-wrens (*Malurus splendens*) flitting across mid-ground banksia/balga foliage.
  - Red-tailed black cockatoos (*Calyptorhynchus banksii*) wheeling slowly across the upper sky corridor.
  - Bobtail skink (*Tiliqua rugosa*) lumbering lazily across the red laterite dirt foreground.
- **Dusk / Night:**
  - Sugar gliders (*Petaurus breviceps*) gliding silently between upper jarrah trunks.
  - Tawny frogmouth (*Podargus strigoides*) perched motionless on a mid-ground jarrah limb, occasional slow blink / head turn.
  - Small bush moths orbiting the glowing bong cone ember when lit.

---

## 2. Target Hardware, OS & Multi-Monitor Contract

| Parameter | Specification |
| :--- | :--- |
| **OS / Session** | Debian `forky/sid`, KDE Plasma 6, Wayland (`kwin_wayland`) |
| **GPU** | AMD Radeon RX 7900 XT (RDNA 3, Mesa RADV / Vulkan / OpenGL) |
| **CPU** | AMD Ryzen 7 9800X3D |
| **Qt / Shader Toolchain** | Qt 6 QML + `qsb` (Qt Shader Baker, GLSL 440/450 -> SPIR-V + GLSL ES/Desktop) |
| **Audio Stack** | PipeWire + Audacious (`org.mpris.MediaPlayer2.audacious`) |

### 2.1 Monitor Layout & Per-Output Budget
| Output | Resolution & Refresh | Role | Runtime Workload |
| :--- | :--- | :--- | :--- |
| **`DP-1`** | `3840x2160` @ **120Hz HDR** (43" primary) | Hero Scene | Full multi-pass compositor, 2D Navier-Stokes smoke solver, glass bong refraction/bubbles/ember, embedded speakers, wildlife cameos, top click-through `layer-shell` wisp overlay. Target GPU frame time: **<= 4.0 ms** (120Hz headroom). |
| **`DP-2`** | `1920x1080` @ landscape | Left/Right Bush Extension | Lightweight dark SW WA jarrah/balga edge plate synced to the exact same 24h solar LUT, ambient tint, and subtle canopy breeze. **Zero fluid solver or overlay overhead.** |
| **`HDMI-A-1`** | `1080x1920` @ portrait | Vertical Bush Extension | Lightweight vertical dark SW WA jarrah trunk/canopy edge plate synced to the exact same 24h solar LUT and ambient tint. **Zero fluid solver or overlay overhead.** |

---

## 3. Coordinate System & Master Key Art Anchors

### 3.1 Coordinate Conventions (Locked)
- **Canonical Anchor Space (Normalized UV):** `u ∈ [0.0, 1.0]` left -> right, `v ∈ [0.0, 1.0]` **top -> bottom** (`(0.0, 0.0)` = top-left corner of `3840x2160` `DP-1`, `(1.0, 1.0)` = bottom-right).
- **Pixel Conversion (`DP-1`):** `px = round(u * 3840)`, `py = round(v * 2160)`.
- **GLSL / Qt6 UV Parity:** Qt Quick `ShaderEffect` uses `qt_TexCoord0` with `(0, 0)` at top-left. Any OpenGL FBO pass where `gl_FragCoord.y` originates at bottom-left MUST explicitly convert `v = 1.0 - (gl_FragCoord.y / resolution.y)` before sampling anchor uniforms or KWin rects.
- **KWin Window Rects:** Normalized to the same top-left origin `[0, 1] x [0, 1]` relative to `DP-1` logical output bounds.
- **Depth Order (`z_layer`):** `0` = farthest (sky), `100` = nearest (foreground gum leaves / top overlay).

### 3.2 Locked Anchor Table (Measured from `assets/raw/key_art_master_4k.png`)

> **LOCKED:** Measured directly from `assets/raw/key_art_master_4k.png` (native Nano Banana 16:9 `1344x756` lossless PNG; Astra 6.3 upscales processed plates cleanly with ink-preserving supersampling to `3840x2160` target canvas). All normalized `(u, v)` values are resolution-independent across `16:9`.

```yaml
# Canonical 3840x2160 DP-1 anchor table — origin (0,0) = top-left
canvas:
  width: 3840
  height: 2160
  raw_plate_native_width: 1344
  raw_plate_native_height: 756
  aspect: 1.7778
  key_art_sha256: 00c008b71ec6a01f2e04e6d74a86ff2b9630254ffe693ea10edf9068b91f5c1b

horizon:
  darling_scarp_ridge_v: 0.3200
  clearing_ground_line_v: 0.6400

couch:
  bbox_uvwh: [0.1900, 0.3900, 0.6150, 0.5250]
  seat_center_uv: [0.4850, 0.6750]

speakers:
  left_armrest:
    center_uv: [0.3020, 0.6650]
    radius_u: 0.0340                        # vertical radius in v = radius_u * (16/9) = 0.0604
    impulse_dir_xy: [-0.3420, -0.9397]      # unit vector outward-left & upward into fluid grid
  right_armrest:
    center_uv: [0.7635, 0.6115]
    radius_u: 0.0295                        # vertical radius in v = radius_u * (16/9) = 0.0524
    impulse_dir_xy: [0.3420, -0.9397]       # unit vector outward-right & upward into fluid grid

magpie:
  bbox_uvwh: [0.2380, 0.2780, 0.3820, 0.4720]
  head_pivot_uv: [0.3650, 0.3750]
  eye_center_uv: [0.3720, 0.3260]
  beak_exhale_nozzle_uv: [0.4500, 0.3400]
  beak_exhale_dir_xy: [0.9397, -0.3420]
  talon_tap_pivot_uv: [0.5780, 0.6080]

sesh_table:
  bbox_uvwh: [0.3920, 0.7550, 0.4130, 0.2450]
  surface_v: 0.8150

bong:
  bbox_uvwh: [0.6420, 0.5620, 0.0720, 0.2440]
  base_center_uv: [0.6800, 0.7850]
  waterline_v: 0.7420
  mouthpiece_uv: [0.6800, 0.5700]
  ember_point_uv: [0.6515, 0.6920]
  ember_light_radius_u: 0.2600              # reach of 1-bounce orange rim spill

foreground_canopy:
  top_gum_leaves_max_v: 0.1950
  left_branch_max_u: 0.3650
  right_branch_min_u: 0.7050

wildlife_zones:
  roo_corridor_uvwh: [0.0600, 0.4200, 0.8800, 0.1600]
  fairywren_bush_uvwh: [0.0050, 0.5400, 0.1800, 0.2000]
  cockatoo_sky_uvwh: [0.2500, 0.0400, 0.5000, 0.2200]
  bobtail_dirt_uvwh: [0.0200, 0.7600, 0.3600, 0.2200]
  sugarglider_arc_start_uv: [0.1200, 0.1400]
  sugarglider_arc_end_uv: [0.8800, 0.2600]
  frogmouth_perch_uv: [0.8650, 0.1550]
  moth_orbit_radius_u: 0.0450
```

---

## 4. Mandatory Ban List (Hard Rejection Gates)

Any PR, generated plate, processed texture, or shader violating any item below MUST be rejected immediately:

1. **NO procedural organic GLSL:** Never draw organic wildlife, foliage, trees, balga fronds, or the magpie procedurally in raw GLSL. All organic silhouettes come from Gemini hand-inked plates or Blender-to-inked-2D sprite sheets.
2. **NO baked atmosphere/VFX in Gemini plates:** Never bake smoke, sky gradients, sunbeams, lens flares, glowing embers, or directional cast shadows into Gemini base plates. Plates MUST be flat, uniformly diffuse-lit on pure `#000000` matte.
3. **NO Sobel normals over ink lines:** Never compute Sobel/Scharr/depth gradients directly over black ink outlines without first extracting `ink_mask` and inpainting the ink strokes prior to monocular depth estimation (`Depth-Anything-V2`). Outline craters/embossed ink artifacts are an automatic QA failure.
4. **NO un-padded alpha edges or degraded text contrast:** Never ship un-dilated/un-padded alpha edges (guaranteed black matte fringing when filtered), and never allow top-layer foreground smoke wisps to have `opacity > 0.0` inside open window interiors (100% Konsole/browser text contrast must be preserved).
5. **NO plastic 3D look or airbrush gradients:** Never apply Phong/GGX glossy plastic highlights to organic surfaces or couch fabric. Only the glass beaker bong exhibits dielectric specular/refraction, constrained by Freestyle hand-inked linework.
6. **NO non-Audacious audio capture:** Never react to system-wide master mix, browser audio, games, or notifications. Reactivity MUST be gated strictly to Audacious via MPRIS + PipeWire node matching.

---

## 5. 3-Way AAA Production Pipeline & Asset Schemas

### 5.1 Stage 1 — Gemini (Banana) Raw Plates (`assets/raw/`)
All raw plates are 8-bit or 16-bit sRGB PNGs on pure `#000000` matte (except `key_art_master_4k.png` which is full-frame reference). Uniform overcast/diffuse lighting only; zero baked lighting effects.

| File Path | Native Res -> Target | Status | Purpose |
| :--- | :--- | :--- | :--- |
| `assets/raw/key_art_master_4k.png` | `1344x756` (16:9) | **DELIVERED (Wave 1)** | Composition & color-key master locking §3 anchors (not composited directly at runtime) |
| `assets/raw/plates/bg_scarp_ridge.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Distant Darling Scarp horizon ridge (sky-free, `#000000` sky) |
| `assets/raw/plates/mid_jarrah_clearing.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Mid-ground jarrah/marri trunks, banksias, balga grasstrees (`#000000` matte; Astra keys tiny enclosed upper-corner sky pockets) |
| `assets/raw/plates/ground_laterite_balga.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Red laterite dirt clearing floor & low shrubs (`#000000` matte) |
| `assets/raw/plates/couch_speakers.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Sun-bleached 80s floral bush couch with bolted front armrest speakers (`#000000` matte) |
| `assets/raw/plates/sesh_table.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Timber/milk-crate bush table with chop bowl, scissors, bag, Bic, ashtray, bong removed (`#000000` matte) |
| `assets/raw/plates/magpie_idle_slouch.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Base slouched magpie body + idle head (`#000000` matte) |
| `assets/raw/plates/magpie_exhale.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Pixel-registered lean-back smoke exhale pose, zero baked smoke (`#000000` matte) |
| `assets/raw/plates/fg_gum_leaves.png` | `1344x756` -> `3840x2160` | **DELIVERED (Wave 1)** | Foreground hanging jarrah/marri gum-leaf framing clusters (`#000000` matte; Astra cleans slight pale wash on top border gaps) |
| `assets/raw/plates/magpie_head_nod_down.png` | `1344x756` -> `3840x2160` | `ASSIGNED_ASTRA_002` | Modular head-nod extreme pose for optical-flow interpolation |
| `assets/raw/plates/magpie_rip_inhale.png` | `1344x756` -> `3840x2160` | `ASSIGNED_ASTRA_002` | Lean-forward bong rip pose |
| `assets/raw/plates/magpie_blink.png` | `1344x756` -> `3840x2160` | `ASSIGNED_ASTRA_002` | Closed/squinted eyelid overlay |
| `assets/raw/plates/side_dp2_1080p.png` | `1920x1080` | `ASSIGNED_ASTRA_002` | Dark SW WA bush edge extension for `DP-2` |
| `assets/raw/plates/side_hdmi_portrait.png` | `1080x1920` | `ASSIGNED_ASTRA_002` | Vertical dark SW WA jarrah trunk/foliage extension for `HDMI-A-1` |
| `assets/raw/wildlife/wildlife_*.png` | Sprite sheets | `ASSIGNED_ASTRA_002` | Hand-inked strips (`roo`, `fairywren`, `cockatoo`, `bobtail`, `sugarglider`, `frogmouth`, `moths`) on `#000000` matte |

---

### 5.2 Stage 2 — ChatGPT Astra 6.3 Offline Tech-Art Outputs (`assets/processed/`)

Every hero/environment plate `<name>` processed from `assets/raw/plates/<name>.png` MUST produce the following canonical sidecars in `assets/processed/plates/<name>/`:

| File | Format / Encoding | Description |
| :--- | :--- | :--- |
| `albedo_pm.png` | 8-bit RGBA, **premultiplied alpha**, RGB edge-dilated >= 16px before premultiply | Zero dark matte halos under linear/mipmap filtering |
| `ink_mask.png` | 8-bit R (grayscale), `0` = paper/wash, `255` = pure black ink line | Extracted via morphological black-hat (`OpenCV`/`scikit-image`) + adaptive threshold; remains crisp & unlit in shader |
| `normal.png` | 8-bit RGB tangent/view-space normal (`N * 0.5 + 0.5`, `+X` right, `+Y` **up**, `+Z` toward viewer) | Derived from `Depth-Anything-V2` run strictly on the **ink-inpainted** plate; bilateral-smoothed for true macro 3D form with zero ink-line craters |
| `depth.png` | 16-bit grayscale (`0` = far, `65535` = near) | Normalized relative macro depth from ink-inpainted `Depth-Anything-V2` pass |
| `sdf.png` | 16-bit grayscale (`32768` = silhouette edge, `>32768` = inside, `<32768` = outside; max range `±64 px` at 4K) | Exact Euclidean SDF via `scipy.ndimage.distance_transform_edt` for 1-bounce orange ember rim spill & crisp anti-aliased silhouettes |

#### Additional Mandatory Astra 6.3 Deliverables

1. **6-Level Tonal Art Maps (TAMs)** — `assets/processed/tams/`:
   - `tam_L0.png` .. `tam_L5.png` (`512x512`, seamlessly tileable, 8-bit grayscale where `1.0` = unhatched paper, `0.0` = ink hatch stroke).
   - **Strict Nesting Invariant:** Every stroke present in `tam_L(k)` MUST be present in `tam_L(k+1)` (monotonic tone ramp from sparse parallel hatching in `L0` to dense cross-hatched Mignola shadow wells in `L5`).
   - Generated via `pycairo` with jittered nib-physics cubic Bezier strokes (tapered pressure start/end, subtle hand wobble, seamless toroidal wrap).
   - Packed runtime textures: `tam_pack_0123.png` (R=`L0`, G=`L1`, B=`L2`, A=`L3`) and `tam_pack_45.png` (R=`L4`, G=`L5`, B=average stroke direction, A=255), with pre-filtered custom mipmaps documented if needed.

2. **Paper / Print / Noise Atlas** — `assets/processed/textures/paper_benday_bluenoise.png`:
   - `512x512` seamlessly tileable RGBA:
     - `R`: Cold-press watercolor paper grain (centered ~0.5)
     - `G`: Rough gouache tooth / fibrous variation
     - `B`: Subtle graphic-novel Ben-Day halftone screen
     - `A`: Void-and-cluster blue noise (for banding-free HDR dithering & stochastic smoke edge breakup)

3. **Headless Blender (`bpy`) Glass Beaker Bong & Gobos** — `assets/processed/bong/` & `assets/processed/gobos/`:
   - `bong_albedo_pm.png` (premultiplied glass tint/water base, edge-dilated)
   - `bong_ink.png` (Blender Freestyle hand-inked outline pass matching Mignola/Hewlett line weight)
   - `bong_refract_normal.png` (screen-space refraction normal map, `+X` right, `+Y` up)
   - `bong_masks.png` (RGBA: `R` = glass Fresnel/thickness, `G` = water volume mask, `B` = milky chamber fill mask, `A` = cone-ember glow mask)
   - `bong_bubbles_atlas.png` (`2048x2048` 4x4 or 8x8 seamless looping water-bubble sprite sheet + `bong_meta.json`)
   - `canopy_gobo_atlas.png` (`1024x1024` seamless animated dappled jarrah/marri gum-leaf shadow gobo loop)

4. **SW WA 33.5°S 24-Hour Solar Color Science** — `assets/processed/luts/`:
   - Computed via `colour-science` using Hosek-Wilkie sky model at latitude **`-33.5°`**, longitude **`115.6°`** (South-Western WA jarrah belt, equinox/late-summer declination).
   - `sw_wa_solar_lut_24h.png` (`256 x 64` or 3D-unwrapped `1024x32` per keyframe — exact layout defined in `solar_params_24h.json`) + `solar_params_24h.json` containing 24 hourly (interpolated continuously) records of:
     - `sun_dir` `[x, y, z]`, `sun_elevation_deg`, `sun_color_linear` (HDR linear RGB), `sky_zenith_linear`, `sky_horizon_linear`, `ambient_ground_linear` (red laterite bounce), `fog_tint_linear`, `tam_shadow_strength`, `ember_spill_gain`, `star_visibility`, `side_monitor_tint_rgb`.
   - AgX / ACES view-transform curve parameters with explicit HDR headroom (`peak_nits: 600–1000`, SDR paper-white `203 nits`) for `DP-1`.

5. **Motion, Speaker & Fluid Prep** — `assets/processed/motion/`, `assets/processed/speakers/`, `assets/processed/fluid/`:
   - Optical-flow maps (`OpenCV` DIS dense flow) between `magpie_idle_slouch` <-> `magpie_head_nod_down`, `magpie_rip_inhale`, `magpie_exhale`: 16-bit RG PNG (`0.5` = zero displacement, `flow_meta.json` stores `max_disp_px`).
   - `speaker_excursion_map.png` (`3840x2160` or cropped bbox + `speakers_meta.json`):
     - `R`, `G`: Unit radial outward direction from cone center `(dx * 0.5 + 0.5, dy * 0.5 + 0.5)`
     - `B`: Radial cone-profile excursion weight (`0` outside surround, peaks at dust-cap / mid-cone roll)
     - `A`: Speaker selector (`0.0` = none, `0.5` = left armrest, `1.0` = right armrest)
   - `curl_noise_256.png` (`256x256` seamlessly toroidal 2D divergence-free curl-noise velocity field generated via `numpy.fft`, RG encoded `0.5 ± 0.5`).
   - `fluid_calibration.json`: Calibrated dimensionless Navier-Stokes constants validated in offline Python simulator (grid size e.g. `480x270`, `dt_ref = 1/120`, `viscosity`, `vorticity_eps`, `buoyancy_y`, `density_dissipation`, `velocity_dissipation`, `speaker_impulse_gain`, `window_drag_gain`, `beak_exhale_gain`, `jacobi_iters`).

6. **Visual QA Artifacts** — `docs/qa/`:
   - Multi-backdrop halo contact sheets (`halo_contact_sheet_<plate>.png`) compositing every processed plate over `#555555`, `#FF7A28`, and `#0A0F1F` at 100% and 400% edge zoom.
   - `tools/qa_wf_audit.py`: Automated `wf-recorder` 120Hz verification script measuring interior window text pixel delta (`max_abs_diff == 0` inside safe text ROI) and Audacious beat-to-cone-excursion latency (`<= 25 ms`).

---

### 5.3 Stage 3 — Claude Fable 5.2 Runtime Architecture & Wire Protocols

#### 5.3.1 Pure-Function-of-Time Cue System
All deterministic animation and QA scrubbing MUST evaluate through a single pure function:
```
CUES(timeOfDay, t, fft) -> CueState
```
- `timeOfDay ∈ [0.0, 24.0)`: Local solar hour (default driven by system clock at `33.5°S, 115.6°E`; overridable via CLI/env/QML scrubber for deterministic QA).
- `t >= 0.0`: Monotonic seconds (fixed seed in headless QA captures).
- `fft`: 16-element float array `[0.0 .. 1.0]` from Audacious FFT daemon (`[0..0]` when Audacious is not playing).
- `CueState` outputs: solar interpolation weights, canopy gobo scroll UV, magpie pose blend (`idle`/`nod`/`rip`/`exhale`/`blink`), bong bubble intensity, chamber milk fill `[0..1]`, cone ember intensity `[0..1]`, beak exhale impulse trigger, active wildlife cameo IDs + normalized progress `[0..1]`, and speaker excursion scalars.

#### 5.3.2 KWin 6 Window-Rect NDJSON Socket Protocol
- **Socket Path:** `$XDG_RUNTIME_DIR/jarrah-haze-kwin.sock` (Unix domain stream socket, newline-delimited JSON, `utf-8`).
- **Update Cadence:** Event-driven on window move/resize/open/close/minimize/raise + 60Hz throttling during interactive drag to compute smoothed velocity `(vx, vy)`.
- **Frame Payload Schema:**
```json
{
  "ts_ms": 1765818398123,
  "output": "DP-1",
  "logical_size": [3840, 2160],
  "windows": [
    {
      "id": "kwin-uuid-1",
      "x": 0.1200,
      "y": 0.0800,
      "w": 0.4200,
      "h": 0.6500,
      "vx": 0.0045,
      "vy": -0.0012,
      "active": true,
      "minimized": false,
      "fullscreen": false,
      "titlebar_h": 0.0160
    }
  ]
}
```
- **Contract Rules:**
  - Maximally `16` visible non-minimized windows on `DP-1` sent per frame (sorted top-to-bottom by stacking order).
  - Velocities `(vx, vy)` are normalized UV units per second, clamped to `[-4.0, 4.0]`.
  - If a fullscreen window covers `DP-1`, both the fluid solver and wisp overlay pause/drop to idle (`0%` GPU waste).

#### 5.3.3 Hybrid Window-Reactive Smoke & Legibility Guarantee
1. **Bottom Wallpaper Layer (`qsb` GLSL, `DP-1`):**
   - 2D Navier-Stokes fluid solver (Eulerian grid, e.g. `480x270` RGBA16F ping-pong FBOs).
   - Open KWin windows act as **solid no-slip obstacles** (smoke flows around borders; dragging a window injects tangential/wake velocity creating comic eddies).
   - Dual speaker armrest nozzles inject directional acoustic pressure waves driven by `bands 0–2`.
   - Beak exhale nozzle injects warm smoke plumes during `mid_rip`/`exhale` cues.
   - Styled with subtle graphic-novel ink-edge contouring (Sobel on smoke density gradient thresholded with blue noise + cold-press grain).
2. **Top Click-Through `layer-shell` Wisp Overlay (`DP-1` only):**
   - Separate lightweight Wayland client using `zwlr_layer_shell_v1` (`ZWLR_LAYER_SHELL_V1_LAYER_OVERLAY`), full-output geometry, **empty `wl_region` input shape** (100% click-through, never steals focus or pointer events).
   - Computes exact signed distance `d_px` to the union of active KWin window rects on `DP-1`:
     - `d_px < 0` (window interior, below titlebar): **strictly `alpha = 0.0`** (guaranteed 0% contrast loss on Konsole/browser text).
     - `0 <= d_px <= 100` (outer border halo + subtle top titlebar edge curl, ~60–100px envelope): smooth bell-curve mask allowing translucent wispy tendrils to lick over window chrome edges without ever encroaching on interior client text.
     - `d_px > 100`: `alpha = 0.0` (bottom wallpaper owns open desktop smoke).

#### 5.3.4 Audacious-Only PipeWire 16-Band FFT Daemon Protocol
- **Gating Rule:** Subscribes to D-Bus MPRIS (`org.mpris.MediaPlayer2.audacious`). Only captures audio from the PipeWire stream whose `application.name` / `application.process.binary` matches `audacious` AND `PlaybackStatus == "Playing"`. When paused/stopped/closed, smoothly decays all bands to `0.0` within `250 ms` and detaches PipeWire capture.
- **Socket Path:** `$XDG_RUNTIME_DIR/jarrah-haze-audio.sock` (NDJSON or fixed binary packet at 60–120Hz; NDJSON preferred for debuggability at ~120Hz small payload):
```json
{
  "ts_ms": 1765818398123,
  "playing": true,
  "bands": [0.72, 0.68, 0.54, 0.41, 0.30, 0.25, 0.22, 0.19, 0.17, 0.15, 0.14, 0.12, 0.10, 0.08, 0.06, 0.04],
  "sub_bass": 0.65,
  "nod_env": 0.48,
  "high_sparkle": 0.13
}
```
- **Band Mapping (Locked):**
  - `bands 0–2` (20–120 Hz sub-bass, fast attack / crisp release): Real-time radial cone excursion + normal tilt on both couch armrest speakers AND dual directional pressure impulses into the Navier-Stokes smoke field.
  - `bands 0–3` (heavily damped low-pass envelope, ~1.5–2.5 Hz cutoff): Lazy stoned magpie head-nod and subtle talon tap.
  - `bands 6–15` (mid-high / air shimmer): Subtle cone-ember flicker, floating dust motes, moth flutter bias, and foreground gum-leaf sway.

#### 5.3.5 Headless Golden-State QA (`tools/snap-stage.sh`)
Must render headless deterministic native **`3840x2160` PNG** captures to `qa_out/stage/` (asserting exact dimensions `3840x2160`, non-blank variance, and exit code 0) for all 6 canonical QA states:

| State Name | `timeOfDay` | `t` (s) | Synthetic `fft` Profile | Key Visual Verification |
| :--- | :---: | :---: | :--- | :--- |
| `dawn` | `6.15` | `12.0` | silent (`0.0`) | Cool SW WA mist, pale pink/gold horizon, soft TAM hatching |
| `noon` | `12.50` | `45.0` | silent (`0.0`) | Crisp high sun, animated dappled gum-leaf shadow gobos, daytime wildlife |
| `golden_hour` | `18.35` | `88.0` | gentle (`0.25`) | WA burnt-orange/magenta sky, dramatic long rim light, warm laterite bounce |
| `night` | `22.75` | `140.0` | silent (`0.0`) | Deep indigo sky, Southern Cross, heavy Mignola TAM cross-hatching, ember 1-bounce orange rim spill |
| `mid_rip` | `21.50` | `203.4` | silent (`0.0`) | Magpie lean-in/exhale, milky bong chamber, active water bubbles, dense bright ember + rising smoke plume |
| `high_bass` | `19.20` | `260.0` | sub-bass peak (`bands 0–2 = 0.95`, `6–15 = 0.60`) | Visible armrest speaker cone excursion + dual directional smoke shockwaves + ember sparkle |

#### 5.3.6 Idempotent Installer & Rollback (`tools/install.sh`)
- `tools/install.sh`:
  - Checks dependencies (`qsb`, Qt6 QML, Plasma 6, KWin 6, PipeWire, Python/Rust/C++ build deps).
  - Backs up current Plasma desktop containment wallpaper config & KWin script state to `~/.local/state/jarrah-haze/backup.json` (only if no active backup exists, preserving original baseline across re-runs).
  - Compiles shaders with `qsb`, installs wallpaper plugin to `~/.local/share/plasma/wallpapers/org.magpie231.jarrahhaze`, installs KWin 6 bridge script, installs & starts user `systemd` units (`jarrah-haze-audio.service`, `jarrah-haze-wisp-overlay.service`).
  - Safe to run repeatedly (idempotent).
- `tools/install.sh --rollback`:
  - Stops and disables user `systemd` units, unloads KWin 6 bridge script, restores baseline Plasma wallpaper (or `BreezeDark` fallback if backup missing), and leaves the desktop clean.

---

## 6. Milestone Sign-Off Checklist

- [x] **M0 — Scaffold & Bible:** Repo created (`Magpie231/jarrah-haze`), `CONTRACT.md`, `AGENTS.md`, `orders/`, and standing prompts pushed.
- [ ] **M1 — Key Art & Raw Plates:** **Wave 1 DONE** (`key_art_master_4k.png` + all 8 core hero/environment plates delivered via Nano Banana; §3 anchor table **LOCKED**). Wave 2 (secondary magpie poses, side extensions, wildlife strips) assigned to Astra 6.3 (`ASTRA-002`).
- [ ] **M2 — Offline Tech-Art & QA (Astra 6.3):** All ink-separated normals, padded premultiplied RGBA, SDFs, 6-level TAMs, Blender bong passes, 33.5°S solar LUTs, speaker maps, curl noise, fluid calibration, and multi-backdrop halo contact sheets verified.
- [ ] **M3 — Runtime Compositor & Systems (Fable 5.2):** Plasma 6 `qsb` wallpaper, `DP-2`/`HDMI-A-1` extensions, KWin 6 NDJSON bridge, click-through `layer-shell` wisp overlay, Audacious-only FFT daemon, all 6 `snap-stage.sh` 4K captures passing, and `--rollback` tested.
- [ ] **M4 — Live 120Hz Hardware Audit:** `wf-recorder` 120Hz capture on RX 7900 XT verifying `<= 4ms` GPU frame time, `0%` interior window text degradation, and live Audacious beat-sync.
