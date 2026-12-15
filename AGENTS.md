# `AGENTS.md` — Multi-Agent Dispatch & Outstanding Orders Protocol

This repository (`Magpie231/jarrah-haze`) uses a **git-backed Outstanding Orders system** so the Tech Art / Engineering Lead can push updated instructions directly to `main`, and **Astra 6.3** or **Fable 5.2** can immediately discover and execute them.

## Quick Scan Procedure (Run Every Turn When Told to Check Outstanding Orders)

1. **Sync with GitHub `main`:**
   ```bash
   git fetch origin && git pull --rebase origin main
   ```
   *(If inspecting read-only via GitHub web/raw, read `orders/INDEX.md` and `orders/orders.json` on `main`.)*
2. **Read `orders/INDEX.md` (human-readable) or `orders/orders.json` (machine-readable):**
   - Filter by your `agent` ID:
     - **ChatGPT Astra 6.3** -> `agent: "astra"` -> directory `orders/astra/`
     - **Claude Fable 5.2** -> `agent: "fable"` -> directory `orders/fable/`
   - Select every order where `status` is **`OPEN`** or **`REVISION_REQUESTED`**.
   - Check `blocked_by`: if an upstream dependency is not `DONE` yet, follow the order's **Fallback / Parallel Bring-Up Mode** if specified (otherwise report the block clearly).
3. **Read `CONTRACT.md` first** — it is the immutable Single Source of Truth (locked art direction, normalized `(u, v)` anchors, Ban List, texture encodings, IPC wire protocols).
4. **Execute the order's Acceptance Checklist**, run every verification command, and commit your work.
5. **Close Out the Order (Mandatory Handoff Receipt):**
   - Update the order file's YAML frontmatter (`status: DONE`, `completed_at`, `commit_sha`) and fill in the `## Completion Receipt` section at the bottom.
   - Update the matching row in `orders/INDEX.md` and entry in `orders/orders.json` to `DONE`.
   - Push to GitHub (or report the branch/PR if working on a feature branch).

## Status Lifecycle

| Status | Meaning |
| :--- | :--- |
| `OPEN` | Ready for the assigned agent to pick up and execute immediately. |
| `IN_PROGRESS` | Claimed and actively being worked on by the assigned agent. |
| `REVISION_REQUESTED` | Lead reviewed previous output and appended revision instructions in the order's `## Revision Log`. Re-execute immediately. |
| `BLOCKED` | Waiting on external input (e.g., Gemini raw plates); do not guess missing assets unless the order authorizes `--synthetic-test` / `--dev-placeholders`. |
| `DONE` | Completed, verified against all acceptance checks, and receipt recorded. |
| `SUPERSEDED` | Replaced by a newer order ID; ignore. |

## Ownership Boundaries

- **Tech Art & Engineering Lead (Antigravity):** Owns `CONTRACT.md`, `AGENTS.md`, `orders/INDEX.md`, `orders/orders.json`, and authoring/updating `orders/<agent>/*.md`.
- **Astra 6.3 (`agent: astra`):** Owns `scripts/`, `assets/processed/`, `docs/qa/`, `tools/qa_contact_sheets.py`, `tools/qa_wf_audit.py`.
- **Fable 5.2 (`agent: fable`):** Owns `shaders/`, Plasma 6 plugin (`plasma/`), `kwin/`, `overlay/`, `audio/`, `tools/snap-stage.sh`, `tools/install.sh`.
