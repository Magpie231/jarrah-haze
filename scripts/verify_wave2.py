"""Acceptance checks on persisted Wave 2 files, including decoded bidirectional motion."""

import json

import cv2 as cv
import numpy as np
from common import ANCHORS, OUT, QA, RAW, SIZE, check, sha, write_json
from process_plates import CORE, SECONDARY, SIDE, WILD

IDLE = "magpie_idle_slouch"


def load(path, mode=cv.IMREAD_UNCHANGED):
    image = cv.imread(str(path), mode)
    check(image is not None, path)
    return image


def registration():
    source = load(RAW / "plates" / (IDLE + ".png"))
    blink = load(RAW / "plates/magpie_blink.png")
    nod = load(RAW / "plates/magpie_head_nod_down.png")
    reach = load(RAW / "plates/magpie_rip_inhale.png")
    y, x = np.indices(source.shape[:2])
    ex, ey = np.array(ANCHORS["magpie"]["eye_center_uv"]) * [1344, 756]
    eye = (abs(x - ex) < 21) & (abs(y - ey) < 18)
    check(
        np.array_equal(source[~eye], blink[~eye]), "Blink changed the surrounding pose"
    )

    def red(pixels):
        b, _, r = pixels.astype(int).T
        return int(np.count_nonzero((r - b > 45) & (r > 110)))

    check(red(source[eye]) > 50 and red(blink[eye]) == 0, "Lid did not cover iris")
    head = (x >= 404) & (x < 628) & (y > 180) & (y < 316)
    foot = (x >= 738) & (x < 860) & (y > 406) & (y < 541)
    static = ~(head | foot)
    check(np.array_equal(source[static], nod[static]), "Nod changed the torso")
    check(all(np.any(source[m] != nod[m]) for m in (head, foot)), "Missing nod or tap")
    px, py = np.rint(np.array(ANCHORS["bong"]["mouthpiece_uv"]) * [1344, 756]).astype(
        int
    )
    check(
        reach[py - 3 : py + 1, px - 3 : px + 1].max() > 15, "Bill misses the mouthpiece"
    )


def motion(meta):
    scale = meta["max_disp_px"] / 32767
    yy, xx = np.indices(SIZE[::-1], dtype=np.float32)
    record = {}
    for pose in (name for name in SECONDARY if name.startswith("magpie_")):
        for source, target in ((IDLE, pose), (pose, IDLE)):
            name = source + "_to_" + target + ".png"
            check(name in meta["files"], name)
            data = load(OUT / "motion" / name)
            check(
                data.shape == (2160, 3840, 3)
                and data.dtype == np.uint16
                and not data[:, :, 0].any(),
                name,
            )
            field = (data[:, :, 2:0:-1].astype(np.float32) - 32768) * scale
            a, b = [
                load(OUT / "plates" / p / "albedo_pm.png", cv.IMREAD_GRAYSCALE)
                for p in (source, target)
            ]
            warped = cv.remap(
                b, xx + field[:, :, 0], yy + field[:, :, 1], cv.INTER_LINEAR
            )
            difference = float(cv.absdiff(a, b).sum())
            check(difference > 0, name)
            ratio = float(cv.absdiff(a, warped).sum()) / difference
            check(
                ratio < 0.9,
                f"{name}: no meaningful improvement over static alignment ({ratio})",
            )
            record[name] = {"residual_fraction": round(ratio, 5)}
            if pose.endswith("inhale"):
                start, end = np.array(
                    [[[500, 251], [607, 259]], [[795, 358], [914, 431]]]
                ) * np.divide(SIZE, [1344, 756])
                if source != IDLE:
                    start, end = end, start
                x, y = np.rint(start).astype(int).T
                error = float(np.linalg.norm(start + field[y, x] - end, axis=1).max())
                check(error < 2, f"{name}: landmark error {error} px")
                record[name]["max_eye_bill_error_4k_px"] = round(error, 4)
    return record


def verify():
    registration()
    files = json.loads((OUT / "MANIFEST.json").read_text())["files"]
    indexed = {f["path"] for f in files}
    for entry in files:
        path = OUT / entry["path"]
        check(
            path.stat().st_size == entry["bytes"] and sha(path) == entry["sha256"], path
        )
    metadata = json.loads((OUT / "wildlife/wildlife_meta.json").read_text())
    check("wildlife/wildlife_meta.json" in indexed, "Missing animation metadata")
    for name in CORE + SECONDARY + ["wildlife_" + k for k in WILD]:
        wild = name.startswith("wildlife_")
        group = "wildlife" if wild else "plates"
        w, h = (2048, 512) if wild else SIDE.get(name, SIZE)
        check((QA / f"halo_contact_sheet_{name}.png").is_file(), name)
        for key, c in (
            ("normal", 3),
            ("depth", 1),
            ("ink_mask", 1),
            ("sdf", 1),
            ("albedo_pm", 4),
        ):
            path = f"{group}/{name}/{key}.png"
            check(path in indexed, path)
            image = load(OUT / path)
            shape = (h, w, c) if c > 1 else (h, w)
            check(
                image.shape == shape
                and image.dtype == (np.uint16 if key in ("depth", "sdf") else np.uint8),
                path,
            )
        if wild:
            m = metadata[name]
            fps, schedule = WILD[name.removeprefix("wildlife_")]
            check(
                m["fps"] == fps
                and m["schedule"] == schedule
                and m["frame_count"] == 4
                and m["frame_w"] * 4 == w
                and m["frame_h"] == h
                and m["period"] == 4 / fps,
                name,
            )
            frames = np.split(image, 4, axis=1)
            for i, frame in enumerate(frames):
                alpha = frame[:, :, 3]
                check(
                    (alpha == 255).sum() > 1000
                    and np.count_nonzero((alpha > 12) & (alpha < 243)) > 0,
                    name,
                )
                check(
                    not any(
                        edge.any()
                        for edge in (
                            alpha[:12],
                            alpha[-12:],
                            alpha[:, :12],
                            alpha[:, -12:],
                        )
                    ),
                    name,
                )
                check(
                    all(not np.array_equal(frame, f) for f in frames[:i]),
                    "Repeated frame " + name,
                )
    meta = json.loads((OUT / "motion/flow_meta.json").read_text())
    check(
        all("motion/" + n in indexed for n in meta["files"]),
        "Motion missing from manifest",
    )
    report = motion(meta)
    write_json(QA / "wave2_motion.json", report)
    print(
        f"Verified {len(indexed)} checksums, 12 Wave 2 plates, 28 sprite frames and {len(report)} Wave 2 flows"
    )


if __name__ == "__main__":
    verify()
