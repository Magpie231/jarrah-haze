---
order_id: FABLE-002
agent: fable
status: DONE
priority: P0
version: 1
issued_at: 2026-12-15T18:28:00Z
updated_at: 2026-12-15T19:04:30Z
contract_ref: CONTRACT.md
depends_on:
  - ASTRA-003
parallel_bringup_allowed: false
completed_at: 2026-12-15T19:04:30Z
commit_sha: 67c7375629e0931b97938f02407e34bedbe999b0
---

# Order `FABLE-002` — Bong Shader Polish (Zero Halo Seam, Full Comic Ink Contrast & Curved Meniscus) + 4K Re-Capture

> **Agent:** Claude Fable 5.2 (`agent: fable`)
> **Dependency:** Execute immediately after **`ASTRA-003`** is marked `DONE` on `main` (pull `main` first to consume Astra's upgraded 3/4-perspective `assets/processed/bong/*` passes).
> **Single Source of Truth:** [`CONTRACT.md`](../../CONTRACT.md) and [`AGENTS.md`](../../AGENTS.md).

---

## 1. Lead Audit Findings (`shaders/bong_glass.frag` & `qa_out/stage/`)

Visual inspection of `qa_out/stage/noon.png` and `qa_out/stage/mid_rip.png` caught three shader/compositing issues in the bong pass that must be fixed alongside `ASTRA-003`'s upgraded Blender assets:

1. **Hard Rectangular Quad Seam on Cone-Ember Halo (`mid_rip.png`):**
   - In `shaders/bong_glass.frag` lines 74–82, the additive ember halo (`exp(-dot(de, de) / ...)`) extends past the left boundary of the tight `uRect` bong quad (`u = 0.6420`), creating a visible **sharp vertical rectangular cutoff seam** just left of the cone bowl in `mid_rip.png` and `night.png`.
2. **Washed-Out Ink & Low Daylight Readability:**
   - The Freestyle ink outline (`aux.b`) was composited at `0.95` and looked thin/pale against bright backgrounds and bright milk/ember glow, while `uAtlas.w` glass tint opacity was too low, letting the busy floral couch pattern behind the bong overpower the beaker silhouette in `dawn`, `noon`, and `golden_hour`.
3. **Ruler-Flat Horizontal Milk Fill Line:**
   - `h = (uGlass.x - cuv.y) / span` creates a flat horizontal milk-to-water cutoff instead of conforming smoothly to Astra's new curved 3D elliptical water meniscus in `bong_masks.png`.

---

## 2. Required Surgical Fixes

1. **Eliminate the Rectangular Ember Halo Seam Completely:**
   - Either expand the bong `ShaderEffect` quad margin cleanly around `uRect` (remapping `tc` back into `[0, 1]` inside `uRect` with transparent clamp outside, while allowing `halo` to decay smoothly to `0.0` well before the expanded quad edges) OR multiply `halo` by a smooth radial + quad-edge fade (`smoothstep(0.0, 0.12, min(min(tc.x, 1.0 - tc.x), min(tc.y, 1.0 - tc.y)))`) AND let the full-canvas lighting pass carry the wide ambient ember spill. **Assert zero visible rectangular seam around `bong.bbox_uvwh` in `night.png` and `mid_rip.png`.**
2. **Full-Strength Unlit Comic Ink & Gouache Glass Readability (`shaders/bong_glass.frag`):**
   - Blend Astra's upgraded `bong_albedo_pm.png` comic glass highlights, cool water tint, and base contact shadow cleanly over the subtle refracted background so the beaker reads unmistakably as a bold hand-inked comic glass prop in **all** lighting states (`dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`).
   - Preserve the grounding contact shadow beneath the beaker base (outside the refracted glass interior) so the bong sits solidly on the jarrah plank.
   - Composite `bong_ink` (`aux.b`) **last**, at full crisp Mignola ink strength (`1.0`, never washed out by milk or ember spill, except a subtle warm rim kiss on the cone bowl interior when lit).
3. **Curved Elliptical Milk & Water Meniscus Integration:**
   - Let Astra's upgraded curved elliptical `water` and `chamber` masks in `bong_masks.png` govern the exact curved boundary between water/bubbles and rising chamber milk (plus subtle meniscus wobble during `mid_rip` so milk swells organically up the neck without any flat horizontal bar artifact).
   - Ensure `bong_bubbles_atlas.png` bubbles stay strictly confined inside the curved `water` mask and read clearly during `mid_rip`.
4. **Rebuild & Re-Verify All 6 Native 4K Golden Captures:**
   - Re-pack runtime assets (`plasma/tools/pack-assets.py`), recompile shaders (`shaders/build.sh` — `0` warnings/errors), and re-run **`tools/snap-stage.sh`** for all 6 native `3840x2160` states (`dawn`, `noon`, `golden_hour`, `night`, `mid_rip`, `high_bass`).
   - Generate a zoomed 400% verification crop (`docs/qa/bong_runtime_compare.png`) showing `key_art_master_4k.png` bong vs updated `noon.png` bong vs updated `mid_rip.png` bong, confirming bold comic ink match and zero rectangular halo seam.

---

## 3. Acceptance Checklist

- [x] `ASTRA-003` outputs pulled from `main` and repacked cleanly (`0` placeholders).
- [x] `shaders/build.sh` compiles all `qsb` shaders with `0` warnings/errors.
- [x] Zero rectangular quad/halo seam visible around the bong in `night.png`, `mid_rip.png`, and `high_bass.png`.
- [ ] Bong ink weight, 3/4 elliptical perspective, glass highlights, grounding shadow, curved water/milk meniscus, and ember glow visually match `assets/raw/key_art_master_4k.png` across all 6 states.
- [x] `tools/snap-stage.sh` passes all 6 native `3840x2160` assertions.
- [x] `docs/qa/bong_runtime_compare.png` saved for Lead visual sign-off.
- [x] Updated `orders/fable/FABLE-002.md` frontmatter (`status: DONE`), `orders/INDEX.md`, and `orders/orders.json` on completion.

---

## Revision Log

- `v1` (`2026-12-15T18:28Z`): Issued by Tech Art & Engineering Lead after 400% visual audit of `qa_out/stage/noon.png` and `mid_rip.png`.

---

## Completion Receipt

- **Completed At (UTC):** 2026-12-15T19:04:30Z
- **Commit SHA / Branch:** [67c7375](https://github.com/Magpie231/jarrah-haze/commit/67c7375629e0931b97938f02407e34bedbe999b0) on `main`.
- **Shader & Quad Seam Fix Summary:**
  - Seam: the bong quad now extends 0.04 u past the texture rect on every side. The ember halo decays inside that margin and is faded to exactly zero at the quad edge.
  - Ink: composited last at 1.0. The halo no longer adds light over ink. In `noon`, `golden_hour`, `night`, `mid_rip` and `high_bass` the median luminance of the bong's ink core is within 8 code values of the couch's darkest ink. In `dawn` it is higher (54 against 32) because ground mist drifts in front of the bong.
  - Glass: Astra's gouache albedo and contact shadow composite over a softened refraction of the scene, with highlights and shadow at full coverage and the wall tint at 0.62.
  - Milk: the lower edge is the curved chamber mask. The upper edge is an ellipse computed per row from the chamber's width and the camera's 17° pitch, with the top surface slightly lighter than the body. `pack-assets.py` writes this cross-section as `bong_body.png`.
  - Bubbles: confined to the water mask and enlarged to about 10 px at 4K.
  - `shaders/build.sh`: 20 sources, 0 diagnostics. `pack-assets.py`: 33 inputs processed, 0 placeholders.
- **`tools/snap-stage.sh` & `docs/qa/bong_runtime_compare.png` Verification Summary:**
  - `tools/snap-stage.sh` passes for all six native 3840x2160 states.
  - It now also renders `night`, `mid_rip` and `high_bass` without the bong pass and checks the difference. At the quad edge the pass adds 0.0 code values in all three. Across the texture rect the largest persistent step is 2.0, 3.0 and 2.0 code values (limit 6).
  - Negative control: frames rendered with the previous shader score 26, 42 and 15 on the same check and fail it.
  - [`docs/qa/bong_runtime_compare.png`](../../docs/qa/bong_runtime_compare.png) (6960x3036) shows the key art, `noon` and `mid_rip` at 400%, generated by `plasma/tools/bong-compare.py`.
- **Notes for Lead (Ready for M4 Live Install?):**
  - One checklist item is left unticked for your visual sign-off: the match to the key art. Two differences are visible in the comparison sheet. The runtime ink is much heavier than the key art's thin line, as `ASTRA-003` specified. The `noon` glass is a cooler grey-blue than the key art's pale glass.
  - The key art file is 1344x756, so its panel is a resample, not a 4K reference.
  - Nothing was installed on the live desktop for this order; all verification is headless. The live items left open in `FABLE-001` (fullscreen pause, overlay sleep and wake, drag wakes, 120 Hz pacing) are still open.
  - `tools/install.sh` applies the current build and `--rollback` undoes it.
