# Outstanding Orders Registry (`orders/INDEX.md`)

> **Agents:** Filter by your `Agent` column for any row with `Status` = **`OPEN`** or **`REVISION_REQUESTED`**. Machine-readable mirror: [`orders/orders.json`](orders.json). Protocol: [`AGENTS.md`](../AGENTS.md).

## Active Queue

| Order ID | Agent | Status | Priority | Parallel Mode Allowed? | Updated (UTC) | Order File | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`ASTRA-001`** | `astra` | **`OPEN`** | `P0` | Yes (`--synthetic-test` until Gemini plates land) | `2026-12-15T17:12Z` | [`orders/astra/ASTRA-001.md`](astra/ASTRA-001.md) | Build offline tech-art pipeline (ink-separated Depth-Anything-V2 normals, padded RGBA+SDFs, 6-level pycairo TAMs, Blender beaker bong & gobos, 33.5°S Hosek-Wilkie 24h LUTs, DIS flow, speaker map, curl noise, fluid calibration, halo/wf-recorder QA) |
| **`FABLE-001`** | `fable` | **`OPEN`** | `P0` | Yes (`--dev-placeholders` until `assets/processed/MANIFEST.json` lands) | `2026-12-15T17:12Z` | [`orders/fable/FABLE-001.md`](fable/FABLE-001.md) | Build Plasma 6 multi-pass `qsb` GLSL compositor (`DP-1`/`DP-2`/`HDMI-A-1`), 2D Navier-Stokes smoke solver, KWin 6 NDJSON bridge, click-through `layer-shell` SDF wisp overlay, Audacious-only 16-band PipeWire FFT daemon, `tools/snap-stage.sh`, and `tools/install.sh --rollback` |

## Completed / Archived Orders

*(None yet.)*
