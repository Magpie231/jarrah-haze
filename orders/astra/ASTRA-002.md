---
order_id: ASTRA-002
agent: astra
status: DONE
priority: P1
version: 1
issued_at: 2026-12-15T17:28:00Z
updated_at: 2026-12-15T18:11:38Z
contract_ref: CONTRACT.md
depends_on: []
parallel_bringup_allowed: true
completed_at: 2026-12-15T18:11:38Z
commit_sha: c5222c5fe91179d3e2ceace8bfab01df2bf943ca
---

# Order `ASTRA-002` — Wave 2 Raw & Processed Asset Completion (Nano Banana Quota Handoff)

> **Agent:** ChatGPT Astra 6.3 (`agent: astra`)
> **Why Issued:** Nano Banana hit its 5-hour quota limit immediately after delivering Wave 1 (`key_art_master_4k.png` + all 8 core hero/environment plates). To keep production moving with zero stall, you are authorized to author the remaining Wave 2 plates directly, matching the exact Mike Mignola / Jamie Hewlett hand-inked comic + rough gouache wash aesthetic of `assets/raw/key_art_master_4k.png`, and then run them straight through your `ASTRA-001` processing & halo-QA pipeline (`scripts/build_all.py`).
> **Single Source of Truth:** [`CONTRACT.md`](../../CONTRACT.md) and [`AGENTS.md`](../../AGENTS.md).

---

## 1. Style-Lock & Mandatory Ban List

Every asset produced under `ASTRA-002` MUST:
1. Match the exact hand-inked dip-pen line weight, cross-hatched shadow wells, rough gouache/watercolor wash palette, and cold-press paper feel of `assets/raw/key_art_master_4k.png` and Wave 1 plates in `assets/raw/plates/`.
2. Be saved first as raw `#000000`-matted PNGs in `assets/raw/plates/` or `assets/raw/wildlife/`, then processed through `scripts/build_all.py` into `assets/processed/` (edge-padded premultiplied RGBA, crisp `ink_mask.png`, ink-separated `normal.png`, exact `sdf.png`, plus passing `#555555` / `#FF7A28` / `#0A0F1F` multi-backdrop halo contact sheets).
3. Obey the Ban List strictly: **ZERO glossy 3D plastic, ZERO airbrush gradients, ZERO baked smoke/glow/sunbeams, ZERO un-padded alpha edges.**

---

## 2. Deliverables

### 2.1 Secondary Modular Magpie Poses (`assets/raw/plates/`)
All 3 MUST be **pixel-registered** to `assets/raw/plates/magpie_idle_slouch.png` (`1344x756` raw -> `3840x2160` processed) on pure `#000000` matte with zero baked smoke or glow:

1. **`assets/raw/plates/magpie_blink.png`**
   - Identical body, head, wings, and talons to `magpie_idle_slouch.png`; ONLY the heavy-lidded red-amber eye at `eye_center_uv: [0.3720, 0.3260]` is smoothly closed with crisp hand-inked comic eyelid fold lines.
   - *(Recommended method: surgical ink-matched edit directly over `magpie_idle_slouch.png` for 100% pixel lock.)*
2. **`assets/raw/plates/magpie_head_nod_down.png`**
   - Identical torso & draped wings to `magpie_idle_slouch.png`, with:
     - Head tilted lazily downward ~12–15° around `head_pivot_uv: [0.3650, 0.3750]` (heavy stoned beat-nod, seamless neck feather ink bridge).
     - Upper propped right talon lifted ~15–18° around `talon_tap_pivot_uv: [0.5780, 0.6080]` mid beat-tap.
   - *(Recommended method: articulated rigid/MLS rig-warp from `magpie_idle_slouch.png` + hand-inked seam repair, OR Astra image generation locked to `magpie_idle_slouch.png` — must produce clean, artifact-free bidirectional OpenCV DIS optical flow against `magpie_idle_slouch.png`.)*
3. **`assets/raw/plates/magpie_rip_inhale.png`**
   - Same white-backed SW WA magpie anchored in the same couch seat, leaning torso and head forward/right toward `bong.mouthpiece_uv: [0.6800, 0.5700]` with right wing-hand reaching toward the bong and eyes squinted in focus. **ZERO baked smoke, ZERO baked ember glow.**

### 2.2 Secondary Monitor Dark SW WA Bush Edge Extensions (`assets/raw/plates/`)
Synced to the exact same 24-hour `solar_params_24h` LUT & ambient tint on `DP-2` and `HDMI-A-1`:

4. **`assets/raw/plates/side_dp2_1080p.png` (`1920x1080` landscape)**
   - Moody, low-visual-clutter dark SW WA jarrah/marri trunks, charred balga grasstree silhouettes, banksia foliage, and overhanging gum leaves framing the outer borders on a pure `#000000` sky matte (leaving calm central breathing room for secondary-monitor desktop windows).
   - *(May be generated via Astra image generation referencing `mid_jarrah_clearing.png` + `fg_gum_leaves.png`, OR cleanly kitbashed/re-inked from Wave 1 bush plates so ink weight & palette match 100%.)*
5. **`assets/raw/plates/side_hdmi_portrait.png` (`1080x1920` portrait)**
   - Vertical portrait composition of a tall gnarled jarrah trunk, overhanging eucalyptus gum-leaf clusters at top, and a balga grasstree + red laterite ground strip at bottom, on a pure `#000000` sky matte.

### 2.3 Bespoke Wildlife Cameo Sprite Sheets (`assets/raw/wildlife/`)
Generate clean, seamlessly looping horizontal animation strips (`4` to `8` evenly spaced frames per sheet, with accompanying `assets/processed/wildlife/wildlife_meta.json` specifying `frame_count`, `frame_w`, `frame_h`, `fps`, `period`, and `schedule: "day" | "night"`).

You may author these using **headless Blender (`bpy`) with Freestyle hand-inked outlines + flat gouache toon shading** (`scripts/blender_wildlife_helper.py`) OR **Astra native image generation** referencing `key_art_master_4k.png` — whichever yields cleaner, sharper Mignola/Hewlett hand-inked comic silhouettes on pure `#000000` matte!

**Daytime Cameos (`Dawn -> Golden Hour`):**
6. **`assets/raw/wildlife/wildlife_roo.png`** — Western Grey Kangaroo (*Macropus fuliginosus*) side-profile hop/graze loop.
7. **`assets/raw/wildlife/wildlife_fairywren.png`** — Bright cobalt-blue male Splendid Fairy-Wren (*Malurus splendens*) perch-hop/flit loop.
8. **`assets/raw/wildlife/wildlife_cockatoo.png`** — Red-Tailed Black Cockatoo (*Calyptorhynchus banksii*, jet-black plumage with crisp scarlet tail band) slow wing-flap flight cycle.
9. **`assets/raw/wildlife/wildlife_bobtail.png`** — WA Bobtail Skink (*Tiliqua rugosa*, pinecone scales, stubby tail, subtle blue tongue flick on 1 frame) slow lumbering crawl cycle.

**Dusk / Night Cameos:**
10. **`assets/raw/wildlife/wildlife_sugarglider.png`** — Sugar Glider (*Petaurus breviceps*) silent outstretched patagium glide loop.
11. **`assets/raw/wildlife/wildlife_frogmouth.png`** — Tawny Frogmouth (*Podargus strigoides*) perched motionless idle + slow blink / slight head-turn loop.
12. **`assets/raw/wildlife/wildlife_moths.png`** — Small ochre/brown Australian bush moth wing-flutter loop (**NO glow baked in** — ember glow is applied live in shader).

---

## 3. Acceptance Checklist

- [x] All 3 secondary magpie poses (`magpie_blink`, `magpie_head_nod_down`, `magpie_rip_inhale`) saved in `assets/raw/plates/`, processed into `assets/processed/plates/`, and bidirectional DIS optical-flow maps exported in `assets/processed/motion/`.
- [x] `side_dp2_1080p.png` (`1920x1080`) and `side_hdmi_portrait.png` (`1080x1920`) saved in `assets/raw/plates/` and processed into `assets/processed/plates/`.
- [x] All 7 wildlife cameo sprite sheets saved in `assets/raw/wildlife/`, processed into `assets/processed/wildlife/` with `wildlife_meta.json`.
- [x] Every Wave 2 plate passes multi-backdrop halo contact sheet verification (`#555555`, `#FF7A28`, `#0A0F1F`) in `docs/qa/`.
- [x] `assets/processed/MANIFEST.json` updated with all Wave 1 + Wave 2 assets.
- [x] Updated `orders/astra/ASTRA-002.md` frontmatter, `orders/INDEX.md`, and `orders/orders.json` on completion.

---

## Revision Log

- `v1` (`2026-12-15T17:28Z`): Issued by Tech Art & Engineering Lead to hand off Wave 2 secondary poses, side-monitor extensions, and wildlife strips to Astra 6.3 while Nano Banana is on quota cooldown.

---

## Completion Receipt

- Completed 2026-12-15T18:11:38Z on `main` in [c5222c5](https://github.com/Magpie231/jarrah-haze/commit/c5222c5fe91179d3e2ceace8bfab01df2bf943ca).
- [Artwork, prompts and edge checks](../../docs/qa/Wave-2.md) cover the registered eyelid edit, articulated head and talon rotation, ImageGen forward lean and two ImageGen monitor extensions. Seven existing ImageGen wildlife studies were registered and repacked into four-frame horizontal strips with [playback metadata](../../assets/processed/wildlife/wildlife_meta.json).
- The full `--wave2-handoff` build and isolated synthetic suite passed. All 134 entries in the [combined manifest](../../assets/processed/MANIFEST.json) passed checksum verification. All 302,220 Wave 2 boundary pixels passed on the three QA backdrops with at most one code value of rounding error.
- [Six bidirectional DIS maps](../../docs/qa/wave2_motion.json) improved alignment over static plates. The forward lean uses registered facial landmarks and local DIS refinement. The decoded eye and bill landmarks were within 0.31 px of their targets in both directions at 4K.
- No offline blockers. Use the new motion map scale from `flow_meta.json` for every pose, including the re-encoded exhale pair. Live compositor timing and playback belong to the runtime and hardware checks.
