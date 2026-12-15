"""Motion textures and CPU reference projection using top-left coordinates."""

import math

import cv2 as cv
import numpy as np
from common import ANCHORS, OUT, SIZE, check, png, u8, write_json


def inhale_head(a, b, flow, reverse):
    """Resolve the large, rotating head separately from the independently moving wings.

    Landmarks are the iris, bill tip and crown on the two registered raw cels.
    The eye moves nearly 900 output pixels, outside DIS's local search range.
    """
    original = np.float32([[500, 251], [607, 259], [485, 216]])
    reach = np.float32([[795, 358], [914, 431], [800, 308]])
    before, after = (reach, original) if reverse else (original, reach)
    scale = np.float32(SIZE) / [1344, 756]
    transform = cv.getAffineTransform(
        np.float32(before * scale), np.float32(after * scale)
    )
    outline = (
        np.float32(
            [
                [424, 288],
                [440, 212],
                [518, 191],
                [620, 239],
                [620, 269],
                [552, 286],
                [533, 310],
                [451, 308],
            ]
        )
        * scale
    )
    if reverse:
        outline = cv.transform(
            outline[None],
            cv.getAffineTransform(
                np.float32(original * scale), np.float32(reach * scale)
            ),
        )[0]
    # Feather into the body field below the nape and in the empty matte.
    mask = np.zeros_like(a)
    cv.fillPoly(mask, [np.rint(outline).astype(np.int32)], 255)
    x, y, w, h = cv.boundingRect(mask)
    roi = np.s_[y - 100 : y + h + 100, x - 100 : x + w + 100]
    weight = cv.GaussianBlur(mask[roi], (0, 0), 20).astype(np.float32) / 255
    yy, xx = np.mgrid[roi].astype(np.float32)
    grid = np.dstack([xx, yy])
    mapped = cv.transform(grid, transform)
    aligned = cv.remap(b, mapped, None, cv.INTER_LINEAR)
    delta = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(
        a[roi].copy(), aligned, None
    )
    # Suppress matches to the occluding wing outside the facial features.
    delta *= np.minimum(1, 24 / np.maximum(np.linalg.norm(delta, axis=2), 1))[..., None]
    # Keep the registered features fixed while allowing local ink variation
    # in the spaces between them. This also protects the narrow tip.
    for px, py in before * scale:
        influence = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2 * 36**2)).astype(
            np.float32
        )
        delta *= (1 - influence)[..., None]
        weight += influence * (1 - weight)
    corrected = cv.transform(grid + delta, transform) - grid
    flow[roi] += weight[..., None] * (corrected - flow[roi])
    return flow


def flows():
    out = OUT / "motion"
    idle = "magpie_idle_slouch"

    def read(name):
        return cv.imread(
            str(OUT / "plates" / name / "albedo_pm.png"), cv.IMREAD_GRAYSCALE
        )

    base = read(idle)
    fields = {}
    for suffix in ("exhale", "head_nod_down", "rip_inhale", "blink"):
        pose = "magpie_" + suffix
        if not (OUT / "plates" / pose / "albedo_pm.png").exists():
            continue
        target = read(pose)
        for src, dst, a, b in ((idle, pose, base, target), (pose, idle, target, base)):
            flow = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(
                a, b, None
            )
            if suffix == "rip_inhale":
                flow = inhale_head(a, b, flow, src == pose)
            check(
                np.isfinite(flow).all() and np.any(flow), f"Invalid flow {src}->{dst}"
            )
            fields[f"{src}_to_{dst}.png"] = flow
    peak = max(1, math.ceil(max(float(np.abs(f).max()) for f in fields.values())))
    for name, f in fields.items():
        # PNG has no RG colour type. B is reserved and always zero.
        data = np.zeros((*f.shape[:2], 3), np.uint16)
        data[:, :, :2] = np.rint(32768 + f * (32767 / peak)).astype(np.uint16)
        png(out / name, data)
    write_json(
        out / "flow_meta.json",
        {
            "max_disp_px": peak,
            "files": list(fields),
            "size": SIZE,
            "decode": "(RG16 - 32768) * max_disp_px / 32767, x right, y down; B unused",
        },
    )


def speakers():
    w, h = SIZE
    image = np.zeros((h, w, 4), np.uint8)
    image[:, :, :2] = 128
    for key, selector in (("left_armrest", 128), ("right_armrest", 255)):
        spec = ANCHORS["speakers"][key]
        x, y = np.array(spec["center_uv"]) * SIZE
        r = w * spec["radius_u"]
        ys, xs = (
            slice(int(y - r), math.ceil(y + r)),
            slice(int(x - r), math.ceil(x + r)),
        )
        yy, xx = np.mgrid[ys, xs]
        dx, dy = xx + 0.5 - x, yy + 0.5 - y
        d = np.hypot(dx, dy)
        t = np.clip(d / r, 0, 1)
        profile = (1 - t * t * (3 - 2 * t)) + 0.14 * np.exp(-(((t - 0.63) / 0.09) ** 2))
        local = image[ys, xs]
        sel = d < r
        local[sel, :3] = u8(
            np.stack(
                [
                    0.5 + 0.5 * dx / np.maximum(d, 1e-8),
                    0.5 + 0.5 * dy / np.maximum(d, 1e-8),
                    profile,
                ],
                axis=-1,
            )[sel]
        )
        local[sel, 3] = selector
        check(np.any(local[..., 3] == selector), key)
    png(OUT / "speakers/speaker_excursion_map.png", image)
    write_json(
        OUT / "speakers/speakers_meta.json",
        {
            "size": SIZE,
            "speakers": ANCHORS["speakers"],
            "channels": "RG radial (+Y down), B excursion, A 0/128/255 none/left/right",
        },
    )


def curl_noise():
    n = 256
    k = np.fft.fftfreq(n)
    rad = np.hypot(k[:, None], k)
    psi = np.fft.ifft2(
        np.fft.fft2(np.random.default_rng(71).normal(size=(n, n)))
        * np.exp(-((rad / 0.067) ** 2))
        / (rad + 0.012)
    ).real
    # Quantize the potential BEFORE differencing. Mixed differences then cancel
    # exactly even after reading the PNG. Match values and tangents at both seams.
    psi = np.rint(psi * (12000 / np.abs(psi).max())).astype(np.int32)
    for a in (psi, psi.T):
        a[0] = (a[0] + a[-1]) // 2
        a[-1] = a[0]
    # Apply the linear constraints after both rounded seam averages.
    for a in (psi, psi.T):
        a[1] = 2 * a[0] - a[-2]

    def diff(f, axis):
        return np.roll(f, -1, axis) - np.roll(f, 1, axis)

    velocity = np.stack([diff(psi, 0), -diff(psi, 1)], axis=-1)
    velocity *= 32767 // np.abs(velocity).max()
    check(np.any(velocity) and np.abs(velocity).max() <= 32767, "Invalid curl range")
    path = OUT / "fluid/curl_noise_256.png"
    png(path, np.dstack([velocity + 32768, np.full_like(psi, 32768)]).astype(np.uint16))
    decoded = (
        cv.imread(str(path), cv.IMREAD_UNCHANGED)[:, :, 2:0:-1].astype(float) - 32768
    ) / 32767
    div = np.abs(diff(decoded[:, :, 0], 1) + diff(decoded[:, :, 1], 0)).max() / 2
    seam = max(np.abs(a[0] - a[-1]).max() for a in (decoded, decoded.swapaxes(0, 1)))
    check(div < 1e-4 and seam == 0, (div, seam))
    return {"divergence_max": float(div), "seam_error": float(seam)}


def calibrate():
    cfg = {
        "grid": [480, 270],
        "dt_ref": 1 / 120,
        "viscosity": 0.012,
        "vorticity_eps": 1.6,
        "buoyancy_y": 1.5,
        "velocity_dissipation": 0.35,
        "density_dissipation": 0.22,
        "speaker_impulse_gain": 1.0,
        "window_drag_gain": 1.0,
        "beak_exhale_gain": 1.0,
        "jacobi_iters": 20,
    }
    w, h = cfg["grid"]
    dt = cfg["dt_ref"]
    y, x = np.indices((h, w), dtype=np.float32)

    def jet(pos, direction, width):
        cx, cy = np.multiply(pos, [w, h])
        weight = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * width**2)).astype(
            np.float32
        )
        return weight[:, :, None] * np.array(direction, np.float32)

    a = ANCHORS["magpie"]
    exhale = jet(a["beak_exhale_nozzle_uv"], a["beak_exhale_dir_xy"], 4)
    bass = sum(
        jet(s["center_uv"], s["impulse_dir_xy"], 8)
        for s in ANCHORS["speakers"].values()
    )
    density = np.zeros_like(x)
    vel = np.zeros((h, w, 2), np.float32)
    cross = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.float32)

    def neighbors(a):
        return cv.filter2D(a, -1, cross, borderType=cv.BORDER_REPLICATE)

    def dx(a):
        return cv.filter2D(a, -1, np.array([[-0.5, 0, 0.5]], np.float32))

    def dy(a):
        return cv.filter2D(a, -1, np.array([[-0.5, 0, 0.5]], np.float32).T)

    peak = 0.0
    peak_rho = 0.0
    pressure = np.zeros_like(x)
    for step in range(1000):
        t = step * dt
        win = abs(x - 260 - 58 * math.sin(t * 1.8)) < 42
        solid = (win & (y > 27) & (y < 78)) | (
            (x > 64) & (x < 135) & (y > 85) & (y < 180)
        )
        wake = (
            (cv.dilate(solid.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
            & ~solid
            & (y < 85)
        )
        bx = x - dt * vel[..., 0]
        by = y - dt * vel[..., 1]
        vel = cv.remap(vel, bx, by, cv.INTER_LINEAR) * math.exp(
            -dt * cfg["velocity_dissipation"]
        )
        density = cv.remap(density, bx, by, cv.INTER_LINEAR) * math.exp(
            -dt * cfg["density_dissipation"]
        )
        vel += cfg["viscosity"] * dt * (neighbors(vel) - 4 * vel)
        vel += bass * (
            dt * 500 * cfg["speaker_impulse_gain"] * max(0, math.cos(12 * t)) ** 8
        )
        if step % 320 < 98:
            vel += exhale * (dt * 350 * cfg["beak_exhale_gain"])
            density += dt * 3 * exhale[:, :, 0]
        vel[wake, 0] += dt * 440 * math.cos(1.8 * t) * cfg["window_drag_gain"]
        vel[..., 1] -= dt * cfg["buoyancy_y"] * density * 10
        vel[solid] = 0
        omega = dx(vel[..., 1]) - dy(vel[..., 0])
        gx, gy = dx(abs(omega)), dy(abs(omega))
        strength = (
            dt * cfg["vorticity_eps"] * omega / (np.sqrt(gx * gx + gy * gy) + 1e-6)
        )
        vel[..., 0] += gy * strength
        vel[..., 1] -= gx * strength
        vel[solid] = 0
        divergence = dx(vel[..., 0]) + dy(vel[..., 1])
        count = np.maximum(4 - neighbors(solid.astype(np.float32)), 1)
        pressure[solid] = 0
        for _ in range(cfg["jacobi_iters"]):
            pressure = (neighbors(pressure) - divergence) / count
            pressure[solid] = 0
        vel[..., 0] -= dx(pressure)
        vel[..., 1] -= dy(pressure)
        vel[solid] = 0
        density[solid] = 0
        speed = float(cv.magnitude(vel[..., 0], vel[..., 1]).max())
        rho = float(density.max())
        check(
            speed < 480
            and rho < 10
            and np.isfinite(vel).all()
            and np.isfinite(density).all(),
            f"Unstable step {step}",
        )
        peak = max(peak, speed)
        peak_rho = max(peak_rho, rho)
    check(peak > 1 and peak_rho > 0.1, "No impulse response")
    # Record the tested stability bounds. Transient maxima are diagnostics
    # and sensitive to SIMD rounding after 1000 nonlinear steps.
    print("Observed max speed (cells/s) and density", peak, peak_rho)
    cfg["validation"] = dict(
        steps=1000,
        finite=True,
        speed_below_cells_s=480,
        density_below=10,
        **curl_noise(),
    )
    print("Fluid", cfg["validation"], flush=True)
    write_json(OUT / "fluid/fluid_calibration.json", cfg)
