---
order_id: ASTRA-001
agent: astra
status: DONE
priority: P0
version: 2
issued_at: 2026-12-15T17:12:00Z
updated_at: 2026-12-15T17:58:01Z
contract_ref: CONTRACT.md
parallel_bringup_allowed: true
completed_at: 2026-12-15T17:58:01Z
commit_sha: 84a3c8f6cc097f32b61209a427ba7a48122759cf
---

# Order `ASTRA-001` — Offline Tech-Art, Blender, Color Science, Fluid Calibration & Visual QA Pipeline

> **Agent:** ChatGPT Astra 6.3 (`agent: astra`)
> **Single Source of Truth:** Read [`CONTRACT.md`](../../CONTRACT.md) and [`AGENTS.md`](../../AGENTS.md) before executing.
> **Owned Paths:** `scripts/`, `assets/processed/`, `docs/qa/`, `tools/qa_contact_sheets.py`, `tools/qa_wf_audit.py`.

---

## 1. Mission & Parallel Bring-Up Rule

Build the complete, deterministic Python 3.11+ offline tech-art and QA pipeline for **`jarrah-haze`** (`Magpie231/jarrah-haze`), targeting KDE Plasma 6 Wayland on Debian `forky/sid` (AMD RX 7900 XT, Ryzen 7 9800X3D, `DP-1` 3840x2160@120Hz HDR + `DP-2` 1920x1080 + `HDMI-A-1` 1080x1920).

- **WAVE 1 RAW ART & §3 ANCHORS ARE NOW LIVE & LOCKED!**
  - `assets/raw/key_art_master_4k.png` and all **8 core hero/environment plates** (`bg_scarp_ridge.png`, `mid_jarrah_clearing.png`, `ground_laterite_balga.png`, `couch_speakers.png`, `sesh_table.png`, `fg_gum_leaves.png`, `magpie_idle_slouch.png`, `magpie_exhale.png`) are committed at native Nano Banana `1344x756` (exact 16:9).
  - **Run FULL PRODUCTION (`python3 scripts/build_all.py`) right now** on all 8 delivered plates + all plate-independent assets (TAMs, paper/Ben-Day/blue-noise atlas, Blender beaker bong aligned to locked `bong` anchors, canopy gobos, 33.5°S Hosek-Wilkie 24h LUTs, `magpie_idle_slouch <-> magpie_exhale` DIS optical flow, exact radial speaker excursion map from locked `speakers` anchors, curl noise, fluid calibration, and multi-backdrop halo contact sheets)!
  - **Critical Wave 1 Processing Directives:**
    1. **4K Ink-Preserving Upscaling:** Upscale processed `1344x756` plates cleanly to `3840x2160` (e.g., Lanczos / ESRGAN-safe or crisp unsharp-masked ink reconstruction) so `ink_mask.png`, `albedo_pm.png`, `normal.png`, `depth.png`, and `sdf.png` match native `DP-1` 4K resolution with zero blurry ink lines.
    2. **Strict Exterior Flood-Fill Matting (Interior Black Protection):** `magpie_idle_slouch.png` and `magpie_exhale.png` have jet-black plumage and heavy black ink outlines. NEVER use naive luminance thresholding — use exterior border flood-fill + morphological closing / interior hole filling so interior black feathers and ink stay `alpha = 1.0`.
    3. **Upper-Corner Sky Pocket Cleanup:** In `mid_jarrah_clearing.png` (tiny enclosed pale beige/grey sky pockets between the upper outer branches) and `fg_gum_leaves.png` (slight pale wash in top-edge gaps), key out high-luminance low-chroma sky pockets in `v < 0.25` to `alpha = 0` so the live 24h sky shows cleanly through the upper canopy.
    4. **Wave 2 Gracefulness:** Missing Wave 2 plates (`magpie_head_nod_down`, `magpie_rip_inhale`, `magpie_blink`, `side_dp2_1080p`, `side_hdmi_portrait`, `wildlife_*`) must log a clean warning and skip gracefully without failing `build_all.py` — re-running `build_all.py` later will pick them up automatically.

---

## 2. Locked Art Direction & Mandatory Ban List (Enforce with Automated Assertions)

- **Style:** Gritty hand-inked comic / graphic-novel illustration (Mike Mignola / Jamie Hewlett) — heavy expressive ink linework, deep cross-hatched shadow wells, rough gouache/watercolor washes, cold-press paper grain.
- **Hard Rejection Gates:**
  1. **NEVER compute Sobel/Scharr/depth normals over black ink outlines.** Extract `ink_mask` via morphological black-hat and **inpaint** out all ink strokes BEFORE running `Depth-Anything-V2`. Assert no outline craters along `ink_mask` pixels.
  2. **NEVER ship un-padded alpha edges.** Every RGBA plate MUST undergo **>= 16px RGB edge dilation** into transparent pixels BEFORE premultiplying alpha, and pass multi-backdrop halo QA over `#555555`, `#FF7A28`, and `#0A0F1F`.
  3. **NEVER introduce glossy 3D plastic specular highlights or digital airbrush gradients** on organic surfaces or couch fabric. Only the Blender glass beaker bong carries glass refraction/Fresnel, framed by Freestyle ink linework.
  4. **NEVER break coordinate parity.** Canonical `(u, v)` has `(0, 0)` at top-left; normal maps encode `+X` right, `+Y` up, `+Z` toward viewer (`N * 0.5 + 0.5`).

---

## 3. Required Deliverables

Provide a reproducible `scripts/requirements.txt` and master orchestrator `scripts/build_all.py` supporting `--stage <name>`, `--jobs N`, and `--synthetic-test`.

### 3.1 Ink-Separated Plate Processor (`scripts/process_plates.py`)
For every `#000000`-matted plate in `assets/raw/plates/*.png` (and wildlife sheets in `assets/raw/wildlife/*.png`), emit into `assets/processed/plates/<name>/`:
- **`albedo_pm.png`** — Exterior flood-fill / connected-component `#000000` matte keying (preserving interior black ink at `alpha = 1.0`), **>= 16px RGB edge dilation** into transparent pixels, then premultiplied 8-bit RGBA.
- **`ink_mask.png`** — 8-bit single-channel (`255` = ink, `0` = wash/background) via multi-scale `OpenCV`/`scikit-image` morphological black-hat (`cv2.MORPH_BLACKHAT` / `skimage.morphology.black_tophat`) + local-contrast adaptive threshold.
- **`depth.png` (16-bit) & `normal.png` (8-bit RGB, `+X` right, `+Y` up, `+Z` front)** — Dilate `ink_mask` by 2–3px, inpaint all ink strokes (`cv2.inpaint` Telea/NS blend), run **`Depth-Anything-V2`** (`onnxruntime` or `PyTorch`, tiled if needed for 4K) strictly on the **inpainted** image, edge-preserving bilateral smooth for macro 3D form, and derive normals. Include automated assertion confirming no outline-crater gradient spike on `ink_mask` pixels.
- **`sdf.png`** — 16-bit exact Euclidean SDF via `scipy.ndimage.distance_transform_edt` centered at `32768`, range `±64 px` at 4K (`clamp(32768 + dist_px * (32767 / 64.0), 0, 65535)`).

### 3.2 6-Level Hand-Inked Tonal Art Maps & Print Grain Atlas (`scripts/generate_tams.py`) *(Plate-Independent — Produce Now)*
- **`assets/processed/tams/tam_L0.png` .. `tam_L5.png` (`512x512`):** Seamlessly toroidal `pycairo` cross-hatching stack with dip-pen nib pressure taper & jittered cubic Bezier strokes. **Assert strict nesting invariant (`tam_L(k+1) <= tam_L(k)` everywhere).**
- **Packed runtime textures:** `assets/processed/tams/tam_pack_0123.png` (`R=L0, G=L1, B=L2, A=L3`) and `assets/processed/tams/tam_pack_45.png` (`R=L4, G=L5, B=stroke_dir_norm, A=255`).
- **`assets/processed/textures/paper_benday_bluenoise.png` (`512x512` tileable RGBA):** `R` = cold-press watercolor paper grain, `G` = gouache tooth, `B` = rotated Ben-Day halftone screen, `A` = void-and-cluster toroidal blue noise.

### 3.3 Headless Blender (`bpy`) Beaker Bong & Canopy Gobos (`scripts/blender_bong_and_gobos.py`)
Headless execution: `blender --background --python scripts/blender_bong_and_gobos.py -- --contract CONTRACT.md`:
- **`assets/processed/bong/`:**
  - `bong_albedo_pm.png` (smoked borosilicate glass & water base, edge-padded premultiplied RGBA)
  - `bong_ink.png` (**Blender Freestyle** hand-inked outline pass matching Mignola/Hewlett line weight)
  - `bong_refract_normal.png` (clean view-space screen-space refraction normal map, `+X` right, `+Y` up)
  - `bong_masks.png` (`R` = Fresnel/thickness, `G` = water volume, `B` = milky chamber fill, `A` = cone-ember emission)
  - `bong_bubbles_atlas.png` (`2048x2048` 4x4 or 8x8 seamless looping rising-bubble atlas + `bong_meta.json`)
- **`assets/processed/gobos/canopy_gobo_atlas.png`** *(Plate-Independent — Produce Now)*: `1024x1024` seamlessly tileable animated dappled jarrah/marri gum-leaf shadow gobo loop.
- **`scripts/blender_wildlife_helper.py`:** Reusable Freestyle 3D-to-2D ink-pass helper for optional wildlife loops.

### 3.4 SW WA 33.5°S 24-Hour Solar Color Science (`scripts/generate_solar_luts.py`) *(Plate-Independent — Produce Now)*
- Use **`colour-science`** Hosek-Wilkie sky & irradiance model at **`lat = -33.5°`, `lon = 115.6°`** (SW WA jarrah belt, red laterite ground bounce, burnt-orange/magenta WA golden hour, deep Southern Hemisphere indigo night) + ACES/AgX HDR headroom (`600–1000 nits` peak, `203 nits` SDR paper white).
- Export `assets/processed/luts/sw_wa_solar_lut_24h.png` and `assets/processed/luts/solar_params_24h.json` (containing `sun_dir`, `sun_elevation_deg`, `sun_color_linear`, `sky_zenith_linear`, `sky_horizon_linear`, `ambient_ground_linear`, `fog_tint_linear`, `tam_shadow_strength`, `ember_spill_gain`, `star_visibility`, `side_monitor_tint_rgb` for `DP-1`, `DP-2`, `HDMI-A-1`).

### 3.5 Motion Vectors, Speaker Excursion Maps & Fluid Calibration (`scripts/prepare_motion_and_fluid.py`)
- **Optical-Flow Motion Vectors (`assets/processed/motion/`):** Bidirectional `OpenCV` DIS dense flow between `magpie_idle_slouch` <-> `magpie_head_nod_down`, `magpie_rip_inhale`, `magpie_exhale` (16-bit RG PNG + `flow_meta.json`).
- **Radial Speaker Excursion Map (`assets/processed/speakers/`):** From `CONTRACT.md` §3 `speakers.left_armrest` & `speakers.right_armrest` `(u, v, r)` anchors, emit `speaker_excursion_map.png` (`R,G` = unit outward radial dir, `B` = smooth cone displacement profile decaying to `0` at surround rim, `A` = `0.0` none / `0.5` left / `1.0` right) + `speakers_meta.json`.
- **Spectral Toroidal Curl-Noise (`assets/processed/fluid/curl_noise_256.png`)** *(Plate-Independent — Produce Now)*: `256x256` strictly divergence-free toroidal 2D curl noise via `numpy.fft` (assert divergence `< 1e-4` and seam error `== 0`).
- **Offline Navier-Stokes Calibration (`assets/processed/fluid/fluid_calibration.json`)** *(Plate-Independent — Produce Now)*: Validate a `480x270` semi-Lagrangian + Jacobi solver at `dt = 1/120` over 1,000 steps with solid window obstacles, dragged-window wake, and dual speaker impulses; assert zero NaNs/blow-up and emit calibrated constants.

### 3.6 Visual QA Suite (`tools/qa_contact_sheets.py` & `tools/qa_wf_audit.py`)
- **`tools/qa_contact_sheets.py`:** Composite every `albedo_pm.png` over **`#555555`**, **`#FF7A28`**, and **`#0A0F1F`** at 100% + 400% edge zoom into `docs/qa/halo_contact_sheet_<name>.png`, asserting zero dark-fringe rings on boundary pixels (`0.05 < alpha < 0.95`).
- **`tools/qa_wf_audit.py`:** Automated `wf-recorder` 120Hz `DP-1` audit CLI measuring interior Konsole/browser window text pixel delta (`max_abs_diff == 0`) and Audacious bass-transient-to-speaker-excursion lag (`<= 25 ms`).

---

## 4. Acceptance Checklist

- [x] `scripts/build_all.py --synthetic-test` exits `0` and passes every automated assertion.
- [x] Ink-crater automated check passes (no Sobel/normal outline artifacts on `ink_mask`).
- [x] TAM strict nesting invariant passes (`L5 <= L4 <= L3 <= L2 <= L1 <= L0`).
- [x] Spectral curl noise divergence `< 1e-4` and toroidal seam error `== 0`.
- [x] Offline Navier-Stokes 1,000-step stability test passes with zero NaNs and writes `assets/processed/fluid/fluid_calibration.json`.
- [x] Plate-independent assets written cleanly to `assets/processed/` and indexed in `assets/processed/MANIFEST.json`.
- [x] `tools/qa_contact_sheets.py` generates multi-backdrop `#555555` / `#FF7A28` / `#0A0F1F` contact sheets with zero halo assertion failures.
- [x] `tools/qa_wf_audit.py` runs cleanly with `--help` and self-test mode.
- [x] Updated `orders/astra/ASTRA-001.md` frontmatter, `orders/INDEX.md`, and `orders/orders.json` on completion.

---

## Revision Log

- `v2` (`2026-12-15T17:25Z`): **Wave 1 raw art delivered & `CONTRACT.md` §3 anchors locked!** Switched from `--synthetic-test` bring-up to live production run on all 8 core plates + all plate-independent assets; added 4K ink-preserving upscale, interior-black flood-fill matting, and upper-corner sky pocket cleanup directives.
- `v1` (`2026-12-15T17:12Z`): Initial order issued by Tech Art & Engineering Lead.

---

## Completion Receipt

- Completed 2026-12-15T17:58:01Z on `main` in [84a3c8f](https://github.com/Magpie231/jarrah-haze/commit/84a3c8f6cc097f32b61209a427ba7a48122759cf).
- [67 indexed outputs](../../assets/processed/MANIFEST.json) include five 4K maps per Wave 1 plate, nested hatching, print stock, Blender glass passes and bubble atlas, canopy shadows, hourly solar data, bidirectional idle/exhale flow, speaker map, curl noise and fluid calibration.
- The isolated synthetic suite and two consecutive production builds exited 0. Both production manifests matched byte for byte. All eight plates passed the ink-gradient check (maximum 0.00671 against a 0.025 limit). [Eight halo sheets](../../docs/qa/) cover 449,209 boundary pixels on three backgrounds with at most one code value of rounding error.
- All six tonal maps passed nesting. The 480×270 solver remained finite through 1,000 steps at 1/120 s. Curl divergence peaked at 5.55 × 10⁻¹⁷ with zero seam error.
- The recorder CLI help and self-test passed, including rejection of a changed text pixel and 33.33 ms delay. Live DP-1 and Audacious measurements remain part of M4.
- No Wave 1 blockers. [Decoder and build notes](../../scripts/README.md) cover channel layouts and playback. ASTRA-002 owns the remaining assets.
