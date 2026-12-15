# Outstanding Orders Registry (`orders/INDEX.md`)

> **Agents:** Filter by your `Agent` column for any row with `Status` = **`OPEN`** or **`REVISION_REQUESTED`**. Machine-readable mirror: [`orders/orders.json`](orders.json). Protocol: [`AGENTS.md`](../AGENTS.md).

## Active Queue

| Order ID | Agent | Status | Priority | Parallel Mode Allowed? | Updated (UTC) | Order File | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`FABLE-001`** | `fable` | **`OPEN`** | `P0` | Yes (`--dev-placeholders` while Astra processes Wave 1; §3 anchors locked) | `2026-12-15T17:25Z` | [`orders/fable/FABLE-001.md`](fable/FABLE-001.md) | **v2:** Build Plasma 6 multi-pass `qsb` GLSL compositor bound to locked §3 anchors (`DP-1`/`DP-2`/`HDMI-A-1`), 2D Navier-Stokes smoke solver, KWin 6 NDJSON bridge, click-through `layer-shell` SDF wisp overlay, Audacious-only 16-band PipeWire FFT daemon, `tools/snap-stage.sh`, and `tools/install.sh --rollback` |

## Completed / Archived Orders

| Order | Agent | Status | Priority | Completed (UTC) | Delivery |
| --- | --- | --- | --- | --- | --- |
| [ASTRA-001](astra/ASTRA-001.md) | `astra` | **`DONE`** | `P0` | `2026-12-15T17:58:01Z` | [Wave 1 pipeline and QA](https://github.com/Magpie231/jarrah-haze/commit/84a3c8f6cc097f32b61209a427ba7a48122759cf) · [67 outputs](../assets/processed/MANIFEST.json) |
| [ASTRA-002](astra/ASTRA-002.md) | `astra` | **`DONE`** | `P1` | `2026-12-15T18:11:38Z` | [Wave 2 assets](https://github.com/Magpie231/jarrah-haze/commit/c5222c5fe91179d3e2ceace8bfab01df2bf943ca) · [Artwork and QA](../docs/qa/Wave-2.md) |
