#!/usr/bin/python3
"""Driver behind tools/snap-stage.sh: loads snap.qml in an offscreen Qt Quick window on the GPU."""
import argparse, json, os, re, struct, sys, time
from pathlib import Path

STATES = {      # CONTRACT.md 5.3.5: timeOfDay, t, fft profile
    'dawn': (6.15, 12.0, 'silent'), 'noon': (12.50, 45.0, 'silent'), 'golden_hour': (18.35, 88.0, 'gentle'),
    'night': (22.75, 140.0, 'silent'), 'mid_rip': (21.50, 203.4, 'silent'), 'high_bass': (19.20, 260.0, 'bass'),
}
PROFILES = {'silent': [0.0] * 16, 'gentle': [0.25] * 16, 'bass': [0.95] * 3 + [0.0] * 3 + [0.60] * 10}

p = argparse.ArgumentParser(prog='snap-stage.sh', description='Render one deterministic frame of the jarrah-haze wallpaper to PNG.')
p.add_argument('--state', choices=sorted(STATES), help='a canonical QA state (sets --tod, --t and --fft)')
p.add_argument('--tod', type=float, help='local solar hour, 0..24')
p.add_argument('--t', type=float, help='monotonic seconds')
p.add_argument('--fft', default=None, help='silent | gentle | bass, one number 0..1, or 16 comma-separated bands')
p.add_argument('--out', required=True, help='PNG to write')
p.add_argument('--prestep', type=int, default=600, help='fluid ticks (1/60 s) simulated before the frame, through the cues leading up to --t')
p.add_argument('--no-bong', action='store_true', help='leave the bong pass out (the reference frame for the quad-seam check)')
p.add_argument('--windows', default='[]', help='JSON list of DP-1 window rects {x, y, w, h, vx, vy} (uv), solid obstacles for the smoke')
p.add_argument('--size', default='3840x2160', help='WxH (default, and the only size asserted native: 3840x2160)')
p.add_argument('--side', action='store_true', help='render Side.qml (a side monitor) instead of the hero')
p.add_argument('--hero-direction', type=float, default=1, help='--side: +1 hero display to the right, -1 to the left')
p.add_argument('--debug', choices=('density', 'divergence'), help="write the solver's state at grid size instead of the picture")
p.add_argument('--bench', action='store_true', help='draw the full 4K pipeline on every prestep tick (time two --prestep counts and subtract)')
p.add_argument('--timeout', type=float, default=60, help='seconds before giving up')
p.add_argument('--ui', required=True, help=argparse.SUPPRESS)
a = p.parse_args()
if a.state:
    tod, t, prof = STATES[a.state]
    a.tod = tod if a.tod is None else a.tod
    a.t = t if a.t is None else a.t
    a.fft = prof if a.fft is None else a.fft
if a.tod is None or a.t is None:
    p.error('give --state, or both --tod and --t')
fft = a.fft or 'silent'
try:
    bands = PROFILES[fft] if fft in PROFILES else [float(v) for v in fft.split(',')]
    bands = bands * 16 if len(bands) == 1 else bands
    assert len(bands) == 16 and all(0 <= v <= 1 for v in bands)
    w, h = map(int, a.size.lower().split('x'))
    windows = json.loads(a.windows)
    windows = [dict(x=float(r['x']), y=float(r['y']), w=float(r['w']), h=float(r['h']), vx=float(r.get('vx', 0)), vy=float(r.get('vy', 0))) for r in windows]
except (ValueError, AssertionError, KeyError, TypeError):
    p.error('--fft is a profile, one number or 16 bands in 0..1; --size is WxH; --windows is a JSON list of rects')

started = time.monotonic()
os.environ.update(QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='rhi', QSG_RHI_BACKEND='opengl',
                  QML_DISABLE_DISK_CACHE='1', QSG_RENDER_LOOP='basic', QT_SCALE_FACTOR='1',
                  QT_QPA_UPDATE_IDLE_TIME='0',      # frames as fast as they render, not 60 a second
                  QT_LOGGING_RULES='qt.qpa.*=false')
os.environ.pop('QT_SCREEN_SCALE_FACTORS', None)
from PyQt6.QtCore import QUrl, QCoreApplication, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication, QSurfaceFormat
from PyQt6.QtQml import QQmlApplicationEngine

lines = []


def on_message(kind, context, message):
    lines.append(message)
    if not message.startswith('SNAP_'):
        print(message, file=sys.stderr)


qInstallMessageHandler(on_message)
QCoreApplication.setApplicationName('jarrah-haze-snap')
fmt = QSurfaceFormat()            # the default 2.0 context has no float render targets
fmt.setVersion(4, 5)
fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
QSurfaceFormat.setDefaultFormat(fmt)
app = QGuiApplication(sys.argv[:1])
engine = QQmlApplicationEngine()
ctx = engine.rootContext()
out = Path(a.out).resolve()
out.parent.mkdir(parents=True, exist_ok=True)
out.unlink(missing_ok=True)
meta = json.loads((Path(a.ui) / 'ui/build/meta.json').read_text())
if a.debug:
    w, h = meta['fluid']['grid']
for k, v in dict(snapTod=a.tod, snapT=a.t, snapFft=bands, snapPrestep=max(0, a.prestep), snapOut=str(out), snapWidth=w,
                 snapHeight=h, snapSide=a.side, snapHeroDirection=a.hero_direction, snapBench=a.bench, snapDebug=a.debug or '',
                 snapWindows=windows, snapBong=not a.no_bong, snapTimeout=int(a.timeout * 1000)).items():
    ctx.setContextProperty(k, v)
engine.load(QUrl.fromLocalFile(str(Path(a.ui) / 'snap.qml')))
if not engine.rootObjects():
    sys.exit(2)
code = app.exec()
if code:
    sys.exit(code)
if not out.is_file():
    sys.exit('snap-stage: no image was written')


def found(tag):
    return next((l[len(tag) + 1:] for l in lines if l.startswith(tag + ' ')), None)


bad = [l for l in lines if not l.startswith('SNAP_') and re.search(r'shader|qsb|Failed|failed|Error|error|Cannot|not found|undefined|Unable|TypeError|ReferenceError|matching property|Binding loop', l)]
if bad:
    sys.exit(f'snap-stage: FAIL: {len(bad)} shader / QML diagnostics (above)')
with open(out, 'rb') as f:
    image = '%dx%d' % struct.unpack('>II', f.read(24)[16:24])      # the PNG's IHDR
buffer = found('SNAP_BUFFER')
want = f'{w}x{h}'
if image != want or (not a.side and not a.debug and buffer != want):
    sys.exit(f'snap-stage: FAIL: render buffer is {buffer}, image is {image}, wanted {want}')
native = ' (native 3840x2160)' if want == '3840x2160' else ''
print(f'snap-stage: {a.state or "custom"}: {image}{native}, fluid {found("SNAP_TICKS")} ticks, {time.monotonic() - started:.1f} s -> {out}')
print(f'snap-stage: cue {found("SNAP_CUE")}')
