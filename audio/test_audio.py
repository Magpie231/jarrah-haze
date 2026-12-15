#!/usr/bin/python3
"""audio/test_audio.py — the FFT daemon against CONTRACT.md 5.3.4, without Audacious.

1. Gate: out of a pw-dump listing with a browser, a game, a notification stream and an
   Audacious stream, only Audacious's node is selected; with no Audacious stream, nothing is;
   a sink, a monitor or a node merely NAMED like audacious (another app's node.name) is not.
2. Decay: bands driven to full scale, then playback stops: every band, sub_bass, nod_env and
   high_sparkle are falling at once, exactly 0.0 at 250 ms and exactly 0.0 from then on.
3. Bands: bands 0-2 span 20-120 Hz; a 50 Hz tone lands in them and nowhere above; a 6 kHz tone
   lands in bands 6-15 and not in the bass.
4. Wire: the daemon is run with --synthetic-beat --no-dbus in a private XDG_RUNTIME_DIR: NDJSON
   at about 120 frames a second, every frame with exactly the keys and types of the contract's
   example, 16 bands in 0..1, and the kick visible in sub_bass.
"""
import importlib.machinery, importlib.util, json, os, re, socket, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
loader = importlib.machinery.SourceFileLoader('daemon', str(HERE / 'jarrah-haze-audio'))
d = importlib.util.module_from_spec(importlib.util.spec_from_loader('daemon', loader))
loader.exec_module(d)

contract = (ROOT / 'CONTRACT.md').read_text()
section = contract[contract.index('#### 5.3.4'):contract.index('#### 5.3.5')]
EXAMPLE = json.loads(re.search(r'```json\n(.*?)```', section, re.S).group(1))


def node(serial, cls, binary, name, node_name=''):
    return dict(id=serial, info=dict(props={'media.class': cls, 'application.process.binary': binary,
                                            'application.name': name, 'node.name': node_name, 'object.serial': serial}))


# 1. gate
others = [node(40, 'Stream/Output/Audio', 'firefox-esr', 'Firefox'), node(41, 'Stream/Output/Audio', 'wine64-preloader', 'game.exe'),
          node(42, 'Stream/Output/Audio', 'plasmashell', 'Plasma notifications', 'audacious-lookalike'),
          node(43, 'Audio/Sink', '', '', 'alsa_output.usb'), node(44, 'Stream/Input/Audio', 'audacious', 'Audacious')]
assert d.audacious_node(others) is None
assert d.audacious_node(others + [node(77, 'Stream/Output/Audio', 'audacious', 'Audacious')]) == 77
assert d.audacious_node([node(78, 'Stream/Output/Audio', 'audacious', 'audacious')] + others) == 78
print('gate: only the Stream/Output/Audio node of the audacious binary is ever captured')

# 2. decay
env, dt = d.Envelope(), 1 / d.RATE_HZ
for _ in range(240):
    env.step(True, np.ones(d.N_BANDS), dt)
full = env.frame(True)
assert min(full['bands']) > 0.95 and full['nod_env'] > 0.9
steps = int(round(d.DECAY_S / dt))
prev = full
for i in range(steps):
    f = env.step(False, np.ones(d.N_BANDS), dt)        # the raw input is ignored once not playing
    assert f['playing'] is False and max(f['bands']) < max(prev['bands']) + 1e-9
    prev = f
assert f['bands'] == [0.0] * 16 and f['sub_bass'] == 0.0 and f['nod_env'] == 0.0 and f['high_sparkle'] == 0.0, f
for _ in range(60):
    f = env.step(False, np.ones(d.N_BANDS), dt)
assert f['bands'] == [0.0] * 16 and f['nod_env'] == 0.0
print(f'decay: full scale to exactly 0.0 in {steps} frames ({steps * dt * 1000:.0f} ms), and 0.0 thereafter')

# 3. bands
assert abs(d.EDGES[0] - 20) < 1e-6 and abs(d.EDGES[3] - 120) < 1e-6 and len(d.EDGES) == 17
t = np.arange(d.N_FFT) / d.SR
sp = d.Spectrum(); sp.feed(np.sin(2 * np.pi * 50 * t) * 0.5)
assert sp.raw[0:3].max() > 0.9 and sp.raw[4:].max() < 0.05, sp.raw
sp = d.Spectrum(); sp.feed(np.sin(2 * np.pi * 6000 * t) * 0.5)
assert sp.raw[6:16].max() > 0.9 and sp.raw[0:3].max() < 0.01, sp.raw
print('bands: 0-2 are 20-120 Hz; 50 Hz stays in them, 6 kHz stays in 6-15')

# 4. wire
with tempfile.TemporaryDirectory() as run:
    proc = subprocess.Popen([sys.executable, str(HERE / 'jarrah-haze-audio'), '--synthetic-beat', '--no-dbus'],
                            env=dict(os.environ, XDG_RUNTIME_DIR=run))
    try:
        path = Path(run) / 'jarrah-haze-audio.sock'
        for _ in range(60):
            if path.exists():
                break
            time.sleep(0.05)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(str(path))
        s.settimeout(2)
        buf, t0 = b'', time.monotonic()
        while time.monotonic() - t0 < 1.5:
            buf += s.recv(65536)
        s.close()
    finally:
        proc.terminate()
        proc.wait(3)
frames = [json.loads(l) for l in buf.decode('utf-8').split('\n')[:-1]]
rate = len(frames) / 1.5
assert 100 < rate < 135, f'{rate:.0f} frames / s'
for f in frames:
    assert list(f) == list(EXAMPLE), list(f)
    assert isinstance(f['playing'], bool) and len(f['bands']) == 16 and all(0 <= b <= 1 for b in f['bands'])
    assert all(isinstance(f[k], (int, float)) and 0 <= f[k] <= 1 for k in ('sub_bass', 'nod_env', 'high_sparkle'))
sub = [f['sub_bass'] for f in frames]
assert max(sub) > 0.6 and min(sub) < 0.3, (max(sub), min(sub))
print(f'wire: {rate:.0f} NDJSON frames / s on jarrah-haze-audio.sock, schema-exact, kick swings sub_bass {min(sub):.2f}..{max(sub):.2f}')
print('audio daemon: PASS')
