"""Convert Blender's linear passes to the tangent-space and mask contract."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import yaml
from common import ANCHORS, OUT, check, png, premultiply, u8, write_json
from scipy.ndimage import gaussian_filter


def bubbles():
    rng = np.random.default_rng(193)
    seeds = rng.random((39, 4))
    atlas = np.zeros((2048, 2048, 4), np.uint8)
    for k in range(16):
        tile = np.zeros((512, 512), np.uint8)
        for x, offset, r, speed in seeds:
            phase = (offset + (1 + int(speed * 2)) * k / 16) % 1
            pos = (
                int(70 + 370 * x + 12 * np.sin(phase * 12 + x * 5)),
                int(480 - 440 * phase),
            )
            radius = int(3 + 11 * r * (0.6 + phase))
            fade = int(224 * min(1, phase * 8, (1 - phase) * 8))
            cv.circle(tile, pos, radius, fade, 2, cv.LINE_AA)
            cv.ellipse(
                tile, pos, (radius - 2, radius - 2), 0, 202, 268, fade, 3, cv.LINE_AA
            )
        y, x = divmod(k, 4)
        frame = atlas[y * 512 : y * 512 + 512, x * 512 : x * 512 + 512]
        frame[:, :, :3] = [229, 249, 242]
        frame[:, :, 3] = tile
    png(OUT / "bong/bong_bubbles_atlas.png", atlas)


def canopy():
    # Periodic branch clusters with a sinusoidal breeze. Each cell wraps on
    # both axes, and frame 16 coincides with frame zero.
    rng = np.random.default_rng(91)
    leaves = []
    for i in range(22):
        x, y = rng.uniform(0, 256, 2)
        angle = rng.uniform(-np.pi, np.pi)
        for j in range(17):
            t = rng.uniform(-50, 50)
            a = angle + (-1) ** j * rng.uniform(0.4, 1.3)
            leaves.append(
                (
                    x + t * np.cos(angle),
                    y + t * np.sin(angle),
                    a,
                    rng.uniform(8, 22),
                    rng.uniform(2, 5),
                    angle,
                )
            )

    def frame(k):
        canvas = np.zeros((256, 256), np.uint8)
        for x, y, a, l, w, phase in leaves:
            s = np.sin(2 * np.pi * k / 16 + phase + x * 0.01)
            x, y = (x + 6 * s) % 256, (y + 3 * s) % 256
            for dx in (0, 256 if x < 128 else -256):
                for dy in (0, 256 if y < 128 else -256):
                    cv.ellipse(
                        canvas,
                        (round(x + dx), round(y + dy)),
                        (round(l), round(w)),
                        np.degrees(a + 0.14 * s),
                        0,
                        360,
                        255,
                        -1,
                        cv.LINE_AA,
                    )
        return 255 - gaussian_filter(canvas.astype(float), 2.4, mode="wrap").astype(
            np.uint8
        )

    frames = [frame(i) for i in range(16)]
    check(np.array_equal(frames[0], frame(16)), "Canopy loop")
    png(
        OUT / "gobos/canopy_gobo_atlas.png",
        np.block([frames[i : i + 4] for i in range(0, 16, 4)]),
    )
    write_json(
        OUT / "gobos/gobo_meta.json",
        {
            "cols": 4,
            "rows": 4,
            "fps": 4,
            "channel": "R transmission, wrap UV within each cell",
        },
    )


def pack(tmp):
    out = OUT / "bong"

    def read(name):
        return cv.cvtColor(
            cv.imread(str(tmp / name), cv.IMREAD_UNCHANGED), cv.COLOR_BGRA2RGBA
        )

    outline = read("outline.png")
    data = read("normals.png")
    alpha = data[..., 3]
    ink = u8((1 - outline[..., 0] / 255.0) * (outline[..., 3] / 255.0))
    check(np.count_nonzero(ink > 150) > 500, "Missing Freestyle strokes")
    n = data[:, :, [0, 2, 1]].copy()
    n[..., 2] = 255 - n[..., 2]
    n[alpha == 0] = [128, 128, 255]
    fresnel = (1 - np.clip(n[..., 2] / 127.5 - 1, 0, 1)) ** 3
    h, w = alpha.shape
    anchor = ANCHORS["bong"]
    x0, y0, du, dv = anchor["bbox_uvwh"]
    y, x = np.mgrid[:h, :w]
    u, v = x0 + du * (x + 0.5) / w, y0 + dv * (y + 0.5) / h
    ex, ey = anchor["ember_point_uv"]
    dist = ((u - ex) * 3840) ** 2 + ((v - ey) * 2160) ** 2
    water = (v > anchor["waterline_v"]) & (v < anchor["base_center_uv"][1])
    chamber = (v <= anchor["waterline_v"]) & (u > ex + 0.013)
    masks = np.dstack([0.15 + 0.85 * fresnel, water, chamber, np.exp(-dist / 220)])
    png(out / "bong_masks.png", u8(masks * (alpha[..., None] / 255.0)))
    tint = np.where(water[..., None], [96, 163, 157], [164, 202, 194]).astype(np.uint8)
    padded = premultiply(tint, alpha)
    opacity = 0.24 + 0.48 * fresnel + 0.13 * water
    png(
        out / "bong_albedo_pm.png",
        np.rint(padded * opacity[..., None]).astype(np.uint8),
    )
    png(out / "bong_ink.png", 255 - ink)
    png(out / "bong_refract_normal.png", n)
    bubbles()
    canopy()
    write_json(
        out / "bong_meta.json",
        dict(
            **anchor,
            size=[w, h],
            ink="black on white",
            bubbles={"cols": 4, "rows": 4, "fps": 12, "alpha": "straight"},
        ),
    )


if __name__ == "__main__":
    if sys.argv[1] == "--anchors":
        doc = Path(sys.argv[2]).read_text()
        anchors = yaml.safe_load(
            doc.split(chr(96) * 3 + "yaml")[1].split(chr(96) * 3)[0]
        )
        check(anchors["bong"] == ANCHORS["bong"], "Anchor mismatch")
        print(json.dumps(anchors["bong"]))
    else:
        pack(Path(sys.argv[1]))
