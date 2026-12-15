---
order_id: ASTRA-003
agent: astra
status: DONE
priority: P0
version: 1
issued_at: 2026-12-15T18:28:00Z
updated_at: 2026-12-15T18:51:13Z
contract_ref: CONTRACT.md
depends_on: []
parallel_bringup_allowed: false
completed_at: 2026-12-15T18:51:13Z
commit_sha: a3e70f3402a13c7c2cb526675d53ce219120ed54
---

# Order `ASTRA-003` — Glass Beaker Bong AAA Comic Polish (3/4 Perspective, Bold Ink Weight & Gouache Glass Body)

> **Agent:** ChatGPT Astra 6.3 (`agent: astra`)
> **Single Source of Truth:** [`CONTRACT.md`](../../CONTRACT.md) and [`AGENTS.md`](../../AGENTS.md).
> **Visual Reference (Mandatory Target):** Crop `assets/raw/key_art_master_4k.png` at `bong.bbox_uvwh` (`[0.6420, 0.5620, 0.0720, 0.2440]`). Compare your output side-by-side against that exact hand-inked beaker bong AND the adjacent ashtray on `assets/raw/plates/sesh_table.png`.

---

## 1. Lead Audit Findings (Why the Current Bong Failed Visual Review)

Side-by-side 400% inspection of `qa_out/stage/noon.png` and `qa_out/stage/mid_rip.png` against `assets/raw/key_art_master_4k.png` identified four concrete defects in `scripts/blender_bong_and_gobos.py` and `scripts/pack_glass.py`:

1. **Flat 0° Orthographic Elevation Camera:** `cam.data.type = "ORTHO"` with `rotation = (pi/2, 0, 0)` makes the bong look like a flat 2D side-elevation diagram (flat rectangular mouthpiece, ruler-flat bottom, flat trapezoid cone bowl) that clashes badly with the **~16–18° elevated 3/4 tabletop perspective** of the sesh table, ashtray, and Key Art bong.
2. **Spindly Wireframe Outlines & Missing Internal Form:** The current `4.5 px` uniform outline looks thin, faint, and computerized next to the heavy Mike Mignola / Jamie Hewlett dip-pen ink strokes (`~9–11 px` at 4K) on the ashtray right next to it, and lacks key internal comic structure: thick double-walled glass inner edges, submerged downstem extending into the water, ice-pinch dimple, elliptical mouthpiece rim opening, elliptical base ring, and curved elliptical water meniscus ink line.
3. **Invisible Flat-Tint Glass Body (`bong_albedo_pm.png`):** A uniform pale teal tint makes the bong vanish into the busy floral couch pattern behind it during daylight (`dawn`/`noon`/`golden_hour`). The Key Art bong reads clearly because of **hand-illustrated comic vertical white/cool-grey gouache wall highlights**, a **chunky thick glass bottom lip**, **muted cool-grey water shading below a curved meniscus**, and a **subtle grounding contact shadow** under the beaker base on the jarrah plank.
4. **Ruler-Flat Horizontal Water/Milk Cut (`bong_masks.png`):** `water = (v > waterline_v)` cuts straight across horizontally instead of following the real **3D elliptical water meniscus** matching the camera tilt.

---

## 2. Required Surgical Fixes (`scripts/blender_bong_and_gobos.py` & `scripts/pack_glass.py`)

Keep the exact output file paths and channel contract in `assets/processed/bong/` so Fable 5.2 consumes them cleanly (document any extra metadata cleanly in `bong_meta.json`):

1. **Match 3/4 Elevated Tabletop Perspective (~16–18° Downward Pitch):**
   - Replace the dead-flat `ORTHO` side camera with a **perspective camera (e.g. `50–65 mm` lens) pitched down `~16–18°`** aimed at the beaker center so:
     - The mouthpiece rim reads as a thick, chunky **elliptical lip with visible top ring & inner rim**.
     - The rounded heavy beaker base reads as a **3D curved elliptical foot** resting naturally on `sesh_table` (`base_center_uv: [0.6800, 0.7850]`).
     - The angled cone piece (`ember_point_uv: [0.6515, 0.6920]`) shows an **open elliptical bowl rim** facing upward-left toward the viewer.
     - Keep overall silhouette & proportions locked cleanly inside `bong.bbox_uvwh` (`[0.6420, 0.5620, 0.0720, 0.2440]`).
2. **Authentic Chunky Borosilicate Geometry + Bold Hand-Inked Freestyle Pass (`bong_ink.png`):**
   - Model real glass wall thickness (outer + inner neck/beaker wall), flared thick mouthpiece ring, chunky rounded beaker bottom, **ice-pinch dimples** near the neck-to-beaker junction, glass ground-joint collar, **submerged glass downstem tube** visibly continuing inside the beaker into the water, angled cone bowl, and an actual **3D elliptical water meniscus disc** at `waterline_v` (`0.7420`).
   - Tune **Blender Freestyle** line sets to match the exact Mignola / Jamie Hewlett comic ink weight of `sesh_table.png`'s ashtray:
     - **Outer silhouette contour:** heavy dip-pen weight (`~9–11 px` at 4K equivalent — scaled to bong render resolution!) with subtle `Calligraphy` + `Perlin Noise 1D` hand-inked pressure variation (NEVER sterile CAD uniform thickness!).
     - **Internal detail strokes** (inner glass wall thickness, mouthpiece lip ellipse, ice-pinch dimple, submerged downstem edges, ground-joint rim, cone-bowl rim ellipse, and curved water meniscus ellipse): crisp medium nib weight (`~4–6 px` at 4K equivalent).
     - Ensure `bong_ink.png` has high-contrast pitch-black strokes (`0` ink on `255` white, cleanly anti-aliased, zero faint grey washout).
3. **Comic Gouache Glass Body, Vertical Rim Highlights & Base Contact Shadow (`bong_albedo_pm.png`):**
   - Replace the flat teal fill with an authentic hand-illustrated comic glass wash matching `key_art_master_4k.png`:
     - Cool smoked-white / pale-slate vertical glass wall highlights along the thick left/right neck & beaker edges and bottom glass rim (giving immediate silhouette readability over the floral couch even in bright noon light!).
     - Subtle cool blue-grey gouache water shading below the curved elliptical meniscus.
     - Crisp subtle dark-brown/ink grounding contact shadow ellipse directly underneath the beaker base (so it sits solidly on the jarrah plank instead of floating!).
     - Subtle cold-press tooth so it blends seamlessly with the surrounding comic plates.
     - Keep edge dilation >= 16px before premultiply; zero glossy 3D CGI plastic specular blobs!
4. **Curved 3D Elliptical Water & Chamber Masks (`bong_masks.png`):**
   - Derive `G` (water volume mask) and `B` (milky chamber mask) directly from the **3D elliptical water meniscus plane** (so water and rising chamber milk curve naturally with the beaker perspective instead of forming a flat horizontal bar!).
   - Keep `R` (Fresnel/thickness) clean and `A` (cone-ember emission mask) tightly conformed to the **open elliptical cone bowl interior** at `ember_point_uv: [0.6515, 0.6920]`.
   - Keep `bong_refract_normal.png` smooth, artifact-free view-space glass normals (`+X` right, `+Y` up).
5. **Visual Proof QA Strip (`docs/qa/bong_polish_compare.png`):**
   - Generate a 400%-zoomed side-by-side QA image comparing:
     1. `assets/raw/key_art_master_4k.png` bong crop (Target Reference)
     2. New `bong_ink.png`
     3. New `bong_albedo_pm.png` + `bong_ink.png` composited directly over `sesh_table` + `couch_speakers` (daylight test)
     4. Multi-backdrop halo check (`#555555`, `#FF7A28`, `#0A0F1F`)

---

## 3. Acceptance Checklist

- [x] `scripts/blender_bong_and_gobos.py` & `scripts/pack_glass.py` updated to 3/4 elevated perspective (~16–18° pitch), thick borosilicate geometry (inner walls, submerged downstem, ice-pinch, curved meniscus, open elliptical mouthpiece & cone bowl), bold Mignola/Hewlett Freestyle ink weight, gouache glass highlights + base contact shadow, and curved elliptical masks.
- [x] Re-run bong build & update `assets/processed/bong/*` and `assets/processed/MANIFEST.json`.
- [x] Multi-backdrop halo QA (`#555555`, `#FF7A28`, `#0A0F1F`) passes with zero halo failures.
- [x] `docs/qa/bong_polish_compare.png` generated and visually verified to match the Key Art bong's perspective, ink weight, and comic readability.
- [x] Updated `orders/astra/ASTRA-003.md` frontmatter (`status: DONE`), `orders/INDEX.md`, and `orders/orders.json` on completion.

---

## Revision Log

- `v1` (`2026-12-15T18:28Z`): Issued by Tech Art & Engineering Lead after visual inspection of `qa_out/stage/` 4K captures against `assets/raw/key_art_master_4k.png`.

---

## Completion Receipt

- Completed at `2026-12-15T18:51:13Z` on `main` in [`a3e70f3402a13c7c2cb526675d53ce219120ed54`](https://github.com/Magpie231/jarrah-haze/commit/a3e70f3402a13c7c2cb526675d53ce219120ed54).
- The Blender render uses a 62 mm perspective camera pitched down 17°. The 552 × 1054 passes retain the contract crop and anchors. Freestyle calligraphy and Perlin noise vary the 9–11 px contour and 4–6 px detail strokes at 4K. Median measured neck widths were 10 px and 4.5 px.
- Reviewed the [400% comparison](../../docs/qa/bong_polish_compare.png) against the key art and adjacent ashtray. The open rings, submerged stem, curved surface and pale wall streaks remain distinct against the couch and table. The contact shadow sits under the base.
- Zero halo failures across `#555555`, `#FF7A28` and `#0A0F1F` at full, half and quarter size. The glass edge matched the nearest fully covered pigment. A deliberately darkened edge failed the check as expected.
- Repeat production builds yielded identical glass and proof checksums. The synthetic build passed, and `scripts/verify_wave2.py` verified all 134 manifest entries. The existing Plasma packer loaded the processed glass and bubbles in an isolated output directory.

### Handoff to FABLE-002

Use inverted ink coverage for the unlit strokes and retain the contact shadow in the premultiplied albedo. In the source masks, R is glass thickness, G includes the projected meniscus, B excludes the water and A follows the bowl aperture. The [metadata](../../assets/processed/bong/bong_meta.json) records the camera and channel layout. Shader integration, the ember seam and live 4K captures remain with [FABLE-002](../fable/FABLE-002.md).
