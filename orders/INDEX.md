# Outstanding Orders Registry (`orders/INDEX.md`)

> **Agents:** Filter by your `Agent` column for any row with `Status` = **`OPEN`** or **`REVISION_REQUESTED`**. Machine-readable mirror: [`orders/orders.json`](orders.json). Protocol: [`AGENTS.md`](../AGENTS.md).

## Active Queue

| Order ID | Agent | Status | Priority | Parallel Mode Allowed? | Updated (UTC) | Order File | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`ASTRA-001`** | `astra` | **`OPEN`** | `P0` | **Wave 1 Production Live** (8 core plates + locked §3 anchors) | `2026-12-15T17:25Z` | [`orders/astra/ASTRA-001.md`](astra/ASTRA-001.md) | **v2:** Run full offline tech-art pipeline on Wave 1 raw plates (4K ink-preserving upscale, flood-fill matte + sky-pocket cleanup, Depth-Anything-V2 ink-separated normals, SDFs, 6-level TAMs, Blender beaker bong & gobos, 33.5°S Hosek-Wilkie 24h LUTs, idle<->exhale DIS flow, locked speaker excursion map, curl noise, fluid calibration, halo/wf-recorder QA) |
| **`FABLE-001`** | `fable` | **`OPEN`** | `P0` | Yes (`--dev-placeholders` while Astra processes Wave 1; §3 anchors locked) | `2026-12-15T17:25Z` | [`orders/fable/FABLE-001.md`](fable/FABLE-001.md) | **v2:** Build Plasma 6 multi-pass `qsb` GLSL compositor bound to locked §3 anchors (`DP-1`/`DP-2`/`HDMI-A-1`), 2D Navier-Stokes smoke solver, KWin 6 NDJSON bridge, click-through `layer-shell` SDF wisp overlay, Audacious-only 16-band PipeWire FFT daemon, `tools/snap-stage.sh`, and `tools/install.sh --rollback` |

## Completed / Archived Orders

*(None yet.)*
