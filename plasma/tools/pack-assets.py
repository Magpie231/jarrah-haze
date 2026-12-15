#!/usr/bin/python3
"""pack-assets.py — binds the runtime textures of org.magpie231.jarrahhaze.

For every runtime input it takes Astra's processed file from assets/processed/ when it exists
(CONTRACT.md section 5.2 paths) and otherwise builds a DEV PLACEHOLDER from assets/raw/ (FABLE-001
"--dev-placeholders"). Nothing is ever written to assets/processed/ (Astra's). Output goes to
plasma/org.magpie231.jarrahhaze/contents/ui/build/ together with meta.js / meta.json, which also
carry the CONTRACT.md section 3 anchor table (parsed from the contract itself), the 24 h solar
table and the fluid calibration.

Repacking is needed even for processed files: Qt Quick premultiplies an RGBA PNG when it loads
it, so premultiplied albedo is stored straight (RGB still edge-dilated), and data channels never
share a texture with a varying alpha.

    <plate>_albedo.png   RGBA straight, cropped to the silhouette's bounding box (meta.plates[..].crop)
    <plate>_aux.png      R normal x, G normal y (+Y up), B ink mask; opaque
    <plate>_sd.png       R signed distance (0.5 = edge, +-64 px at 4K), G depth; opaque, half size

Run with --status to print which inputs are processed and which are placeholders.
"""
import hashlib, json, math, re, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
RAW, PROC = ROOT / 'assets/raw', ROOT / 'assets/processed'
OUT = ROOT / 'plasma/org.magpie231.jarrahhaze/contents/ui/build'
PLATES = ['bg_scarp_ridge', 'mid_jarrah_clearing', 'ground_laterite_balga', 'couch_speakers',
          'sesh_table', 'magpie_idle_slouch', 'magpie_exhale', 'magpie_head_nod_down',
          'magpie_rip_inhale', 'magpie_blink', 'fg_gum_leaves', 'side_dp2_1080p', 'side_hdmi_portrait']
MAGPIE = ['magpie_idle_slouch', 'magpie_exhale', 'magpie_head_nod_down', 'magpie_rip_inhale', 'magpie_blink']
INTERIOR_BLACK = set(MAGPIE)                    # exterior flood fill only: black plumage stays opaque
SKY_POCKETS = {'mid_jarrah_clearing', 'fg_gum_leaves'}
WILDLIFE = ['roo', 'fairywren', 'cockatoo', 'bobtail', 'sugarglider', 'frogmouth', 'moths']
status = {}                                     # input -> 'processed' | 'placeholder' | 'absent'


def note(name, kind):
    status[name] = kind


# ------------------------------------------------------------------ CONTRACT.md section 3
def anchors():
    text = (ROOT / 'CONTRACT.md').read_text()
    block = re.search(r'```yaml\n(.*?)```', text, re.S).group(1)
    root, stack = {}, [(-1, None)]
    stack[0] = (-1, root)
    for line in block.splitlines():
        line = line.split('#')[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        key, _, value = line.strip().partition(':')
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        value = value.strip()
        if not value:
            parent[key] = {}
            stack.append((indent, parent[key]))
        elif value.startswith('['):
            parent[key] = [float(v) for v in value.strip('[]').split(',')]
        else:
            try:
                parent[key] = float(value)
            except ValueError:
                parent[key] = value
    return root


# ------------------------------------------------------------------ image helpers
def f32(im):
    return np.asarray(im, dtype=np.float32) / 255.0


def u8(a):
    return Image.fromarray(np.clip(np.asarray(a) * 255.0 + 0.5, 0, 255).astype(np.uint8))


def blur(a, radius):
    return f32(u8(a).filter(ImageFilter.GaussianBlur(radius)))


def blur_f(a, radius):
    """Gaussian blur of a float array (FFT, reflect-padded; Pillow cannot blur mode F)."""
    pad = int(radius * 3) + 1
    b = np.pad(a.astype(np.float32), pad, mode='reflect')
    fy = np.fft.fftfreq(b.shape[0])[:, None]
    fx = np.fft.rfftfreq(b.shape[1])[None, :]
    g = np.exp(-2 * (np.pi * radius) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[pad:-pad, pad:-pad].astype(np.float32)


def morph(mask, size, grow):
    f = ImageFilter.MaxFilter(size) if grow else ImageFilter.MinFilter(size)
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(f)) > 127


def dilate_rgb(rgb, alpha):
    """Push colour outward into the transparent pixels (>= 16 px at native size, far more at 4K)."""
    rgb = rgb.copy()
    known = (alpha > 0.02).astype(np.float32)
    for radius in (1.5, 3, 6, 12, 24):
        w = blur_f(known, radius)
        fill = np.stack([blur_f(rgb[..., c] * known, radius) for c in range(3)], -1) / np.maximum(w, 1e-4)[..., None]
        take = (known < 0.5) & (w > 0.004)
        rgb[take] = fill[take]
        known = np.maximum(known, take.astype(np.float32))
    return np.clip(rgb, 0, 1)


def tile_noise(n, lo, hi, seed, power=1.0):
    """Toroidal band-passed noise, 0..1, flat histogram."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij')
    r = np.hypot(fx, fy)
    band = np.exp(-(r / hi) ** 2) * (1 - np.exp(-(r / max(lo, 1e-3)) ** 2)) / np.maximum(r, 1) ** power
    a = np.real(np.fft.ifft2(f * band))
    rank = np.argsort(np.argsort(a.ravel())).reshape(n, n)
    return rank.astype(np.float32) / (n * n - 1)


def bbox_of(alpha, pad, shape):
    ys, xs = np.nonzero(alpha > 0.02)
    if len(xs) == 0:
        return 0, 0, shape[1], shape[0]
    return (max(0, xs.min() - pad), max(0, ys.min() - pad),
            min(shape[1], xs.max() + 1 + pad), min(shape[0], ys.max() + 1 + pad))


# ------------------------------------------------------------------ plates
def placeholder_plate(name):
    """Raw #000000-matted plate -> straight RGBA, ink, pillow normal, chessboard distance."""
    rgb = f32(Image.open(RAW / 'plates' / f'{name}.png').convert('RGB'))
    h, w = rgb.shape[:2]
    dark = rgb.max(-1) < 0.10
    # exterior flood fill of the matte from a 1 px black frame
    padded = Image.fromarray(np.pad(dark, 1, constant_values=True).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(padded, (0, 0), 128)
    outside = np.asarray(padded)[1:-1, 1:-1] == 128
    if name not in INTERIOR_BLACK:
        # enclosed matte pockets: dark areas wider than any ink line
        core = morph(dark, 9, False)
        outside |= morph(core, 11, True) & dark
    if name in SKY_POCKETS:
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        sat = rgb.max(-1) - rgb.min(-1)
        v = (np.arange(h, dtype=np.float32)[:, None] + 0.5) / h
        pale = (lum > 0.60) & (sat < 0.13) & (v < 0.25)
        outside |= morph(morph(pale, 3, False), 5, True) & pale
    alpha = blur((~outside).astype(np.float32), 0.8)
    alpha = np.clip((alpha - 0.25) / 0.6, 0, 1)
    rgb = dilate_rgb(rgb, np.where(alpha > 0.9, 1.0, 0.0))
    gray = Image.fromarray((rgb.mean(-1) * 255).astype(np.uint8))
    closing = gray.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    ink = np.clip((f32(closing) - f32(gray) - 0.16) / 0.22, 0, 1) * (rgb.max(-1) < 0.36) * alpha
    soft = blur_f(np.where(outside, 0.0, 1.0), 10)
    gy, gx = np.gradient(soft)
    nx, ny = -gx * 9.0, gy * 9.0                    # +Y up: image y runs down
    norm = np.sqrt(nx * nx + ny * ny + 1)
    normal = np.stack([nx / norm, ny / norm], -1) * 0.5 + 0.5
    inside = (~outside).astype(np.uint8) * 255
    reach = 22                                      # 64 px at 4K is ~22 px at the raw 1344 px width
    dist = np.zeros((h, w), np.float32)
    grow, shrink = Image.fromarray(inside), Image.fromarray(inside)
    for _ in range(reach):
        shrink = shrink.filter(ImageFilter.MinFilter(3)); dist += np.asarray(shrink) > 127
        grow = grow.filter(ImageFilter.MaxFilter(3)); dist -= np.asarray(grow) < 128
    sd = np.clip(0.5 + (dist + np.where(outside, 0.5, -0.5) * 0) / (2 * reach), 0, 1)
    return rgb, alpha, ink, normal, sd, np.full((h, w), 0.5, np.float32)


def processed_plate(name):
    d = PROC / 'plates' / name
    need = [d / f for f in ('albedo_pm.png', 'ink_mask.png', 'normal.png', 'sdf.png')]
    if not all(p.is_file() for p in need):
        return None
    pm = f32(Image.open(need[0]).convert('RGBA'))
    alpha = pm[..., 3]
    rgb = np.where(alpha[..., None] > 1 / 255, pm[..., :3] / np.maximum(alpha, 1 / 255)[..., None], pm[..., :3])
    size = (pm.shape[1], pm.shape[0])
    ink = f32(Image.open(need[1]).convert('L').resize(size, Image.BILINEAR))
    normal = f32(Image.open(need[2]).convert('RGB').resize(size, Image.BILINEAR))[..., :2]
    sdf = np.asarray(Image.open(need[3]).resize(size, Image.BILINEAR), dtype=np.float32)
    sdf = sdf / (65535.0 if sdf.max() > 255 else 255.0)
    depth = np.full(alpha.shape, 0.5, np.float32)
    if (d / 'depth.png').is_file():
        dp = np.asarray(Image.open(d / 'depth.png').resize(size, Image.BILINEAR), dtype=np.float32)
        depth = dp / (65535.0 if dp.max() > 255 else 255.0)
    return np.clip(dilate_rgb(rgb, alpha), 0, 1), alpha, ink, normal, sdf, depth


def load_plate(name):
    try:
        p = processed_plate(name)
    except Exception as e:                       # e.g. a file Astra is in the middle of writing
        print(f'pack-assets: {name}: processed files unreadable ({e}); using the raw plate', file=sys.stderr)
        p = None
    if p is not None:
        note(f'plates/{name}', 'processed')
        return p
    if (RAW / 'plates' / f'{name}.png').is_file():
        note(f'plates/{name}', 'placeholder')
        return placeholder_plate(name)
    note(f'plates/{name}', 'absent')
    return None


def write_plate(name, data, box):
    rgb, alpha, ink, normal, sd, depth = data
    h, w = alpha.shape
    x0, y0, x1, y1 = box
    crop = (slice(y0, y1), slice(x0, x1))
    u8(np.dstack([rgb[crop], alpha[crop]])).save(OUT / f'{name}_albedo.png')
    u8(np.dstack([normal[crop], ink[crop]])).save(OUT / f'{name}_aux.png')
    half = u8(np.dstack([sd[crop], depth[crop], np.zeros_like(sd[crop])]))
    half.resize((max(1, half.width // 2), max(1, half.height // 2)), Image.BILINEAR).save(OUT / f'{name}_sd.png')
    return dict(crop=[x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h], size=[x1 - x0, y1 - y0],
                texel=[1 / w, 1 / h], source=status[f'plates/{name}'])


def plates():
    meta, group = {}, {}
    for name in PLATES:
        data = load_plate(name)
        if data is None:
            continue
        if name in MAGPIE:
            group[name] = data
            continue
        pad = max(8, data[1].shape[1] // 56)
        meta[name] = write_plate(name, data, bbox_of(data[1], pad, data[1].shape))
    if group:                                    # every pose shares one crop: they stay registered
        base = group['magpie_idle_slouch'][1].shape
        same = {k: v for k, v in group.items() if v[1].shape == base}
        pad = max(8, base[1] // 56)
        boxes = [bbox_of(v[1], pad, base) for v in same.values()]
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        for name, data in same.items():
            meta[name] = write_plate(name, data, box)
    return meta


# ------------------------------------------------------------------ plate-independent textures
def tams():
    d = PROC / 'tams'
    if (d / 'tam_pack_0123.png').is_file() and (d / 'tam_pack_45.png').is_file():
        note('tams', 'processed')
        a, b = f32(Image.open(d / 'tam_pack_0123.png').convert('RGBA')), f32(Image.open(d / 'tam_pack_45.png').convert('RGBA'))
        levels = [a[..., 0], a[..., 1], a[..., 2], a[..., 3], b[..., 0], b[..., 1]]
    else:
        note('tams', 'placeholder')
        n, s = 512, 2
        rng = np.random.default_rng(7)
        img = Image.new('L', (n * s, n * s), 255)
        draw = ImageDraw.Draw(img)
        levels = []
        # nested: each level only adds strokes to the one before
        for angle, count in ((38, 26), (38, 30), (38, 44), (128, 40), (128, 56), (83, 90)):
            a = math.radians(angle + rng.uniform(-3, 3))
            dx, dy = math.cos(a), math.sin(a)
            for _ in range(count):
                cx, cy = rng.uniform(0, n * s, 2)
                length = rng.uniform(90, 260) * s
                width = int(rng.uniform(1.6, 3.4) * s)
                bend = rng.uniform(-0.06, 0.06)
                pts = []
                for k in range(9):
                    t = k / 8 - 0.5
                    pts.append((cx + dx * t * length - dy * bend * length * (1 - 4 * t * t),
                                cy + dy * t * length + dx * bend * length * (1 - 4 * t * t)))
                for ox in (-n * s, 0, n * s):
                    for oy in (-n * s, 0, n * s):
                        draw.line([(x + ox, y + oy) for x, y in pts], fill=0, width=width, joint='curve')
            levels.append(f32(img.resize((n, n), Image.LANCZOS)))
    u8(np.dstack(levels[:3])).save(OUT / 'tam_012.png')
    u8(np.dstack(levels[3:])).save(OUT / 'tam_345.png')


def paper():
    p = PROC / 'textures/paper_benday_bluenoise.png'
    if p.is_file():
        note('paper', 'processed')
        a = f32(Image.open(p).convert('RGBA'))
        grain, tooth, benday, blue = (a[..., k] for k in range(4))
    else:
        note('paper', 'placeholder')
        n = 512
        grain = 0.5 + (tile_noise(n, 6, 90, 11, 0.6) - 0.5) * 0.55
        tooth = 0.5 + (tile_noise(n, 2, 24, 12, 1.0) - 0.5) * 0.7
        y, x = np.mgrid[0:n, 0:n] / n
        # a screen on the integer lattice (14, 8), (-8, 14): rotated ~30 degrees and still toroidal
        benday = 0.5 + 0.25 * (np.cos(2 * np.pi * (14 * x + 8 * y)) + np.cos(2 * np.pi * (-8 * x + 14 * y)))
        blue = tile_noise(n, 70, 400, 13, 0.0)
    u8(np.dstack([grain, tooth, benday])).save(OUT / 'paper.png')
    u8(blue).save(OUT / 'blue_noise.png')


def gobo():
    """A cols x rows atlas of looping frames, R = transmission, UV wrapping inside each cell."""
    p = PROC / 'gobos/canopy_gobo_atlas.png'
    info = dict(cols=4, rows=4, fps=4.0)
    if p.is_file():
        note('gobo', 'processed')
        im = Image.open(p).convert('L')
        try:
            m = json.loads((PROC / 'gobos/gobo_meta.json').read_text())
            info.update(cols=int(m.get('cols', 4)), rows=int(m.get('rows', 4)), fps=float(m.get('fps', 4)))
        except (OSError, ValueError):
            pass
    else:
        note('gobo', 'placeholder')
        n, g = 256, 4
        a, b = tile_noise(n, 3, 13, 21, 0.4), tile_noise(n, 5, 20, 22, 0.2)
        atlas = np.zeros((n * g, n * g), np.float32)
        for f in range(g * g):                       # the second octave slides one tile per loop
            s = int(round(f * n / (g * g)))
            frame = np.clip((a * 0.65 + np.roll(b, (s, s // 2 * 2), (0, 1)) * 0.35 - 0.40) / 0.22, 0, 1)
            atlas[(f // g) * n:(f // g + 1) * n, (f % g) * n:(f % g + 1) * n] = frame
        im = u8(atlas)
    im.convert('RGB').save(OUT / 'gobo.png')
    info['cell'] = im.width // info['cols']
    return info


def sky_lut(rows):
    """sw_wa_solar_lut_24h: x = hour / 24, y = horizon (bottom?) to zenith; stored here as
    257 columns (the first repeated, so hour 23.x interpolates toward hour 0) of
    (linear / scale) ** (1 / 2.2), top row = zenith."""
    p = PROC / 'luts/sw_wa_solar_lut_24h.png'
    lin = None
    if p.is_file():
        try:
            from PyQt6.QtGui import QImage
            q = QImage(str(p)).convertToFormat(QImage.Format.Format_RGBA64)
            buf = q.constBits(); buf.setsize(q.sizeInBytes())
            arr = np.frombuffer(buf, np.uint16).reshape(q.height(), q.bytesPerLine() // 8, 4)[:, :q.width(), :3]
            lin = arr.astype(np.float32) / 65535.0 * 4.0         # "RGB16 UNORM x4 linear sRGB"
            # "Y = horizon to zenith": row 0 is the horizon; flip so the top row is the zenith
            lin = lin[::-1]
            note('sky_lut', 'processed')
        except Exception as e:
            print(f'pack-assets: could not read {p.name} ({e}); building the sky strip from solar_params', file=sys.stderr)
    if lin is None:
        note('sky_lut', 'placeholder')
        up = np.linspace(1, 0, 64, dtype=np.float32)[:, None, None] ** 0.62
        zen = np.array([r['sky_zenith_linear'] for r in rows], np.float32)
        hor = np.array([r['sky_horizon_linear'] for r in rows], np.float32)
        x = np.arange(256) / 256 * 24
        i0 = np.floor(x).astype(int) % 24; f = (x - np.floor(x))[:, None]
        z = zen[i0] * (1 - f) + zen[(i0 + 1) % 24] * f
        h = hor[i0] * (1 - f) + hor[(i0 + 1) % 24] * f
        lin = h[None] * (1 - up) + z[None] * up
    scale = float(max(1.0, lin.max()))
    enc = np.clip(lin / scale, 0, 1) ** (1 / 2.2)
    enc = np.concatenate([enc, enc[:, :1]], 1)
    u8(enc).save(OUT / 'sky_lut.png')
    return dict(scale=scale)


def curl():
    p = PROC / 'fluid/curl_noise_256.png'
    if p.is_file():
        note('curl_noise', 'processed')
        Image.open(p).convert('RGB').save(OUT / 'curl_noise.png')
        return
    note('curl_noise', 'placeholder')
    n = 256
    rng = np.random.default_rng(31)
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij')
    r = np.hypot(fx, fy)
    psi = np.fft.fft2(rng.standard_normal((n, n))) * np.exp(-(r / 14.0) ** 2) * (r > 0) / np.maximum(r, 1) ** 1.2
    vx = np.real(np.fft.ifft2(1j * fy * psi))       # v = (d psi / dy, -d psi / dx): divergence-free
    vy = np.real(np.fft.ifft2(-1j * fx * psi))
    k = 0.5 / max(np.abs(vx).max(), np.abs(vy).max())
    u8(np.dstack([0.5 + vx * k, 0.5 + vy * k, np.full((n, n), 0.5)])).save(OUT / 'curl_noise.png')


def speakers(a):
    p = PROC / 'speakers/speaker_excursion_map.png'
    if p.is_file():
        im = Image.open(p).convert('RGBA')
        if abs(im.width / im.height - 16 / 9) < 0.01:
            note('speaker_excursion_map', 'processed')
            im.convert('RGB').resize((1920, 1080), Image.BILINEAR).save(OUT / 'speakers.png')
            return
        print('pack-assets: speaker_excursion_map.png is not full-canvas 16:9; using the placeholder '
              '(a cropped layout needs speakers_meta.json bound here)', file=sys.stderr)
    note('speaker_excursion_map', 'placeholder')
    w, h = 1920, 1080
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x + 0.5) / w, (y + 0.5) / h
    out = np.zeros((h, w, 3), np.float32); out[..., :2] = 0.5
    for s in (a['speakers']['left_armrest'], a['speakers']['right_armrest']):
        dx, dy = (u - s['center_uv'][0]) / s['radius_u'], (v - s['center_uv'][1]) / (s['radius_u'] * 16 / 9)
        r = np.hypot(dx, dy)
        inside = r < 1.0
        # cone profile: dust cap moves most, the roll surround a little, zero at the rim
        prof = np.where(r < 0.28, 1.0, np.clip((1.0 - r) / 0.72, 0, 1) ** 0.8) * (1 - np.clip((r - 0.9) / 0.1, 0, 1))
        out[..., 0] = np.where(inside, 0.5 + 0.5 * dx / np.maximum(r, 1e-3), out[..., 0])
        out[..., 1] = np.where(inside, 0.5 + 0.5 * dy / np.maximum(r, 1e-3), out[..., 1])
        out[..., 2] = np.where(inside, prof, out[..., 2])
    u8(out).save(OUT / 'speakers.png')


def bong(a):
    d = PROC / 'bong'
    b = a['bong']['bbox_uvwh']
    need = [d / f for f in ('bong_albedo_pm.png', 'bong_ink.png', 'bong_refract_normal.png', 'bong_masks.png')]
    if all(p.is_file() for p in need):
        note('bong', 'processed')
        pm = f32(Image.open(need[0]).convert('RGBA'))
        size = (pm.shape[1], pm.shape[0])
        alpha = pm[..., 3]
        rgb = np.where(alpha[..., None] > 1 / 255, pm[..., :3] / np.maximum(alpha, 1 / 255)[..., None], pm[..., :3])
        ink = f32(Image.open(need[1]).convert('RGBA').resize(size, Image.BILINEAR))
        ink = ink[..., 3] if ink[..., 3].min() < 0.99 else 1 - ink[..., :3].mean(-1)
        nrm = f32(Image.open(need[2]).convert('RGB').resize(size, Image.BILINEAR))[..., :2]
        m = f32(Image.open(need[3]).convert('RGBA').resize(size, Image.BILINEAR))
        water, milk, ember = m[..., 1], m[..., 2], m[..., 3]
        thick = m[..., 0]
        pitch = 17.0
        try:
            pitch = float(json.loads((d / 'bong_meta.json').read_text())['camera']['pitch_deg'])
        except (OSError, ValueError, KeyError, TypeError):
            pass
        full = abs(size[0] / size[1] - 16 / 9) < 0.01
        rect = [0.0, 0.0, 1.0, 1.0] if full else list(b)      # full canvas, else the contract's bong bbox
        x0, y0, x1, y1 = bbox_of(np.maximum(alpha, ink), 8, alpha.shape)
        rect = [rect[0] + rect[2] * x0 / size[0], rect[1] + rect[3] * y0 / size[1],
                rect[2] * (x1 - x0) / size[0], rect[3] * (y1 - y0) / size[1]]
        c = (slice(y0, y1), slice(x0, x1))
        rgb, alpha, ink, nrm, water, milk, ember, thick = (v[c] for v in (dilate_rgb(rgb, alpha), alpha, ink, nrm, water, milk, ember, thick))
    else:
        # DEV PLACEHOLDER: the bong as painted in the key art, cut out with a hand-traced beaker
        # outline. Stands in until Astra's Blender passes land; never shipped as final art.
        note('bong', 'placeholder')
        key = Image.open(RAW / 'key_art_master_4k.png').convert('RGB')
        W, H = key.size
        rect = [0.60, 0.52, 0.16, 0.32]
        box = (int(rect[0] * W), int(rect[1] * H), int((rect[0] + rect[2]) * W), int((rect[1] + rect[3]) * H))
        s = 4
        crop = key.crop(box)
        cw, ch = crop.size
        poly = [(370, 136), (518, 136), (506, 560), (602, 792), (590, 846), (300, 850), (270, 792), (384, 604),
                (336, 644), (232, 524), (286, 476), (384, 556)]
        mask = Image.new('L', (cw * s, ch * s), 0)
        ImageDraw.Draw(mask).polygon([(x / 860 * cw * s, y / 968 * ch * s) for x, y in poly], fill=255)
        alpha = f32(mask.resize((cw, ch), Image.LANCZOS))
        rgb = f32(crop)
        gray = Image.fromarray((rgb.mean(-1) * 255).astype(np.uint8))
        closing = gray.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
        ink = np.clip((f32(closing) - f32(gray) - 0.14) / 0.2, 0, 1) * (rgb.max(-1) < 0.4) * alpha
        soft = blur_f(alpha, 5)
        gy, gx = np.gradient(soft)
        nx, ny = -gx * 14.0, gy * 14.0
        nn = np.sqrt(nx * nx + ny * ny + 1)
        nrm = np.stack([nx / nn, ny / nn], -1) * 0.5 + 0.5
        y, x = np.mgrid[0:ch, 0:cw].astype(np.float32)
        u, v = rect[0] + rect[2] * (x + 0.5) / cw, rect[1] + rect[3] * (y + 0.5) / ch
        body = (np.abs(u - a['bong']['base_center_uv'][0]) < 0.036) * alpha
        water = body * np.clip((v - a['bong']['waterline_v']) / 0.004, 0, 1)
        milk = body * np.clip((a['bong']['waterline_v'] - v) / 0.004, 0, 1) * (u > a['bong']['base_center_uv'][0] - 0.02)
        e = a['bong']['ember_point_uv']
        ember = np.exp(-(((u - e[0]) * 16 / 9) ** 2 + (v - e[1]) ** 2) / 0.006 ** 2)
        thick, pitch = alpha * 0.2, 0.0
    u8(np.dstack([rgb, alpha])).save(OUT / 'bong_albedo.png')
    u8(np.dstack([nrm, ink])).save(OUT / 'bong_aux.png')
    u8(np.dstack([water, milk, ember])).save(OUT / 'bong_masks.png')
    # bong_body: r glass thickness; g, b describe the chamber's cross-section at each row, so the
    # shader can draw the milk's surface as the ellipse a level ring makes under the render camera
    # (pitched down `pitch` degrees) instead of a flat line:
    #   g  0.5 + 0.5 * xn, xn = -1 at the chamber's left wall, +1 at its right wall on this row
    #   b  8 * (half-width * sin(pitch)) in texture-v units: the ring's vertical semi-axis
    h, w = milk.shape
    inside = (water + milk) > 0.5
    has = inside.any(1)
    left = np.where(has, inside.argmax(1), 0).astype(np.float32)
    right = np.where(has, w - 1 - inside[:, ::-1].argmax(1), 0).astype(np.float32)
    rows = np.nonzero(has)[0]
    if len(rows):                                   # carry the end rows outward, then smooth down the rows
        left, right = (np.interp(np.arange(h), rows, v[rows]) for v in (left, right))
        k = np.ones(9, np.float32) / 9
        left, right = (np.convolve(np.pad(v, 4, mode='edge'), k, mode='valid') for v in (left, right))
    half = np.maximum((right - left) / 2, 1.0)
    xn = np.clip((np.arange(w)[None, :] - ((left + right) / 2)[:, None]) / half[:, None], -1, 1)
    bulge = np.repeat((half * np.sin(np.radians(pitch)) / h * 8)[:, None], w, 1)
    u8(np.dstack([thick, xn * 0.5 + 0.5, np.clip(bulge, 0, 1)])).save(OUT / 'bong_body.png')
    mrows = np.nonzero((milk > 0.5).any(1))[0]
    chamber = [float(mrows.min() / h), float(mrows.max() / h)] if len(mrows) else [0.0, 1.0]
    info = dict(rect=rect, source=status['bong'], chamber=chamber, bubbles=dict(cols=4, rows=4, fps=12))
    atlas = d / 'bong_bubbles_atlas.png'
    if atlas.is_file():
        note('bong_bubbles', 'processed')
        im = Image.open(atlas).convert('RGBA')
        # bubbles are light on transparent: straight alpha survives Qt's premultiply
        im.resize((1024, 1024), Image.LANCZOS).save(OUT / 'bubbles.png')
        try:
            m = json.loads((d / 'bong_meta.json').read_text())
            flat = json.dumps(m)
            for key, pat in (('cols', r'"(?:cols|columns|grid_cols|atlas_cols)":\s*(\d+)'), ('rows', r'"(?:rows|grid_rows|atlas_rows)":\s*(\d+)'),
                             ('fps', r'"fps":\s*([\d.]+)')):
                hit = re.search(pat, flat)
                if hit:
                    info['bubbles'][key] = float(hit.group(1))
        except (OSError, ValueError):
            pass
    else:
        note('bong_bubbles', 'placeholder')
        n, g = 1024, 4
        im = Image.new('RGBA', (n * 2, n * 2), (255, 255, 255, 0))
        draw = ImageDraw.Draw(im)
        rng = np.random.default_rng(5)
        cell = n * 2 // g
        seeds = [(rng.uniform(0.15, 0.85), rng.uniform(0, 1), rng.uniform(0.03, 0.075), rng.integers(1, 3)) for _ in range(9)]
        for f in range(g * g):
            ox, oy = (f % g) * cell, (f // g) * cell
            for bx, ph, r, speed in seeds:
                yy = 1.0 - ((ph + speed * f / (g * g)) % 1.0)
                wob = 0.03 * math.sin(2 * math.pi * (ph + 2 * f / (g * g)))
                if r < yy < 1 - r:
                    cx, cy, rr = ox + (bx + wob) * cell, oy + yy * cell, r * cell
                    draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255, 230), width=max(2, int(rr * 0.22)))
                    draw.ellipse([cx - rr * 0.55, cy - rr * 0.6, cx - rr * 0.2, cy - rr * 0.25], fill=(255, 255, 255, 200))
        im.resize((n, n), Image.LANCZOS).save(OUT / 'bubbles.png')
    return info


def flows(plate_meta):
    """Optical flow idle -> pose, cropped like the magpie plates. R,G = 0.5 + d / (2 max_disp)."""
    out = {}
    d = PROC / 'motion'
    meta = {}
    try:
        meta = json.loads((d / 'flow_meta.json').read_text())
    except (OSError, ValueError):
        pass
    for pose in ('magpie_exhale', 'magpie_head_nod_down', 'magpie_rip_inhale'):
        if pose not in plate_meta:
            continue
        found = None
        if d.is_dir():
            short = pose.replace('magpie_', '')
            for p in sorted(d.glob('*.png')):
                stem = p.stem.lower()
                if short in stem and stem.find('idle') < stem.find(short) and stem.find('idle') >= 0:
                    found = p
                    break
        if found is None:
            note(f'motion/{pose}', 'placeholder')     # zero flow: the morph is a plain cross-dissolve
            continue
        note(f'motion/{pose}', 'processed')
        im = Image.open(found)
        arr = np.asarray(im, dtype=np.float32)
        arr = arr / (65535.0 if arr.max() > 255 else 255.0)
        if arr.ndim == 2:
            continue
        c = plate_meta[pose]['crop']
        h, w = arr.shape[:2]
        x0, y0 = int(c[0] * w), int(c[1] * h)
        x1, y1 = int((c[0] + c[2]) * w), int((c[1] + c[3]) * h)
        u8(np.dstack([arr[y0:y1, x0:x1, 0], arr[y0:y1, x0:x1, 1], np.full((y1 - y0, x1 - x0), 0.5)])).resize(
            (max(1, (x1 - x0) // 2), max(1, (y1 - y0) // 2)), Image.BILINEAR).save(OUT / f'{pose}_flow.png')
        hit = re.search(r'"max_disp_px":\s*([\d.]+)', json.dumps(meta))
        out[pose] = dict(max_disp_u=(float(hit.group(1)) if hit else 64.0) / w)
    u8(np.full((4, 4, 3), 0.5)).save(OUT / 'zero_flow.png')
    return out


def wildlife():
    """Hand-inked sprite strips only (CONTRACT ban list item 1): no strip, no cameo, no stand-in."""
    out = {}
    d = PROC / 'wildlife'
    meta = {}
    try:
        meta = json.loads((d / 'wildlife_meta.json').read_text())
    except (OSError, ValueError):
        pass
    for name in WILDLIFE:
        cands = [d / f'wildlife_{name}' / 'albedo_pm.png', PROC / 'plates' / f'wildlife_{name}' / 'albedo_pm.png',
                 d / f'wildlife_{name}.png', d / f'wildlife_{name}_albedo_pm.png']
        src = next((p for p in cands if p.is_file()), None)
        if src is None:
            note(f'wildlife/{name}', 'absent')
            continue
        note(f'wildlife/{name}', 'processed')
        pm = f32(Image.open(src).convert('RGBA'))
        alpha = pm[..., 3]
        rgb = np.where(alpha[..., None] > 1 / 255, pm[..., :3] / np.maximum(alpha, 1 / 255)[..., None], pm[..., :3])
        u8(np.dstack([rgb, alpha])).save(OUT / f'wildlife_{name}.png')
        m = meta.get(f'wildlife_{name}', meta.get(name, {})) if isinstance(meta, dict) else {}
        frames = int(m.get('frame_count', max(1, round(pm.shape[1] / pm.shape[0]))))
        out[name] = dict(frames=frames, fps=float(m.get('fps', 8)), aspect=pm.shape[1] / frames / pm.shape[0])
    return out


# ------------------------------------------------------------------ solar table
SOLAR_KEYS = ('sun_dir', 'sun_elevation_deg', 'sun_color_linear', 'sky_zenith_linear', 'sky_horizon_linear',
              'ambient_ground_linear', 'fog_tint_linear', 'tam_shadow_strength', 'ember_spill_gain',
              'star_visibility', 'side_monitor_tint_rgb')


def mix(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)]


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def placeholder_solar():
    """Mean-sun geometry at 33.5 S on the equinox with a hand-keyed SW WA palette (scene-linear).
    View space: the camera looks due south; +X right (west), +Y up, +Z toward the viewer (north)."""
    lat = math.radians(-33.5)
    rows = []
    for hour in range(24):
        ha = math.radians(15.0 * (hour - 12))
        el = math.asin(math.cos(lat) * math.cos(ha))                 # declination 0
        az = math.atan2(-math.sin(ha), -math.sin(lat) * math.cos(ha))  # from north, clockwise
        e = math.degrees(el)
        east, north, up = math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)
        day, low, tw = smooth(-2, 14, e), smooth(-7, 3, e) * (1 - smooth(8, 26, e)), smooth(-16, -4, e)
        dusk = hour >= 12
        warm_sun = [3.4, 1.35, 0.42] if dusk else [3.0, 1.75, 1.05]
        sun = mix([0.0, 0.0, 0.0], mix(warm_sun, [3.3, 3.05, 2.7], smooth(4, 30, e)), smooth(-3, 3, e))
        night_z, night_h = [0.006, 0.010, 0.030], [0.016, 0.022, 0.050]
        glow_h = [1.25, 0.36, 0.22] if dusk else [1.05, 0.62, 0.50]
        glow_z = [0.20, 0.10, 0.30] if dusk else [0.20, 0.22, 0.40]
        zen = mix(mix(night_z, glow_z, tw), [0.24, 0.47, 0.95], day)
        hor = mix(mix(night_h, glow_h, tw), [0.74, 0.86, 1.0], day)
        ground = mix([0.012, 0.012, 0.022], mix([0.30, 0.13, 0.08], [0.42, 0.24, 0.16], day), max(tw * 0.5, day))
        fog = mix(mix([0.012, 0.018, 0.040], [0.62, 0.40, 0.42] if dusk else [0.62, 0.60, 0.68], tw), [0.62, 0.74, 0.90], day)
        side = mix(mix([0.05, 0.07, 0.14], [0.50, 0.26, 0.20] if dusk else [0.42, 0.36, 0.40], tw), [0.55, 0.60, 0.62], day)
        rows.append(dict(hour=hour, sun_dir=[round(-east, 5), round(up, 5), round(north, 5)], sun_elevation_deg=round(e, 3),
                         sun_color_linear=sun, sky_zenith_linear=zen, sky_horizon_linear=hor,
                         ambient_ground_linear=ground, fog_tint_linear=fog,
                         tam_shadow_strength=round(1.0 - 0.72 * day, 4), ember_spill_gain=round(1.0 - 0.94 * day, 4),
                         star_visibility=round(1 - smooth(-14, -5, e), 4), side_monitor_tint_rgb=side))
    return rows


def solar():
    p = PROC / 'luts/solar_params_24h.json'
    try:
        doc = json.loads(p.read_text())
    except (OSError, ValueError):
        note('solar_params_24h', 'placeholder')
        return placeholder_solar()

    def find(node):                             # the list of 24 hourly records, wherever it sits
        if isinstance(node, list) and len(node) >= 24 and all(isinstance(r, dict) and 'sun_dir' in r for r in node):
            return node
        for v in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()):
            hit = find(v)
            if hit:
                return hit
        return None
    rows = find(doc)
    if not rows or not all(k in rows[0] for k in SOLAR_KEYS):
        print('pack-assets: solar_params_24h.json has no list of 24 records with the contract keys; '
              'using the placeholder table', file=sys.stderr)
        note('solar_params_24h', 'placeholder')
        return placeholder_solar()
    note('solar_params_24h', 'processed')

    def rgb(v):                                 # side_monitor_tint_rgb may be keyed per output
        while isinstance(v, dict):
            v = next(iter(v.values()))
        return [float(x) for x in v][:3]
    rows = sorted(rows, key=lambda r: float(r.get('hour', r.get('time_of_day', 0))))[:24] if 'hour' in rows[0] or 'time_of_day' in rows[0] else rows[:24]
    return [dict(hour=i, **{k: (rgb(r[k]) if isinstance(r[k], (list, dict)) else float(r[k])) for k in SOLAR_KEYS}) for i, r in enumerate(rows)]


def fluid():
    cal = dict(grid=[480, 270], dt_ref=1 / 120, viscosity=0.0, vorticity_eps=1.6, buoyancy_y=1.5,
               density_dissipation=0.22, velocity_dissipation=0.35, speaker_impulse_gain=1.0,
               window_drag_gain=1.0, beak_exhale_gain=1.0, jacobi_iters=20)
    try:
        doc = json.loads((PROC / 'fluid/fluid_calibration.json').read_text())
        note('fluid_calibration', 'processed')
        for k, v in doc.items():
            if k in ('grid', 'grid_size') and isinstance(v, list) and len(v) == 2:
                cal['grid'] = [int(v[0]), int(v[1])]
            elif k == 'grid_w': cal['grid'][0] = int(v)
            elif k == 'grid_h': cal['grid'][1] = int(v)
            elif k in cal and isinstance(v, (int, float)):
                cal[k] = v
        cal['source'] = 'processed'
    except (OSError, ValueError):
        note('fluid_calibration', 'placeholder')
        cal['source'] = 'placeholder'
    cal['jacobi_iters'] = int(min(40, max(8, cal['jacobi_iters'])))
    return cal


def signature():
    h = hashlib.sha256()
    paths = [Path(__file__), ROOT / 'CONTRACT.md'] + sorted(p for p in RAW.rglob('*.png')) + \
        sorted(p for p in PROC.rglob('*') if p.is_file() and p.suffix in ('.png', '.json'))
    for p in paths:
        st = p.stat()
        h.update(f'{p}:{st.st_mtime_ns}:{st.st_size}\n'.encode())
    return h.hexdigest()


def main():
    stamp = OUT / 'stamp.json'
    sig = signature()
    if '--force' not in sys.argv:
        try:
            old = json.loads(stamp.read_text())
            if old['signature'] == sig and (OUT / 'meta.js').is_file():
                if '--status' in sys.argv:
                    print(json.dumps(old['status'], indent=1))
                return
        except (OSError, ValueError, KeyError):
            pass
    OUT.mkdir(parents=True, exist_ok=True)
    a = anchors()
    meta = dict(anchors=a, plates=plates())
    tams(); paper(); curl(); speakers(a)
    meta['gobo'] = gobo()
    meta['bong'] = bong(a)
    meta['flows'] = flows(meta['plates'])
    meta['wildlife'] = wildlife()
    meta['solar'] = solar()
    meta['skyLut'] = sky_lut(meta['solar'])
    meta['fluid'] = fluid()
    meta['sources'] = status
    text = json.dumps(meta, separators=(',', ':'), default=lambda o: o.item())
    (OUT / 'meta.json').write_text(text)
    (OUT / 'meta.js').write_text('.pragma library\nvar meta = ' + text + '\n')
    stamp.write_text(json.dumps(dict(signature=sig, status=status)))
    n = sum(1 for v in status.values() if v == 'placeholder')
    print(f'pack-assets: {sum(1 for v in status.values() if v == "processed")} processed, {n} dev placeholders, '
          f'{sum(1 for v in status.values() if v == "absent")} absent -> {OUT}', file=sys.stderr)
    if '--status' in sys.argv:
        print(json.dumps(status, indent=1))


if __name__ == '__main__':
    main()
