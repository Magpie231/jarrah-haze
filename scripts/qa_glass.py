"""Check the stored transparent passes at native and filtered sizes, then assemble visual proof."""

import cv2 as cv
import numpy as np
from common import ANCHORS, OUT, QA, RAW, SIZE, check
from PIL import Image, ImageDraw

BOX = ANCHORS["bong"]["bbox_uvwh"]
COLORS = ("#555555", "#FF7A28", "#0A0F1F")


def rect(size):
    x, y, w, h = BOX
    return tuple(round(p * n) for p, n in zip((x, y, x + w, y + h), size * 2))


def crop(path):
    with Image.open(path) as src:
        return np.asarray(src.crop(rect(src.size)), np.float32) / 255


def resize(a, size):
    return cv.resize(a, size, interpolation=cv.INTER_AREA)


def over(pm, background):
    return pm[..., :3] + (1 - pm[..., 3:]) * background


def halo(pm, reference):
    # The reference is kept in float before PNG quantisation.
    # A correct premultiplied texture commutes with filtering over a solid
    # backdrop, even across the translucent wash and contact shadow.
    check(np.all(pm[..., :3] <= pm[..., 3:]), "RGB exceeds alpha")
    h, w = pm.shape[:2]
    edge = (pm[..., 3] > 0.05) & (pm[..., 3] < 0.95)
    check(edge.sum() > 1000, "No translucent glazing")
    for color in COLORS:
        bg = np.array(list(bytes.fromhex(color[1:])), np.float32) / 255
        expected = over(reference, bg)
        for factor in (1, 2, 4):
            size = (w // factor, h // factor)
            actual = over(resize(pm, size), bg)
            delta = float(np.abs(actual - resize(expected, size)).max() * 255)
            check(delta <= 1.01, f"Halo on {color} at 1/{factor}: {delta}")
    print(
        f"Glass halo QA: {edge.sum()} translucent pixels, 3 backdrops × 3 scales passed"
    )


def proof(reference, ink, daylight, backdrops):
    # 4× native DP-1 pixel dimensions in every panel. The low-resolution
    # key art is shown at the same physical scale as the new render.
    left, top, right, bottom = rect(SIZE)
    w, h = 4 * (right - left), 4 * (bottom - top)
    margin = 48
    gutter = 32
    header = 180
    board = Image.new(
        "RGB", (2 * margin + 6 * w + 5 * gutter, h + header + margin), "#141a21"
    )
    draw = ImageDraw.Draw(board)
    draw.text(
        (margin, 22),
        "ASTRA-003    /    Glass study     /     400% at 3840 x 2160",
        fill="#f7efdd",
        font_size=52,
    )
    for i, (name, tile) in enumerate(
        zip(
            ("Key art", "Freestyle ink", "Daylight on table", *COLORS),
            (reference, ink, daylight, *backdrops),
        )
    ):
        x = margin + i * (w + gutter)
        draw.text((x, 109), name, fill="#d9e6ec", font_size=40)
        image = Image.fromarray(np.uint8(np.clip(tile * 255 + 0.5, 0, 255)))
        board.paste(image.resize((w, h), Image.Resampling.BICUBIC), (x, header))
    QA.mkdir(parents=True, exist_ok=True)
    board.save(QA / "bong_polish_compare.png")


def check_fringe(pm, layers):
    """Match stored antialiasing to the nearest fully covered piece of glass."""
    coverage = np.maximum(layers["body"], layers["stem"])
    core = coverage == 1
    _, labels = cv.distanceTransformWithLabels(
        (~core).astype(np.uint8), cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL
    )
    # The shadow behind the base has its own pigment and alpha.
    clear = cv.dilate(layers["shadow"], np.ones((9, 9), np.uint8)) == 0
    fringe = (coverage > 0) & (coverage < 1) & clear
    check(fringe.sum() > 100, "No antialiased glass edge")
    expected = pm[core][labels[fringe] - 1] * coverage[fringe, None]
    check(np.max(np.abs(pm[fringe] - expected)) <= 1.01 / 255, "Glass edge matte")


def verify(out, reference, layers):
    pm = np.asarray(Image.open(out / "bong_albedo_pm.png"), np.float32) / 255
    ink = np.asarray(Image.open(out / "bong_ink.png"), np.float32) / 255
    masks = np.asarray(Image.open(out / "bong_masks.png"), np.float32) / 255
    normal = (
        np.asarray(Image.open(out / "bong_refract_normal.png"), np.float32) / 127.5 - 1
    )
    check_fringe(pm, layers)
    halo(pm, reference)
    check(ink.min() == 0 and ink.max() == 1, "Ink range")
    for layer in (pm[..., 3], 1 - ink, *masks.transpose(2, 0, 1)):
        check(
            not layer[[0, -1]].any() and not layer[:, [0, -1]].any(),
            "Clipped silhouette",
        )
    check(
        np.abs(np.linalg.norm(normal, axis=-1) - 1).max() < 0.01,
        "Non-unit refraction normals",
    )
    h, w = ink.shape
    x0, y0, du, dv = BOX
    ex, ey = ANCHORS["bong"]["ember_point_uv"]
    ys, xs = np.where(masks[..., 3] > 0.5)
    check(
        abs(xs.mean() + 0.5 - (ex - x0) * w / du) < 4
        and abs(ys.mean() + 0.5 - (ey - y0) * h / dv) < 4,
        "Aperture registration",
    )
    water = masks[..., 1]
    cx = round((ANCHORS["bong"]["base_center_uv"][0] - x0) * w / du)
    start = np.argmax(water > 0.5, axis=0)
    check(min(start[cx - 90], start[cx + 90]) - start[cx] > 8, "Flat meniscus")
    check(
        np.max(masks[..., 1] + masks[..., 2]) <= 1.005, "Overlapping water and chamber"
    )
    if not (OUT / "plates/sesh_table/albedo_pm.png").exists():
        return
    # Both inputs are premultiplied DP-1 plates, with no shader effects.
    couch = crop(OUT / "plates/couch_speakers/albedo_pm.png")
    table = crop(OUT / "plates/sesh_table/albedo_pm.png")
    daylight = over(table, over(couch, np.array([0.78, 0.74, 0.62])))

    def composite(bg):
        return over(pm, bg) * ink[..., None]

    backdrops = [
        composite(np.array(list(bytes.fromhex(color[1:]))) / 255) for color in COLORS
    ]
    proof(
        crop(RAW / "key_art_master_4k.png"),
        ink,
        composite(cv.resize(daylight, (w, h))),
        backdrops,
    )
