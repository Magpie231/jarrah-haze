"""Convert Blender's linear passes to the view-space and mask contract."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
import yaml
from common import ANCHORS, OUT, check, dilate_edges, png, u8, write_json
from qa_glass import verify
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


def read(tmp, name):
    path = tmp / (name + ".png")
    image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    check(image is not None and image.shape[2] == 4, path)
    return cv.cvtColor(image, cv.COLOR_BGRA2RGBA).astype(np.float32) / 255


def band(x, start, end, soft=1):
    return np.clip((np.minimum(x - start, end - x) / soft) + 0.5, 0, 1)


def pen_layers(tmp, layers, y):
    """Keep Freestyle pressure and grain. Close visibility breaks at mesh seams."""

    def stroke(name):
        image = read(tmp, name + "_ink")
        ink = (1 - image[:, :, 0]) * image[:, :, 3]
        # Discard isolated pen dots at the axis of a revolved disk.
        _, labels, stats, _ = cv.connectedComponentsWithStats(
            (ink > 0.02).astype("uint8")
        )
        return ink * (stats[labels, cv.CC_STAT_AREA] > 180)

    def seam(name, half_width):
        # A grazing edge can be rejected by Freestyle's visibility test.
        # The rendered silhouette supplies only the minimum nib footprint.
        m = (layers[name] > 0.5).astype(np.uint8)
        d = cv.distanceTransform(m, cv.DIST_L2, 5) + cv.distanceTransform(
            1 - m, cv.DIST_L2, 5
        )
        return np.clip(half_width + 1 - d, 0, 1)

    body = np.maximum(stroke("body"), seam("body", 8.8))
    outer = np.maximum(stroke("stem"), seam("stem", 8.8))
    inside = np.maximum(stroke("tube"), seam("stem", 4.1))
    # Hide the boundary between the joint and the main vessel. Use the
    # finer nib on the portion that is seen through the front glass.
    stem = layers["stem"]
    joint = cv.dilate(stem, cv.getStructuringElement(cv.MORPH_ELLIPSE, (9, 9)))
    nib = np.where(layers["body"] > 0.5, inside, outer)
    inner = np.maximum(stroke("inner"), seam("inner", 3.8)) * band(y, 74, len(y), 4)
    base = np.maximum(stroke("foot"), seam("foot", 3.8)) * (
        y < np.where(layers["foot"] > 0.5)[0].mean()
    )
    lip = stroke("lip") * (y > 54)
    level = stroke("level")
    water_y = np.where(layers["level"] > 0.5)[0].mean()
    ink = np.maximum.reduce(
        [
            body * (1 - joint),
            inner * (1 - joint),
            nib,
            stroke("pinch"),
            base,
            lip,
            level * np.where(y < water_y, 1 - stem, 1),
        ]
    )
    return u8(ink)


def paint(layers, normals):
    """A few dry-brushed, broken washes follow the curved walls in projection."""
    body = layers["body"]
    stem = layers["stem"]
    h, w = body.shape
    y, x = np.indices((h, w), dtype=np.float32)
    rng = np.random.default_rng(231)

    def texture(sigma):
        a = gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), sigma)
        return a / a.std()

    tooth = texture(0.75)
    wash = texture(6)
    drag = texture((17, 2))
    grain = 0.018 * tooth + 0.021 * wash + 0.012 * drag
    inner = layers["inner"]

    # Measure brush placement within each projected silhouette, so the
    # vertical streaks splay along the shoulders and down to the foot.
    def across(mask):
        left = np.argmax(mask > 0.5, axis=1)[:, None]
        right = w - 1 - np.argmax(mask[:, ::-1] > 0.5, axis=1)[:, None]
        return (x - left) / np.maximum(right - left, 1)

    t = across(body) + 0.004 * tooth + 0.008 * drag
    edge = 1 - inner
    water = layers["water"]
    top = layers["level"]
    opening = layers["ember"]
    pinch = layers["pinch"]
    lip = layers["lip"]
    floor = layers["foot"]
    color = np.zeros((h, w, 3), np.float32)
    opacity = np.zeros((h, w), np.float32)

    def glaze(mask, tint, density):
        m = np.clip(mask, 0, 1)
        color[:] += (np.asarray(tint, np.float32) - color) * m[..., None]
        opacity[:] += (density - opacity) * m

    glaze(body, [0.895, 0.90, 0.81], 0.59)
    glaze(body * edge, [0.56, 0.645, 0.65], 0.87)
    glaze(
        body * band(t, 0.11, 0.285, 0.04) * band(y + 8 * wash, 64, 865, 12),
        [0.43, 0.515, 0.535],
        0.60,
    )
    glaze(body * band(t, 0.74, 0.91, 0.04), [0.69, 0.73, 0.72], 0.72)
    glaze(water, [0.52, 0.64, 0.66], 0.69)
    glaze(floor, [0.43, 0.535, 0.575], 0.78)
    glaze(top, [0.75, 0.825, 0.80], 0.68)
    glaze(lip, [0.88, 0.905, 0.85], 0.95)
    glaze(pinch, [0.49, 0.545, 0.51], 0.88)
    # Broken strokes vary in width, with the long right-hand reflection
    # echoing the pale stripe in the painted key art.
    brush = band(t, 0.585 + 0.024 * np.sin(y / 90), 0.72 + 0.02 * np.cos(y / 75), 0.016)
    broken = np.maximum(
        band(y + 6 * drag, 79, 540, 11), band(y + 9 * drag, 639, 911, 14)
    )
    glaze(body * brush * broken, [0.993, 0.98, 0.888], 0.92)
    glaze(
        body * band(t, 0.092, 0.134, 0.014) * band(y + 6 * wash, 87, 946, 5),
        [0.91, 0.948, 0.925],
        0.97,
    )
    glaze(
        body * band(t, 0.855, 0.894, 0.015) * band(y + 6 * wash, 110, 885, 8),
        [0.955, 0.96, 0.915],
        0.94,
    )
    glaze(lip * band(t, 0.16, 0.81, 0.024), [1, 0.999, 0.945], 0.98)
    glaze(layers["mouth"], [0.32, 0.39, 0.38], 0.89)
    glaze(pinch * band(t, 0.48, 0.56, 0.015), [0.95, 0.94, 0.84], 0.96)
    glaze(
        body * (1 - inner) * band(y + 4 * wash, 980, 1010, 4), [0.84, 0.9, 0.86], 0.96
    )
    glaze(stem, [0.765, 0.754, 0.665], 0.86)
    glaze(
        stem * band(across(stem) + 0.017 * drag, 0.56, 0.82, 0.06),
        [0.99, 0.98, 0.936],
        0.98,
    )
    glaze(layers["collar"], [0.60, 0.665, 0.62], 0.97)
    glaze(stem * water, [0.52, 0.625, 0.637], 0.83)
    glaze(opening, [0.23, 0.21, 0.18], 0.96)
    glaze(top * stem * 0.39, [0.805, 0.83, 0.78], 0.75)
    fresnel = (1 - np.clip(normals[..., 2], 0, 1)) ** 3
    glass = np.maximum(body, stem)
    # Pad straight pigment and its opacity together, then apply geometric
    # coverage just once. This avoids a dark fringe under linear filtering.
    pigment = dilate_edges(
        np.dstack([np.clip(color + grain[..., None], 0, 1), opacity]), u8(glass)
    )
    straight = pigment[..., :3]
    surface = glass * pigment[..., 3]
    shade = layers["shadow"] * np.clip(0.55 + 0.05 * wash + 0.02 * tooth, 0.38, 0.67)
    # Contact pigment is behind the base, excluded from refraction and masks.
    behind = shade * (1 - surface)
    alpha = surface + behind
    pm = straight * surface[..., None] + behind[..., None] * [0.116, 0.074, 0.051]
    data = np.dstack([pm, alpha])
    masks = np.dstack(
        [
            glass * np.clip(0.13 + 0.46 * edge + 0.6 * fresnel, 0, 1),
            water,
            np.clip(inner - water, 0, 1),
            opening,
        ]
    )
    return data, masks


def pack(tmp):
    out = OUT / "bong"
    camera = json.loads((tmp / "camera.json").read_text())
    layers = {
        name: read(tmp, name)[..., 3]
        for name in (
            "body",
            "stem",
            "inner",
            "water",
            "level",
            "ember",
            "lip",
            "mouth",
            "collar",
            "foot",
            "shadow",
            "pinch",
        )
    }
    h, w = layers["body"].shape
    ink = pen_layers(tmp, layers, np.arange(h)[:, None])
    # Blender's shader camera space looks along +Z. The contract encodes
    # a positive Z pointing out of the illustration towards the viewer.
    raw = read(tmp, "normals")
    n = raw[..., :3] * 2 - 1
    n[..., 2] *= -1
    n[raw[..., 3] == 0] = [0, 0, 1]
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    data, masks = paint(layers, n)
    png(out / "bong_albedo_pm.png", u8(data))
    png(out / "bong_masks.png", u8(masks))
    png(out / "bong_ink.png", 255 - ink)
    png(out / "bong_refract_normal.png", u8(0.5 + 0.5 * n))
    verify(out, data, layers)
    bubbles()
    canopy()
    write_json(
        out / "bong_meta.json",
        dict(
            **ANCHORS["bong"],
            size=[w, h],
            ink="black on white",
            camera=camera,
            channels=[
                "glass thickness / Fresnel",
                "water inclusive of meniscus",
                "chamber excluding water",
                "bowl aperture",
            ],
            contact_shadow="included in albedo_pm only, outside glass R=0",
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
