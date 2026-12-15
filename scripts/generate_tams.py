"""Nested toroidal nib strokes and print-stock channels."""

import cairo
import cv2 as cv
import numpy as np
from common import OUT, check, png, u8
from scipy.ndimage import gaussian_filter

N = 512


def stroke(ctx, rng, angle):
    origin = rng.uniform(0, N, 2)
    theta = angle + rng.normal(0, 0.054)
    v = np.array([np.cos(theta), np.sin(theta)])
    normal = np.array([-v[1], v[0]])
    length = rng.uniform(21, 103)
    p0 = origin
    p1 = origin + length * 0.29 * v + normal * rng.normal(0, 1.55)
    p2 = origin + length * 0.71 * v + normal * rng.normal(0, 1.7)
    p3 = origin + length * v
    a, b = normal * rng.uniform(0.48, 2.3, 2)[:, None]
    # Cubic boundaries meet at pointed tips. Repeat any crossing at the seam.
    for dx in (-N, 0, N):
        for dy in (-N, 0, N):
            x, y = origin + [dx, dy]
            if min(x, y) < -110 or max(x, y) > N + 110:
                continue
            ctx.save()
            ctx.translate(dx, dy)
            ctx.move_to(*p0)
            ctx.curve_to(*(p1 + a), *(p2 + b), *p3)
            ctx.curve_to(*(p2 - b), *(p1 - a), *p0)
            ctx.fill()
            ctx.restore()
    return theta


def hatch(rng):
    layers = []
    vector = np.zeros((N, N, 2))
    ink = np.zeros((N, N), np.uint8)
    for level, (angle, count) in enumerate(
        zip([-0.67, -0.67, 0.92, 0.92, -0.13, 1.43], [145, 300, 480, 740, 1190, 1740])
    ):
        surface = cairo.ImageSurface(cairo.FORMAT_A8, N, N)
        ctx = cairo.Context(surface)
        ctx.set_source_rgba(0, 0, 0, 1)
        angles = [stroke(ctx, rng, angle) for _ in range(count)]
        surface.flush()
        coverage = np.frombuffer(surface.get_data(), np.uint8).reshape(N, N)
        theta = np.mean(angles)
        vector += coverage[..., None] * [np.cos(2 * theta), np.sin(2 * theta)]
        ink = np.maximum(ink, coverage)
        layer = 255 - ink
        if layers:
            check(
                (layer <= layers[-1]).all() and layer.mean() < layers[-1].mean(),
                "Non-nested TAM",
            )
        layers.append(layer)
        png(OUT / f"tams/tam_L{level}.png", layer)
    direction = u8((np.arctan2(vector[..., 1], vector[..., 0]) / (2 * np.pi)) % 1)
    png(OUT / "tams/tam_pack_0123.png", np.dstack(layers[:4]))
    png(
        OUT / "tams/tam_pack_45.png",
        np.dstack([*layers[4:], direction, np.full_like(ink, 255)]),
    )


def blue_noise(rng):
    # Ulichney void-and-cluster. A large offset on occupied pixels allows
    # max (tightest cluster) and min (largest void) on one energy array.
    mask = np.zeros((N, N), np.float32)
    count = N * N // 10
    mask.flat[rng.choice(N * N, count, replace=False)] = 1
    y, x = np.mgrid[-6:7, -6:7]
    kernel = np.exp(-(x * x + y * y) / (2 * 1.5**2)).astype(np.float32)
    kernel[6, 6] += 32
    energy = cv.filter2D(np.pad(mask, 6, mode="wrap"), -1, kernel)[6:-6, 6:-6].copy()
    spans = (np.arange(N)[:, None] + np.arange(-6, 7)) % N

    def adjust(index, sign):
        i, j = divmod(index, N)
        energy[spans[i, :, None], spans[j]] += sign * kernel

    for _ in range(count):
        full = energy.argmax()
        adjust(full, -1)
        empty = energy.argmin()
        adjust(empty, 1)
        if full == empty:
            break
    initial = energy.copy()
    ranks = np.full(N * N, -1, np.int32)
    for k in range(count - 1, -1, -1):
        full = energy.argmax()
        ranks[full] = k
        adjust(full, -1)
    energy = initial
    # Above 50%, minimizing energy equals maximizing complementary clusters.
    for k in range(count, N * N):
        empty = energy.argmin()
        ranks[empty] = k
        adjust(empty, 1)
    check(ranks.min() == 0, "Incomplete blue noise rank map")
    return (ranks.reshape(N, N) // 1024).astype(np.uint8)


def build():
    rng = np.random.default_rng(231)
    hatch(rng)

    def grain(sigma):
        a = gaussian_filter(rng.standard_normal((N, N)), sigma, mode="wrap")
        return a / a.std()

    paper = u8(0.5 + 0.083 * grain(1.6) + 0.043 * grain(5) + 0.04 * grain(0.4))
    tooth = u8(0.5 + 0.11 * grain((0.7, 3)) + 0.05 * grain((4, 0.8)))
    y, x = np.mgrid[:N, :N]
    dots = np.cos(2 * np.pi * (55 * x + 23 * y) / N) + np.cos(
        2 * np.pi * (55 * y - 23 * x) / N
    )
    png(
        OUT / "textures/paper_benday_bluenoise.png",
        np.dstack([paper, tooth, u8(0.5 + dots * 0.32), blue_noise(rng)]),
    )
