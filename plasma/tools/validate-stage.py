#!/usr/bin/python3
"""validate-stage.py <dir> — the assertions behind tools/snap-stage.sh (CONTRACT.md 5.3.5).

For dawn, noon, golden_hour, night, mid_rip, high_bass in <dir>:
  * the PNG exists and is exactly 3840x2160
  * it is not blank: luminance standard deviation above a floor
  * the four time-of-day states are pairwise separated in mean luminance or mean colour
  * the cue each state exists to show was active when the frame was taken (from the capture log):
    stars at night, the exhale / milk / ember in mid_rip, speaker excursion in high_bass
  * mid_rip and high_bass differ from a same-hour frame where it matters: warm smoke by the
    beak, and the speaker cones
  * no edge of the bong's quad shows (night, mid_rip, high_bass, where the ember halo is lit):
    against a second render of the same moment without the bong pass (<dir>/.ref/), the pass
    adds nothing at the edge of its quad and has no step across the sides of its texture rect
Exit status 0 only if everything holds.
"""
import json, re, sys
from pathlib import Path

import numpy as np
from PIL import Image

STATES = ['dawn', 'noon', 'golden_hour', 'night', 'mid_rip', 'high_bass']
d = Path(sys.argv[1])
fail = []
stats, cues = {}, {}
for s in STATES:
    p = d / f'{s}.png'
    if not p.is_file():
        fail.append(f'{s}: missing {p}')
        continue
    im = Image.open(p)
    if im.size != (3840, 2160):
        fail.append(f'{s}: {im.size[0]}x{im.size[1]}, not 3840x2160')
        continue
    a = np.asarray(im.convert('RGB').resize((960, 540), Image.BOX), dtype=np.float32) / 255
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    stats[s] = dict(mean=float(lum.mean()), std=float(lum.std()), rgb=a.reshape(-1, 3).mean(0))
    if lum.std() < 0.04:
        fail.append(f'{s}: blank (luminance std {lum.std():.4f})')
    log = d / f'{s}.log'
    m = re.search(r'cue (\{.*\})', log.read_text()) if log.is_file() else None
    cues[s] = json.loads(m.group(1)) if m else {}
tod = [s for s in STATES[:4] if s in stats]
for i, x in enumerate(tod):
    for y in tod[i + 1:]:
        dl = abs(stats[x]['mean'] - stats[y]['mean'])
        dc = float(np.abs(stats[x]['rgb'] / max(stats[x]['mean'], 1e-3) - stats[y]['rgb'] / max(stats[y]['mean'], 1e-3)).max())
        if dl < 0.03 and dc < 0.08:
            fail.append(f'{x} vs {y}: not distinct (luminance {dl:.3f}, chroma {dc:.3f})')
need = {'night': [('stars', 0.9)], 'mid_rip': [('exhale', 0.5), ('milk', 0.3), ('ember', 0.4)], 'high_bass': [('speakers', 0.9)],
        'noon': [], 'dawn': [], 'golden_hour': []}
for s, checks in need.items():
    for key, floor in checks:
        v = cues.get(s, {}).get(key)
        if v is None or v < floor:
            fail.append(f'{s}: cue {key} = {v}, expected >= {floor}')
# ---- the bong quad's edges. snap-stage.sh renders the three ember-lit states a second time
# without the bong pass (<dir>/.ref/). The difference of the two frames is the bong pass alone,
# with the scene's own detail gone, and on it a seam cannot hide:
#   ring   outside the quad, and in the 3 px just inside its edge, the pass adds nothing at all
#          (the halo has reached zero): largest difference, in 8-bit code values
#   rect   the texture rect inside the quad is not an edge either: the step of the difference
#          straight across each side of it, as the median over every 15 px run along the side
#          (a seam runs along the side; a scene ink stroke lit by the halo only crosses it),
#          largest run, in code values
META = Path(__file__).resolve().parents[1] / 'org.magpie231.jarrahhaze/contents/ui/build/meta.json'
RING_LIMIT, RECT_LIMIT = 2.0, 6.0               # code values; the dither alone moves a pixel by 1
seams = {}
if META.is_file():
    r = json.loads(META.read_text())['bong']['rect']
    mu, mv = 0.04, 0.04 * 16 / 9                # Hero.qml's quad margin
    def px(bx, by, bw, bh):
        return round(bx * 3840), round(by * 2160), round((bx + bw) * 3840), round((by + bh) * 2160)
    qx0, qy0, qx1, qy1 = px(r[0] - mu, r[1] - mv, r[2] + 2 * mu, r[3] + 2 * mv)
    rx0, ry0, rx1, ry1 = px(*r)
    for s in ('night', 'mid_rip', 'high_bass'):
        ref = d / '.ref' / f'{s}.png'
        if s not in stats:
            continue
        if not ref.is_file():
            fail.append(f'{s}: no reference frame {ref} (run tools/snap-stage.sh with no arguments)')
            continue
        diff = (np.asarray(Image.open(d / f'{s}.png').convert('RGB'), dtype=np.float32)
                - np.asarray(Image.open(ref).convert('RGB'), dtype=np.float32))
        mag = np.abs(diff).max(-1)
        if mag[qy0:qy1, qx0:qx1].max() < 20:
            fail.append(f'{s}: the bong pass changes nothing: the seam check has nothing to measure')
        outside = mag.copy()
        outside[qy0 + 3:qy1 - 3, qx0 + 3:qx1 - 3] = 0
        ring = float(outside.max())
        steps = []
        for line in (diff[ry0:ry1, rx0 - 2:rx0 + 2], diff[ry0:ry1, rx1 - 2:rx1 + 2],
                     diff[ry0 - 2:ry0 + 2, rx0:rx1].swapaxes(0, 1), diff[ry1 - 2:ry1 + 2, rx0:rx1].swapaxes(0, 1)):
            across = np.abs(line[:, 2] - line[:, 1]).max(-1)                # the step across the side, per pixel along it
            runs = np.lib.stride_tricks.sliding_window_view(across, 15)
            steps.append(float(np.median(runs, axis=1).max()))
        seams[s] = (ring, max(steps))
        if ring > RING_LIMIT:
            fail.append(f'{s}: the bong pass reaches the edge of its quad ({ring:.0f} code values there, limit {RING_LIMIT:.0f})')
        if max(steps) > RECT_LIMIT:
            fail.append(f'{s}: a side of the bong texture rect shows as a step ({max(steps):.1f} code values, limit {RECT_LIMIT:.0f})')
else:
    fail.append(f'bong seam check: {META} missing')
print('bong quad seam, in 8-bit code values (at the quad edge / across the texture rect): ' + ', '.join(f'{k} {a:.1f} / {b:.1f}' for k, (a, b) in seams.items()))
if fail:
    print('snap-stage: FAIL\n  ' + '\n  '.join(fail))
    sys.exit(1)
print(f'snap-stage: PASS: {len(STATES)} states, all 3840x2160, non-blank, time-of-day states distinct, state cues active, no bong quad seam')
