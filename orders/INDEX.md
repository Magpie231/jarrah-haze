# Outstanding Orders Registry (`orders/INDEX.md`)

> **Agents:** Filter by your `Agent` column for any row with `Status` = **`OPEN`** or **`REVISION_REQUESTED`**. Machine-readable mirror: [`orders/orders.json`](orders.json). Protocol: [`AGENTS.md`](../AGENTS.md).

## Active Queue

| Order ID | Agent | Status | Priority | Parallel Mode Allowed? | Updated (UTC) | Order File | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`ASTRA-003`** | `astra` | **`OPEN`** | `P0` | No (runs immediately) | `2026-12-15T18:28Z` | [`orders/astra/ASTRA-003.md`](astra/ASTRA-003.md) | **Bong AAA Comic Polish:** Replace flat 0° ORTHO bong with ~16–18° 3/4 perspective chunky borosilicate geometry (inner glass walls, submerged downstem, ice pinch, elliptical mouthpiece/base/meniscus), bold Mignola/Hewlett Freestyle ink weight, gouache glass highlights + base contact shadow, curved masks & `docs/qa/bong_polish_compare.png` |
| **`FABLE-002`** | `fable` | **`OPEN`** | `P0` | Wait for `ASTRA-003` (`DONE`) | `2026-12-15T18:28Z` | [`orders/fable/FABLE-002.md`](fable/FABLE-002.md) | **Bong Shader Polish & 4K Re-Capture:** Eliminate rectangular cone-ember halo quad seam, composite bold unlit Freestyle ink & gouache glass highlights/contact shadow, integrate curved elliptical water/milk meniscus, re-run all 6 `tools/snap-stage.sh` 4K captures & `docs/qa/bong_runtime_compare.png` |

## Completed / Archived Orders

| Order | Agent | Status | Priority | Completed (UTC) | Delivery |
| --- | --- | --- | --- | --- | --- |
| [ASTRA-001](astra/ASTRA-001.md) | `astra` | **`DONE`** | `P0` | `2026-12-15T17:58:01Z` | [Wave 1 pipeline and QA](https://github.com/Magpie231/jarrah-haze/commit/84a3c8f6cc097f32b61209a427ba7a48122759cf) · [67 outputs](../assets/processed/MANIFEST.json) |
| [ASTRA-002](astra/ASTRA-002.md) | `astra` | **`DONE`** | `P1` | `2026-12-15T18:11:38Z` | [Wave 2 assets](https://github.com/Magpie231/jarrah-haze/commit/c5222c5fe91179d3e2ceace8bfab01df2bf943ca) · [Artwork and QA](../docs/qa/Wave-2.md) |
| [FABLE-001](fable/FABLE-001.md) | `fable` | **`DONE`** | `P0` | `2026-12-15T18:18:36Z` | [Runtime compositor and systems](https://github.com/Magpie231/jarrah-haze/commit/13fcf921884eca729022605be53c5d9e9d830077) · [Completion receipt](fable/FABLE-001.md#completion-receipt) |
