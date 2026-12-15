# jarrah-haze

AAA dynamic KDE Plasma 6 Wayland wallpaper for Debian `forky/sid` (AMD RX 7900 XT + Ryzen 7 9800X3D).

An anthropomorphic, stoned white-backed South-Western WA magpie (*Gymnorhina tibicen dorsalis*) slouching on a sun-bleached 80s floral bush couch with bolted-in armrest speakers, a timber/milk-crate sesh table, and a real-time bubbling glass beaker bong in a stylized SW WA jarrah/marri clearing — rendered in a gritty Mike Mignola / Jamie Hewlett hand-inked comic illustration style.

## Agent Dispatch — Outstanding Orders

Both agents scan GitHub `main` directly for active work via the **Outstanding Orders Protocol** ([`AGENTS.md`](AGENTS.md)):

- **Live Queue (Human):** [`orders/INDEX.md`](orders/INDEX.md)
- **Live Queue (Machine JSON):** [`orders/orders.json`](orders/orders.json)
- **Astra 6.3 (`agent: astra`):** [`orders/astra/`](orders/astra/) | One-time bootstrap prompt: [`prompts/astra_6_3.md`](prompts/astra_6_3.md)
- **Fable 5.2 (`agent: fable`):** [`orders/fable/`](orders/fable/) | One-time bootstrap prompt: [`prompts/fable_5_2.md`](prompts/fable_5_2.md)
- **Single Source of Truth:** [`CONTRACT.md`](CONTRACT.md)

> **Fast Turnaround Loop:** Whenever instructions change, the Lead updates `orders/<agent>/<ID>.md` + `orders/INDEX.md` + `orders/orders.json` and pushes to `main`. Just tell Astra or Fable: *"Scan `Magpie231/jarrah-haze` on GitHub for outstanding orders."*

## Repository Layout

```text
jarrah-haze/
├── AGENTS.md                # Multi-agent Outstanding Orders scan & receipt protocol
├── CONTRACT.md              # Shared Production Bible (single source of truth)
├── orders/
│   ├── INDEX.md             # Live human-readable Outstanding Orders table
│   ├── orders.json          # Live machine-readable Outstanding Orders registry
│   ├── astra/               # Astra 6.3 orders (ASTRA-001.md, ...)
│   └── fable/               # Fable 5.2 orders (FABLE-001.md, ...)
├── prompts/
│   ├── astra_6_3.md         # One-time standing bootstrap prompt for Astra 6.3
│   └── fable_5_2.md         # One-time standing bootstrap prompt for Fable 5.2
├── assets/
│   ├── raw/                 # Gemini (Banana) 4K Master Key Art & flat #000000 plates
│   └── processed/           # Astra 6.3 outputs (ink masks, depth normals, SDFs, TAMs, LUTs, bong, curl noise)
├── scripts/                 # Offline Python/Blender/OpenCV/colour-science asset pipeline
├── shaders/                 # GLSL 440/450 shaders compiled via Qt6 qsb
├── kwin/                    # KWin 6 window-rect + drag-velocity NDJSON bridge script
├── tools/                   # Installer (--rollback), headless snap-stage.sh, QA audits
└── docs/                    # Architecture notes, anchor calibration, QA contact sheets
```
