#!/usr/bin/python3
"""bong-compare.py — docs/qa/bong_runtime_compare.png (order FABLE-002).

Three panels of the same canvas region around the bong (the contract's bong bbox plus a margin
wide enough to hold the ember halo and the quad it is drawn in), each at 400 % of native 4K:
  1  assets/raw/key_art_master_4k.png   the reference painting (resampled up to the 4K grid first)
  2  qa_out/stage/noon.png              runtime, daylight
  3  qa_out/stage/mid_rip.png           runtime, ember lit, milk in the chamber
The runtime panels are enlarged with nearest-neighbour, so every pixel is the captured pixel.
Run tools/snap-stage.sh first.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BOX = (0.602, 0.490, 0.752, 0.830)          # u0, v0, u1, v1: bbox_uvwh [0.642, 0.562, 0.072, 0.244] plus margin
W, H, ZOOM, BAR = 3840, 2160, 4, 96
crop = (round(BOX[0] * W), round(BOX[1] * H), round(BOX[2] * W), round(BOX[3] * H))
panels = []
key = Image.open(ROOT / 'assets/raw/key_art_master_4k.png').convert('RGB')
panels.append((f'key_art_master_4k.png ({key.width}x{key.height}, resampled)', key.resize((W, H), Image.LANCZOS).crop(crop)))
for state in ('noon', 'mid_rip'):
    p = ROOT / 'qa_out/stage' / f'{state}.png'
    if not p.is_file():
        sys.exit(f'bong-compare: {p} missing: run tools/snap-stage.sh first')
    im = Image.open(p).convert('RGB')
    if im.size != (W, H):
        sys.exit(f'bong-compare: {p} is {im.size}, not {W}x{H}')
    panels.append((f'runtime {state}.png (3840x2160 capture)', im.crop(crop)))
pw, ph = (crop[2] - crop[0]) * ZOOM, (crop[3] - crop[1]) * ZOOM
gap = 24
sheet = Image.new('RGB', (pw * 3 + gap * 2, ph + BAR), (18, 18, 20))
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=44)
for i, (label, im) in enumerate(panels):
    x = i * (pw + gap)
    sheet.paste(im.resize((pw, ph), Image.NEAREST), (x, BAR))
    draw.text((x + 20, 22), f'{label}  |  400 %', fill=(235, 235, 235), font=font)
out = ROOT / 'docs/qa/bong_runtime_compare.png'
out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(out, optimize=True)
print(f'bong-compare: {sheet.width}x{sheet.height} -> {out}')
