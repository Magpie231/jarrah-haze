#!/usr/bin/env python3
"""Build the offline assets. Synthetic runs are isolated from production outputs."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    stages = ("plates", "tams", "glass", "solar", "motion", "fluid", "qa", "manifest")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=stages)
    parser.add_argument("--synthetic-test", action="store_true")
    parser.add_argument("--wave1-production", action="store_true", help="default build")
    parser.add_argument(
        "--wave2-handoff",
        action="store_true",
        help="Require a complete build and verify all Wave 2 outputs",
    )
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if args.wave2_handoff and (
        args.stage or args.synthetic_test or args.wave1_production
    ):
        parser.error("--wave2-handoff requires a full production run")
    if args.jobs < 1 or (args.synthetic_test and args.wave1_production):
        parser.error("Choose a valid job count and one build mode")
    with tempfile.TemporaryDirectory(prefix="jarrah-") as tmp:
        if args.synthetic_test:
            os.environ["JH_OUTPUT"] = str(Path(tmp) / "assets")
            os.environ["JH_QA"] = str(Path(tmp) / "sheets")
        os.environ["JH_BLENDER_DIR"] = str(Path(tmp) / "glass")
        os.environ["JH_PYTHON"] = sys.executable
        build(args, stages)


def build(args, stages):
    import json

    import cv2 as cv
    import numpy as np
    import prepare_motion_and_fluid as motion
    import process_plates as plates
    from common import OUT, QA, ROOT, check, sha, write_json

    def run(*cmd):
        subprocess.run(cmd, check=True, cwd=ROOT)

    def glass():
        run(
            "blender",
            "--background",
            "-noaudio",
            "--factory-startup",
            "--python-use-system-env",
            "-t",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            "scripts/blender_bong_and_gobos.py",
            "--",
            "--contract",
            "CONTRACT.md",
        )

    def qa():
        run(
            sys.executable, "tools/qa_contact_sheets.py", "--input", OUT, "--output", QA
        )
        run(sys.executable, "tools/qa_wf_audit.py", "--self-test")

    def vectors():
        motion.speakers()
        if args.synthetic_test:
            sample = cv.imread(
                str(OUT / "plates/magpie_test/albedo_pm.png"), cv.IMREAD_GRAYSCALE
            )
            moved = np.roll(sample, 8, axis=1)
            field = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(
                sample, moved, None
            )
            check(
                abs(np.median(field[sample > 64, 0]) - 8) < 1,
                "Synthetic DIS displacement",
            )
        else:
            motion.flows()

    def manifest():
        required = [
            "textures/paper_benday_bluenoise.png",
            "tams/tam_pack_0123.png",
            "tams/tam_pack_45.png",
            "bong/bong_meta.json",
            "bong/bong_ink.png",
            "bong/bong_albedo_pm.png",
            "bong/bong_refract_normal.png",
            "bong/bong_masks.png",
            "bong/bong_bubbles_atlas.png",
            "gobos/canopy_gobo_atlas.png",
            "luts/sw_wa_solar_lut_24h.png",
            "luts/solar_params_24h.json",
            "fluid/curl_noise_256.png",
            "fluid/fluid_calibration.json",
            "speakers/speaker_excursion_map.png",
        ]
        required.extend(f"tams/tam_L{i}.png" for i in range(6))
        if not args.synthetic_test:
            required.extend(
                [
                    "motion/flow_meta.json",
                    "plates/geometry_qa.json",
                    "motion/magpie_idle_slouch_to_magpie_exhale.png",
                    "motion/magpie_exhale_to_magpie_idle_slouch.png",
                ]
            )
        for path in required:
            check((OUT / path).is_file(), f"Missing {path}")
        for name in ["magpie_test"] if args.synthetic_test else plates.CORE:
            check((QA / f"halo_contact_sheet_{name}.png").is_file(), name)
            for kind in ("albedo_pm", "depth", "normal", "ink_mask", "sdf"):
                arr = cv.imread(
                    str(OUT / f"plates/{name}/{kind}.png"), cv.IMREAD_UNCHANGED
                )
                size = (360, 640) if args.synthetic_test else (2160, 3840)
                dtype = np.uint16 if kind in ("sdf", "depth") else np.uint8
                check(
                    arr is not None and arr.shape[:2] == size and arr.dtype == dtype,
                    (name, kind),
                )
        check(
            len(json.loads((OUT / "luts/solar_params_24h.json").read_text())["hours"])
            == 24,
            "Solar hours",
        )
        files = [
            {
                "path": p.relative_to(OUT).as_posix(),
                "sha256": sha(p),
                "bytes": p.stat().st_size,
            }
            for p in sorted(OUT.rglob("*"))
            if p.suffix in (".png", ".json") and p.name != "MANIFEST.json"
        ]
        write_json(
            OUT / "MANIFEST.json",
            {
                "schema_version": 1,
                "contract_sha256": sha(ROOT / "CONTRACT.md"),
                "files": files,
            },
        )
        print(len(files), "assets indexed")

    import generate_solar_luts
    import generate_tams

    tasks = {
        "plates": lambda: plates.build(args.jobs, args.synthetic_test),
        "tams": generate_tams.build,
        "glass": glass,
        "solar": generate_solar_luts.build,
        "motion": vectors,
        "fluid": motion.calibrate,
        "qa": qa,
        "manifest": manifest,
    }
    for stage in [args.stage] if args.stage else stages:
        print("Running", stage, flush=True)
        tasks[stage]()
    if args.wave2_handoff:
        from verify_wave2 import verify

        verify()
    print(
        "Synthetic checks passed" if args.synthetic_test else "Production build passed",
        flush=True,
    )


if __name__ == "__main__":
    main()
