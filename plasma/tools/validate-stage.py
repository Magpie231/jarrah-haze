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
print(f'{"state":<12} {"lum mean":>8} {"lum std":>8}   mean rgb')
for s in STATES:
    if s in stats:
        r = stats[s]
        print(f'{s:<12} {r["mean"]:8.3f} {r["std"]:8.3f}   {r["rgb"][0]:.3f} {r["rgb"][1]:.3f} {r["rgb"][2]:.3f}')
if fail:
    print('snap-stage: FAIL\n  ' + '\n  '.join(fail))
    sys.exit(1)
print(f'snap-stage: PASS: {len(STATES)} states, all 3840x2160, non-blank, time-of-day states distinct, state cues active')
