"""Inspect real premultiplied edge pixels at 1x and 4x, with no resampling at 1x."""

import argparse
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
COLORS = ["#555555", "#FF7A28", "#0A0F1F"]


def validate(image):
    rgb, alpha = image[:, :, :3], image[:, :, 3]
    if (rgb > alpha[:, :, None]).any():
        raise ValueError("Invalid premultiplied colour")
    edge = (alpha > 12) & (alpha < 243)
    if not edge.any():
        if (alpha == 255).all():
            return 0, 0
        raise ValueError("No antialiased boundary")
    # Compare to an independently reconstructed composite from the nearest
    # fully covered pixel. Black ink is legitimate, a second matte multiply isn't.
    core = alpha == 255
    _, idx = cv.distanceTransformWithLabels(
        (~core).astype(np.uint8), cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL
    )
    straight = rgb[core][idx[edge] - 1].astype(np.float32)
    a = alpha[edge, None].astype(np.float32) / 255
    deficit = 0.0
    for color in COLORS:
        bg = np.array(list(bytes.fromhex(color[1:])))
        expected = np.rint(straight * a + bg * (1 - a))
        actual = np.rint(rgb[edge] + bg * (1 - a))
        deficit = max(deficit, float((expected - actual).max()))
    if deficit > 1:
        raise ValueError(f"Black halo detected: {deficit} code values")
    return int(edge.sum()), int(deficit)


def sheet(path, dest):
    image = cv.cvtColor(cv.imread(str(path), cv.IMREAD_UNCHANGED), cv.COLOR_BGRA2RGBA)
    name = path.parent.name
    count, delta = validate(image)
    h, w = image.shape[:2]
    a = image[:, :, 3]
    scores = cv.boxFilter(((a > 12) & (a < 243)).astype(np.float32), -1, (100, 68))
    cy, cx = np.unravel_index(scores.argmax(), scores.shape)
    cx, cy = int(np.clip(cx, 200, w - 200)), int(np.clip(cy, 136, h - 136))
    board = Image.new("RGB", (1248, 652), "#111923")
    pen = ImageDraw.Draw(board)
    pen.text(
        (16, 9),
        f"{name}    /    {w} x {h}    /    edge centre ({cx}, {cy})    /    {count:,} pixels checked",
        fill="white",
        font_size=18,
    )
    for col, color in enumerate(COLORS):
        x = 16 + 408 * col
        pen.text((x, 38), color + "     100%", fill="white", font_size=15)
        bg = np.array(list(bytes.fromhex(color[1:])), np.float32)
        patch = image[cy - 136 : cy + 136, cx - 200 : cx + 200]
        comp = np.rint(patch[:, :, :3] + (1 - patch[:, :, 3:4] / 255.0) * bg).astype(
            np.uint8
        )
        crop = Image.fromarray(comp)
        board.paste(crop, (x, 61))
        pen.text((x, 342), color + "     400%", fill="white", font_size=15)
        board.paste(
            crop.crop((150, 102, 250, 170)).resize(
                (400, 272), Image.Resampling.NEAREST
            ),
            (x, 365),
        )
    dest.mkdir(parents=True, exist_ok=True)
    board.save(dest / f"halo_contact_sheet_{name}.png")
    print(name, count, "edge pixels, max deficit", delta, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=ROOT / "assets/processed")
    p.add_argument("--output", type=Path, default=ROOT / "docs/qa")
    args = p.parse_args()
    files = sorted(args.input.glob("*/*/albedo_pm.png"))
    if not files:
        p.error("no processed plates")
    for path in files:
        sheet(path, args.output)
