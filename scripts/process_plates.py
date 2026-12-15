"""Border-connected matte extraction and ink-independent macro geometry."""

import logging
from concurrent.futures import ThreadPoolExecutor

import cv2 as cv
import numpy as np
import onnxruntime as ort
from common import (
    ANCHORS,
    OUT,
    RAW,
    SIZE,
    cached,
    check,
    png,
    premultiply,
    sha,
    u8,
    write_json,
)
from scipy import ndimage as nd

CORE = [
    "bg_scarp_ridge",
    "mid_jarrah_clearing",
    "ground_laterite_balga",
    "couch_speakers",
    "sesh_table",
    "fg_gum_leaves",
    "magpie_idle_slouch",
    "magpie_exhale",
]
SECONDARY = [
    "magpie_head_nod_down",
    "magpie_rip_inhale",
    "magpie_blink",
    "side_dp2_1080p",
    "side_hdmi_portrait",
]
WILD = {
    "roo": (7, "day"),
    "fairywren": (10, "day"),
    "cockatoo": (5, "day"),
    "bobtail": (4, "day"),
    "sugarglider": (5, "night"),
    "frogmouth": (2, "night"),
    "moths": (14, "night"),
}
SIDE = {"side_dp2_1080p": (1920, 1080), "side_hdmi_portrait": (1080, 1920)}


def disk(n):
    return cv.getStructuringElement(cv.MORPH_ELLIPSE, (n, n))


def matte(rgb, name):
    # Reject isolated compression specks before closing small breaches in outlines.
    mx = rgb.max(2)
    # Both delivered bird mattes peak at code 2 in empty areas. Their
    # darkest leg feathers are only 3–7, well below the environment cutoff.
    seed = (mx > (4 if name.startswith("magpie") else 7)).astype(np.uint8)
    _n, labels, stats, _ = cv.connectedComponentsWithStats(seed)
    seed = (stats[labels, cv.CC_STAT_AREA] >= 8).astype(np.uint8) * seed
    bird = name.startswith(("magpie", "wildlife_"))
    wall = cv.morphologyEx(seed, cv.MORPH_CLOSE, disk(5 if bird else 3))
    outside = np.pad(wall, 1)
    cv.floodFill(outside, None, (0, 0), 2, flags=4)
    inside = outside[1:-1, 1:-1] != 2
    if not bird:
        # Preserve large enclosed negative spaces (branches, handles and crates).
        holes = (inside & (wall == 0)).astype(np.uint8)
        _, lab, s, _ = cv.connectedComponentsWithStats(holes)
        inside[(holes != 0) & (s[lab, cv.CC_STAT_AREA] > 60)] = False
    if name in ("mid_jarrah_clearing", "fg_gum_leaves"):
        top = len(rgb) // 4
        pale = (mx[:top] > 162) & ((mx[:top] - rgb[:top].min(2)) < 41)
        # Avoid single-pixel paper highlights on twigs.
        openings = cv.morphologyEx(pale.astype(np.uint8), cv.MORPH_OPEN, disk(3))
        inside[:top][cv.dilate(openings, disk(3)) != 0] = False
    check(inside.any(), f"{name}: empty silhouette")
    return inside.astype(np.uint8) * 255


def depth_session():
    model = cached(
        "depth.onnx",
        "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx",
        "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c",
    )
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    return ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])


def geometry(rgb, mask, session):
    gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    contrast = np.maximum.reduce(
        [cv.morphologyEx(gray, cv.MORPH_BLACKHAT, disk(k)) for k in (5, 13, 23)]
    )
    local = cv.adaptiveThreshold(
        gray, 255, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY_INV, 15, 6
    )
    ink = (
        (gray < 96) & (((contrast > 13) & (local > 0)) | (gray < 15)) & (mask > 0)
    ).astype(np.uint8) * 255
    erase = cv.dilate(ink, disk(5))
    clean = cv.addWeighted(
        cv.inpaint(rgb, erase, 4, cv.INPAINT_TELEA),
        0.5,
        cv.inpaint(rgb, erase, 4, cv.INPAINT_NS),
        0.5,
        0,
    )
    # Both dimensions must be patch multiples. Preserve the original aspect.
    h, w = gray.shape
    scale = min(924 / max(w, h), 518 / min(w, h))
    shape = tuple(max(14, round(v * scale / 14) * 14) for v in (w, h))
    tensor = cv.resize(clean, shape, interpolation=cv.INTER_AREA) / 255.0
    tensor = (
        ((tensor - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225])
        .transpose(2, 0, 1)[None]
        .astype("float32")
    )
    z = session.run(None, {session.get_inputs()[0].name: tensor})[0].squeeze()
    z = cv.resize(z, (w, h), interpolation=cv.INTER_CUBIC)
    lo, hi = np.percentile(z[mask > 0], [0.5, 99.5])
    check(hi > lo, "Flat depth prediction")
    z = cv.bilateralFilter(
        np.clip((z - lo) / (hi - lo), 0, 1).astype("float32"), 13, 0.09, 5
    )
    return ink, cv.GaussianBlur(z, (0, 0), 2.5)


def sdf(solid):
    dist = nd.distance_transform_edt(solid)
    dist -= nd.distance_transform_edt(~solid)
    return np.rint(np.clip(32768 + dist * (32767 / 64), 0, 65535)).astype(np.uint16)


def process(name, rgb, size, session, group="plates"):
    target = OUT / group / name
    # Each wildlife cel has an independent matte, depth range and distance
    # field. Neighbouring silhouettes must never affect a frame's normals.
    count = 4 if group == "wildlife" else 1
    cells = np.split(rgb, count, axis=1)
    masks = [matte(cell, name) for cell in cells]
    mask = np.hstack(masks)
    geometry_maps = [geometry(cell, m, session) for cell, m in zip(cells, masks)]
    ink, z = (np.hstack(parts) for parts in zip(*geometry_maps))

    def resize(arr):
        return cv.resize(arr, size, interpolation=cv.INTER_LANCZOS4)

    alpha = resize(mask)
    if size == mask.shape[1::-1]:
        # Native-resolution plates do not receive Lanczos reconstruction.
        alpha = cv.GaussianBlur(alpha, (3, 3), 0.62)
    alpha[alpha < 8] = 0
    alpha[alpha > 247] = 255
    rgb = resize(rgb)
    ink = cv.min(resize(ink), alpha)
    sharpen = cv.addWeighted(rgb, 1.4, cv.GaussianBlur(rgb, (0, 0), 1.1), -0.4, 0)
    rgb[ink > 50] = sharpen[ink > 50]
    png(target / "albedo_pm.png", premultiply(rgb, alpha))
    png(target / "ink_mask.png", ink)
    z = np.clip(cv.resize(z, size, interpolation=cv.INTER_CUBIC), 0, 1)
    png(target / "depth.png", np.rint(z * 65535).astype(np.uint16))
    # Screen Y is downward. Depth increases towards the camera.
    dy, dx = (
        np.hstack(parts)
        for parts in zip(*(np.gradient(cell) for cell in np.split(z, count, axis=1)))
    )
    slope = np.hypot(dx, dy)
    line = (ink > 127) & (alpha == 255)
    # A narrow crater creates a gradient spike relative to adjacent macro form.
    residual = np.abs(slope - cv.GaussianBlur(slope, (0, 0), 2))
    spike = float(residual[line].max(initial=0))
    check(spike < 0.025 and np.isfinite(z).all(), f"{name}: ink crater {spike}")
    normals = np.stack([-dx * 24, dy * 24, np.ones_like(z)], axis=2)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    png(target / "normal.png", u8(0.5 + 0.5 * normals))
    png(
        target / "sdf.png",
        np.hstack([sdf(cell >= 128) for cell in np.split(alpha, count, axis=1)]),
    )
    print(name, size, "max ink gradient residual", spike, flush=True)
    return {
        "name": name,
        "size": size,
        "ink_pixels": int(line.sum()),
        "max_ink_gradient_residual": spike,
    }


def build(jobs, synthetic=False):
    session = depth_session()
    if synthetic:
        sample = np.zeros((180, 320, 3), np.uint8)
        cv.ellipse(sample, (160, 90), (110, 65), 0, 0, 360, (160, 102, 65), -1)
        cv.circle(sample, (160, 90), 27, (0, 0, 0), -1)
        cv.line(sample, (78, 63), (220, 80), (5, 5, 5), 3)
        check(matte(sample, "magpie_test")[90, 160] == 255, "Interior black lost")
        return [process("magpie_test", sample, (640, 360), session)]
    check(
        sha(RAW / "key_art_master_4k.png") == ANCHORS["canvas"]["key_art_sha256"],
        "Key art no longer matches contract",
    )
    paths = sorted((RAW / "plates").glob("*.png")) + sorted(
        (RAW / "wildlife").glob("*.png")
    )
    names = {p.stem for p in paths}
    check(set(CORE) <= names, f"Missing Wave 1 inputs: {set(CORE) - names}")
    missing = (set(SECONDARY) | {"wildlife_" + w for w in WILD}) - names
    if missing:
        logging.getLogger(__name__).warning(
            "Skipping pending Wave 2 plates: %s", sorted(missing)
        )

    def run(path):
        image = cv.imread(str(path), cv.IMREAD_COLOR_RGB)
        check(image is not None, path)
        native = image.shape[1::-1]
        if path.stem in CORE or path.stem.startswith("magpie_"):
            check(native == (1344, 756), path)
        if path.stem in SIDE:
            check(native == SIDE[path.stem], path)
        group = path.parent.name
        if group == "wildlife":
            check(native == (2048, 512), path)
            for i, cell in enumerate(np.split(image, 4, axis=1)):
                y, x = np.nonzero(cell.max(axis=2) > 7)
                check(
                    len(y) > 1000
                    and min(x.min(), y.min(), 511 - x.max(), 511 - y.max()) >= 16,
                    f"{path.stem} frame {i}: missing sprite or unsafe margins",
                )
        size = native if group == "wildlife" or path.stem.startswith("side_") else SIZE
        return process(path.stem, image, size, session, group)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(run, paths))
    wildlife = {
        "wildlife_" + name: {
            "frame_count": 4,
            "frame_w": 512,
            "frame_h": 512,
            "fps": fps,
            "period": 4 / fps,
            "schedule": schedule,
        }
        for name, (fps, schedule) in WILD.items()
        if "wildlife_" + name in names
    }
    if wildlife:
        write_json(OUT / "wildlife/wildlife_meta.json", wildlife)
    write_json(OUT / "plates/geometry_qa.json", results)
    return results
