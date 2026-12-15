# Wave 2 art and verification

[ASTRA-002](../../orders/astra/ASTRA-002.md) adds 12 source PNGs. Run `python scripts/build_all.py --wave2-handoff` from the [build environment](../../scripts/README.md) to regenerate the processed assets, contact sheets, manifest and alignment report. Run `python scripts/verify_wave2.py` to audit a built checkout without running inference again.

## Registered poses

| Blink | Nod and tap | Lean forward |
| --- | --- | --- |
| ![Closed eyelid](../../assets/raw/plates/magpie_blink.png) | ![Head down and toe lifted](../../assets/raw/plates/magpie_head_nod_down.png) | ![Seated lean toward the mouthpiece](../../assets/raw/plates/magpie_rip_inhale.png) |
| [Inspect edges](halo_contact_sheet_magpie_blink.png) | [Inspect edges](halo_contact_sheet_magpie_head_nod_down.png) | [Inspect edges](halo_contact_sheet_magpie_rip_inhale.png) |

The blink uses just the registered eyelid patch from the new cel. The nod rotates the idle head 13.5° clockwise and the upper talon 16.5° counterclockwise about the contract pivots, tapering the warp at the collar and ankle. The torso and wings remain pixel-locked. The forward lean is registered at the seat and mouthpiece. The large head displacement uses an affine alignment of the eye, bill and crown before DIS refinement.

The [motion report](wave2_motion.json) compares the total absolute grayscale error after flow compensation with the error between the static plates. Lower is better. Every direction must improve alignment by at least 10%. The report also checks the two fitted eye and bill landmarks against the decoded flow. These are registration checks. Visual timing and occlusion during playback still depend on the compositor.

All eight [flow maps](../../assets/processed/motion/) share one signed displacement scale. Load the new `max_disp_px` together with the maps, including the re-encoded Wave 1 exhale pair. Read both colour channels at 16-bit precision to preserve the small movements.

## Secondary outputs

| DP-2 · 1920 × 1080 | HDMI-A-1 · 1080 × 1920 |
| --- | --- |
| <img src="../../assets/raw/plates/side_dp2_1080p.png" width="480" alt="Landscape jarrah clearing"> | <img src="../../assets/raw/plates/side_hdmi_portrait.png" width="152" alt="Portrait jarrah trunk"> |
| [Inspect edges](halo_contact_sheet_side_dp2_1080p.png) | [Inspect edges](halo_contact_sheet_side_hdmi_portrait.png) |

Both plates use the [shared solar table](../../assets/processed/luts/solar_params_24h.json). Their black sky areas are transparent in the processed albedos.

## Wildlife

The seven existing ImageGen studies were supplied as 2 × 2 pose sheets in the workspace. Their original generation prompts were unavailable. Each row below links to the edge check for a newly registered horizontal strip. Play the four 512 × 512 frames left to right with the [species timing and schedule](../../assets/processed/wildlife/wildlife_meta.json). Periods are in seconds. Each frame is processed independently to isolate its depth and distance field.

| Species and edge check | Source strip |
| --- | --- |
| [Western grey kangaroo](halo_contact_sheet_wildlife_roo.png) | ![Western grey kangaroo cycle](../../assets/raw/wildlife/wildlife_roo.png) |
| [Splendid fairy-wren](halo_contact_sheet_wildlife_fairywren.png) | ![Splendid fairy-wren cycle](../../assets/raw/wildlife/wildlife_fairywren.png) |
| [Red-tailed black cockatoo](halo_contact_sheet_wildlife_cockatoo.png) | ![Red-tailed black cockatoo cycle](../../assets/raw/wildlife/wildlife_cockatoo.png) |
| [Bobtail skink](halo_contact_sheet_wildlife_bobtail.png) | ![Bobtail skink cycle](../../assets/raw/wildlife/wildlife_bobtail.png) |
| [Sugar glider](halo_contact_sheet_wildlife_sugarglider.png) | ![Sugar glider cycle](../../assets/raw/wildlife/wildlife_sugarglider.png) |
| [Tawny frogmouth](halo_contact_sheet_wildlife_frogmouth.png) | ![Tawny frogmouth cycle](../../assets/raw/wildlife/wildlife_frogmouth.png) |
| [Bush moth](halo_contact_sheet_wildlife_moths.png) | ![Bush moth cycle](../../assets/raw/wildlife/wildlife_moths.png) |

## Built-in ImageGen prompts

The first two edits use the idle bird. The lean also uses the master art for context. The two environment edits reference the clearing and foreground leaf plates.

### Blink

> Precision edit to this existing animation cel. Close the visible red eye of the Australian magpie fully in a relaxed blink: replace the red iris AND pupil with a dark blue-grey feathered eyelid and a decisive curved black ink stroke for the closed lid with one thin cool charcoal highlight on the fold. No red or orange should remain. No other changes whatsoever. Preserve the identical beak, head angle, face, expression, feathers, pose and character scale, exact 16:9 framing and solid black background of the original.

### Lean forward

> Edit the first image, the isolated magpie character, using the second image only for pose context, to create ONE new pose sprite for a layered cartoon wallpaper. Full 16:9 wide canvas filled with PURE solid #000000 black background. Repose the same seated anthropomorphic southwestern white-backed Australian magpie, same anatomy, same sizes and proportions and same inky black feathers with white shoulder, nape, mantle, wing stripe, same heavy-lidded red amber eye squinted. It is still seated on an INVISIBLE couch, but bend the torso forward and right from its original pelvis, head and beak stretching right and angled downward toward an INVISIBLE drinking straw. The tip of the silvery black-tipped beak must be exactly at 68% canvas width and 57% canvas height. The far wing-hand extends forward toward that point, fingers curling just below the beak. Closest wing stays propped back on invisible armrest. Preserve feet and tail in the original position, hips at 43% across, 63% down. Maintain the same hand-drawn jagged ink contours, muted blue-charcoal gouache feather highlights and hatching. Show ONLY the complete bird surrounded by large uninterrupted pure black empty margins, no other objects. No props, no furniture, no straw, no smoke, no atmosphere, no shadows, no text. Flat neutral lighting.

### Landscape

> Adapt these two Australian bush illustration layers into one full bleed dark side-monitor plate. Match the references' hand inked dry taper, black hatch shadows, rough mottled gouache and restrained subdued charcoal olive sage, bark umber and burnt ochre palette. Moody low-contrast forest-edge. Important: all sky including the gaps between branches must be absolutely pure flat solid #000000 black matte. Soft flat even diffuse light, no directional shadows, no gradients, no effects, no glow, no haze, no stars. No people, animals, words or manmade objects. Keep the centre calm and open. Make a WIDE LANDSCAPE 16:9 plate. Irregular eucalyptus boughs with clusters of hanging long lance-shaped gum leaves draping from top corners, two rough tall southwest Western Australian jarrah trees along the left border and a more distant marri to right, charred skirted balga grasstree, banksia cones and spiky bushes along a thin red dirt ridge at bottom edge. Keep central half almost entirely pure black sky space framed by these dark detailed borders.

### Portrait

> Adapt these two Australian bush illustration layers into one full bleed dark side-monitor plate. Match the references' hand inked dry taper, black hatch shadows, rough mottled gouache and restrained subdued charcoal olive sage, bark umber and burnt ochre palette. Moody low-contrast forest-edge. Important: all sky including the gaps between branches must be absolutely pure flat solid #000000 black matte. Soft flat even diffuse light, no directional shadows, no gradients, no effects, no glow, no haze, no stars. No people, animals, words or manmade objects. Keep the centre calm and open. Make a very TALL NARROW PORTRAIT 9:16 wallpaper with a single dramatically tall twisting old gnarled jarrah trunk running up the right edge from red laterite earth at bottom to beyond the top of the picture, overhanging eucalyptus gum-leaf clusters reaching across top, and a full balga grass tree with burnt black skirt and a flower spike on the lower left and small tufts of dry grass, banksia saplings and scattered rocks at the bottom. Central negative space is pure black.
