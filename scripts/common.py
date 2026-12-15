"""Shared paths, fail-closed validation and RGB(A) file conventions."""

import hashlib
import json
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "assets/raw"
OUT = Path(os.getenv("JH_OUTPUT", ROOT / "assets/processed"))
QA = Path(os.getenv("JH_QA", ROOT / "docs/qa"))
ANCHORS = yaml.safe_load(
    (ROOT / "CONTRACT.md").read_text().split("```yaml")[1].split("```")[0]
)
SIZE = (ANCHORS["canvas"]["width"], ANCHORS["canvas"]["height"])
cv2.setNumThreads(2)


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cached(name, url, digest):
    path = ROOT / "models" / name
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        urllib.request.urlretrieve(url, tmp)
        check(sha(tmp) == digest, f"Checksum mismatch for {url}")
        tmp.replace(path)
    check(sha(path) == digest, f"Invalid cache {path}")
    return path


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def png(path, arr):
    path.parent.mkdir(parents=True, exist_ok=True)
    check(arr.dtype in (np.uint8, np.uint16), path)
    if arr.ndim == 3:
        arr = cv2.cvtColor(
            arr, cv2.COLOR_RGBA2BGRA if arr.shape[2] == 4 else cv2.COLOR_RGB2BGR
        )
    check(cv2.imwrite(str(path), arr, [cv2.IMWRITE_PNG_COMPRESSION, 5]), path)


def u8(x):
    return np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8)


def dilate_edges(rgb, alpha):
    """Extend opaque colour across the AA band and >=16 transparent pixels."""
    core = (alpha == 255).astype(np.uint8)
    check(core.any(), "Empty opaque core")
    if not core.all():
        dist, labels = cv2.distanceTransformWithLabels(
            1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
        )
        fringe = ((dist <= 18) | (alpha > 0)) & (core == 0)
        rgb = rgb.copy()
        rgb[fringe] = rgb[core != 0][labels[fringe] - 1]
    return rgb


def premultiply(rgb, alpha):
    rgb = dilate_edges(rgb, alpha)
    pm = ((rgb.astype(np.uint16) * alpha[..., None] + 127) // 255).astype(np.uint8)
    return np.dstack([pm, alpha])
