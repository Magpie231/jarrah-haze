# jarrah-haze

AAA dynamic KDE Plasma 6 Wayland wallpaper for Debian `forky/sid` (AMD RX 7900 XT + Ryzen 7 9800X3D).

An anthropomorphic, stoned white-backed South-Western WA magpie (*Gymnorhina tibicen dorsalis*) slouching on a sun-bleached 80s floral bush couch with bolted-in armrest speakers, a timber/milk-crate sesh table, and a real-time bubbling glass beaker bong in a stylized SW WA jarrah/marri clearing — rendered in a gritty Mike Mignola / Jamie Hewlett hand-inked comic illustration style.

## Core Architecture

- **`CONTRACT.md`** — Shared Production Bible, locked art direction, strict ban list, normalized coordinate anchors, asset schemas, IPC protocols, and QA acceptance gates.
- **`prompts/astra_6_3.md`** — Offline Technical Art, Blender, Color Science, Fluid Calibration & Visual QA execution brief (ChatGPT Astra 6.3).
- **`prompts/fable_5_2.md`** — Plasma 6 QML / `qsb` GLSL Compositor, 2D Navier-Stokes Solver, KWin 6 Bridge, Click-Through `layer-shell` Wisp Overlay & Audacious-Only PipeWire FFT Daemon execution brief (Claude Fable 5.2).

## Repository Layout

```text
jarrah-haze/
├── CONTRACT.md              # Shared Production Bible (single source of truth)
├── prompts/
│   ├── astra_6_3.md         # Offline tech-art & QA pipeline prompt
│   └── fable_5_2.md         # Runtime compositor & Wayland systems prompt
├── assets/
│   ├── raw/                 # Gemini (Banana) 4K Master Key Art & flat #000000 plates
│   └── processed/           # Astra 6.3 outputs (ink masks, depth normals, SDFs, TAMs, LUTs, bong, curl noise)
├── scripts/                 # Offline Python/Blender/OpenCV/colour-science asset pipeline
├── shaders/                 # GLSL 440/450 shaders compiled via Qt6 qsb
├── kwin/                    # KWin 6 window-rect + drag-velocity NDJSON bridge script
├── tools/                   # Installer (--rollback), headless snap-stage.sh, QA audits
└── docs/                    # Architecture notes, anchor calibration, QA contact sheets
```

## Workflow Order

1. **Gemini (Banana):** Generate `assets/raw/key_art_master_4k.png` + flat, diffuse-lit `#000000`-matted 4K plates; populate the anchor table in `CONTRACT.md` §3.
2. **Astra 6.3 (`prompts/astra_6_3.md`):** Run offline ink-separated depth/normals, edge-padded premultiplied RGBA + SDFs, 6-level `pycairo` TAMs, Blender beaker bong passes, SW WA 33.5°S Hosek-Wilkie 24h LUTs, speaker excursion maps, curl-noise + Navier-Stokes calibration, and halo contact sheets.
3. **Fable 5.2 (`prompts/fable_5_2.md`):** Build the Plasma 6 `qsb` multi-pass compositor, KWin 6 NDJSON window bridge, click-through `layer-shell` wisp surface, Audacious-only 16-band PipeWire FFT daemon, `tools/snap-stage.sh`, and idempotent installer with `--rollback`.
