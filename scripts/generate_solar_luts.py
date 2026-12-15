"""Hosek–Wilkie RGB daylight with colour-science blackbody sun and art-directed twilight."""

import math
import re
import warnings

import numpy as np
from common import OUT, cached, check, png, write_json

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message=".*Matplotlib.*")
    import colour

LAT, LON = -33.5, 115.6
SKY_URL = "https://raw.githubusercontent.com/mmp/pbrt-v3/master/src/ext/ArHosekSkyModelData_RGB.h"


def coefficients():
    header = cached(
        "sky.h",
        SKY_URL,
        "ed5b2c94674ca2249aca289178de72821768e6b9f152a16835b944f80fe6a196",
    ).read_text()

    def read(key):
        data = (
            header.split("double datasetRGB" + key + "[]")[1]
            .split("{")[1]
            .split("}")[0]
        )
        rows = np.fromstring(
            re.sub("//.*", "", data).strip().rstrip(","), sep=","
        ).reshape(2, 10, 6, -1)
        # Turbidity 3, ground reflectance 0.2.
        return 0.8 * rows[0, 2] + 0.2 * rows[1, 2]

    return np.stack([np.hstack([read(i), read("Rad" + i)]) for i in "123"])


def daylight(table, elevation, sun):
    t = (max(0, elevation) / (np.pi / 2)) ** (1 / 3)
    weights = np.array([math.comb(5, i) * t**i * (1 - t) ** (5 - i) for i in range(6)])
    a, b, c, d, e, f, g, h, i, scale = np.einsum("rjk,j->kr", table, weights)

    def radiance(mu, cos_gamma):
        gamma = np.arccos(np.clip(cos_gamma, -1, 1))
        mie = (1 + cos_gamma**2) / (1 + i * i - 2 * i * cos_gamma) ** 1.5
        lum = (1 + a * np.exp(b / (mu + 0.01))) * (
            c + d * np.exp(e * gamma) + f * cos_gamma**2 + g * mie + h * np.sqrt(mu)
        )
        return np.maximum(lum * scale, 0) / 14

    # Integrate incident sky light over the hemisphere in equal solid angles.
    mu = (np.arange(24)[:, None, None] + 0.5) / 24
    phi = 2 * np.pi * np.arange(48)[None, :, None] / 48
    cosine = mu * sun[1] + np.sqrt(1 - mu**2) * np.hypot(sun[0], sun[2]) * np.cos(phi)
    diffuse = (2 * mu * radiance(mu, cosine)).mean((0, 1))
    return radiance(1, sun[1]), radiance(0.015, 0.55), diffuse


def record(table, hour):
    ha = math.radians(15 * (hour - 12) + LON - 120)
    lat = math.radians(LAT)
    sun = np.array(
        [math.sin(ha), math.cos(lat) * math.cos(ha), -math.sin(lat) * math.cos(ha)]
    )
    elevation = np.arcsin(sun[1])
    deg = float(np.degrees(elevation))
    day = float(np.clip((deg + 7) / 14, 0, 1))
    dusk = np.exp(-(((deg - 1) / 7) ** 2))
    zen, hor, diff = daylight(
        table, max(elevation, 0), sun if deg >= 0 else np.array([1.0, 0.0, 0.0])
    )
    zen = (
        day * zen
        + (1 - day) * np.array([0.007, 0.009, 0.042])
        + dusk * np.array([0.075, 0.03, 0.06])
    )
    hor = (
        day * hor
        + (1 - day) * np.array([0.04, 0.024, 0.081])
        + dusk * np.array([0.81, 0.174, 0.082])
    )
    kelvin = 2100 + 3850 * np.clip(sun[1] * 2.6, 0, 1)
    xyz = colour.sd_to_XYZ(colour.sd_blackbody(kelvin))
    direct = colour.XYZ_to_sRGB(xyz / xyz[1], apply_cctf_encoding=False)
    direct = (
        np.maximum(direct / direct.max(), 0)
        * np.clip((deg + 2) / 8, 0, 1)
        * (1.2 + max(0, sun[1]))
    )
    ground = (
        np.array([0.45, 0.21, 0.105]) * (day * diff + direct * max(0, sun[1]))
        + 0.32 * zen
    )
    return {
        "hour": hour,
        "sun_dir": sun.tolist(),
        "sun_elevation_deg": deg,
        "sun_color_linear": direct.tolist(),
        "sky_zenith_linear": zen.tolist(),
        "sky_horizon_linear": hor.tolist(),
        "ambient_ground_linear": ground.tolist(),
        "fog_tint_linear": (0.7 * hor + 0.3 * zen).tolist(),
        "tam_shadow_strength": 1 - 0.75 * day,
        "ember_spill_gain": 1.8 - 1.63 * day,
        "star_visibility": 1 - day,
        "side_monitor_tint_rgb": (0.32 * hor + 0.3 * zen + 0.14 * ground).tolist(),
    }


def build():
    table = coefficients()
    records = [record(table, hour) for hour in range(24)]
    columns = np.arange(256) * 24 / 256
    bands = np.arange(64)
    values = np.array(
        [
            np.linspace(r["sky_horizon_linear"], r["sky_zenith_linear"], 64)
            for r in records
        ]
    )
    lut = np.stack(
        [
            np.interp(columns, np.arange(24), values[:, y, c], period=24)
            for y in bands
            for c in range(3)
        ]
    )
    lut = lut.reshape(64, 3, 256).transpose(0, 2, 1)
    check(lut.min() >= 0 and lut.max() < 4, "Sky exceeds LUT headroom")
    path = OUT / "luts"
    png(path / "sw_wa_solar_lut_24h.png", np.rint(lut * 65535 / 4).astype(np.uint16))
    write_json(
        path / "solar_params_24h.json",
        {
            "latitude": LAT,
            "longitude": LON,
            "timezone": "AWST",
            "declination_deg": 0,
            "turbidity": 3,
            "ground_albedo": 0.2,
            "source": SKY_URL,
            "layout": "256x64 RGB16 UNORM x4 linear sRGB. X = AWST hour/24 (wrap), Y = horizon to zenith. Sample at texel centers.",
            "view_transform": {
                "name": "ACES fitted",
                "coefficients": [2.51, 0.03, 2.43, 0.59, 0.14],
                "peak_nits": 800,
                "paper_white_nits": 203,
            },
            "hours": records,
        },
    )
