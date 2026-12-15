#!/usr/bin/python3
"""kwin/test_bridge.py — the KWin NDJSON bridge against CONTRACT.md 5.3.2, without KWin.

1. Schema: the example payload printed in CONTRACT.md 5.3.2 is taken as the schema. A frame
   from the relay must have exactly its keys, at every level, with values of the same JSON
   type (the relay's normalise() and the bridge script's own JSON.stringify literal are both
   checked: the script's key list is read out of main.js).
2. Rules: more than 16 windows are cut to 16 in the order given; minimised windows never go
   out; rects are clamped to [0, 1]; velocities to [-4, 4]; garbage is dropped.
3. Wire: the relay is started with --mock --no-dbus in a private XDG_RUNTIME_DIR and the socket
   is read: newline-delimited utf-8 JSON, a frame on connect, about 60 a second while a window
   moves, every line passing check 1.
"""
import importlib.machinery, importlib.util, json, os, re, socket, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
loader = importlib.machinery.SourceFileLoader('relay', str(HERE / 'jarrah-haze-kwin-relay'))
relay = importlib.util.module_from_spec(importlib.util.spec_from_loader('relay', loader))
loader.exec_module(relay)

contract = (ROOT / 'CONTRACT.md').read_text()
section = contract[contract.index('#### 5.3.2'):contract.index('#### 5.3.3')]
EXAMPLE = json.loads(re.search(r'```json\n(.*?)```', section, re.S).group(1))


def kind(v):
    return 'number' if isinstance(v, (int, float)) and not isinstance(v, bool) else type(v).__name__


def same_shape(got, want, where='frame'):
    assert kind(got) == kind(want), f'{where}: {kind(got)}, contract has {kind(want)}'
    if isinstance(want, dict):
        assert list(got) == list(want), f'{where}: keys {list(got)}, contract has {list(want)}'
        for k in want:
            same_shape(got[k], want[k], f'{where}.{k}')
    elif isinstance(want, list) and want:
        for i, item in enumerate(got):
            same_shape(item, want[0], f'{where}[{i}]')


def window(i, **over):
    w = dict(id=f'w{i}', x=0.1, y=0.1, w=0.3, h=0.3, vx=0.0, vy=0.0, active=i == 0, minimized=False, fullscreen=False, titlebar_h=0.016)
    w.update(over)
    return w


# 1. schema
frame = relay.normalise(json.dumps(EXAMPLE))
same_shape(frame, EXAMPLE)
assert frame == EXAMPLE, 'the contract example does not survive the relay unchanged'
script = (HERE / 'jarrah-haze-bridge/contents/code/main.js').read_text()
top = re.search(r'JSON\.stringify\(\{\s*(.*?)\}\)\);', script, re.S).group(1)
assert re.findall(r'(\w+):', top) == list(EXAMPLE), 'bridge script: top-level keys differ from the contract'
win = re.search(r'windows\.push\(\{(.*?)\}\);', script, re.S).group(1)
assert re.findall(r'^\s*(\w+):|,\s*(\w+):', win, re.M) and [a or b for a, b in re.findall(r'(?:^|\n)\s*(\w+):|,\s(\w+):', win)] == list(EXAMPLE['windows'][0]), \
    'bridge script: window keys differ from the contract'
print('schema: relay output and bridge script match CONTRACT.md 5.3.2 key for key')

# 2. rules
many = relay.normalise(json.dumps(dict(ts_ms=1, output='DP-1', logical_size=[3840, 2160], windows=[window(i) for i in range(30)])))
assert [w['id'] for w in many['windows']] == [f'w{i}' for i in range(16)]
mixed = relay.normalise(json.dumps(dict(ts_ms=1, output='DP-1', logical_size=[3840, 2160],
                                        windows=[window(0, minimized=True), window(1, x=-0.2, w=1.7, vx=9, vy=-9)])))
assert [w['id'] for w in mixed['windows']] == ['w1']
w = mixed['windows'][0]
assert (w['x'], w['w'], w['vx'], w['vy']) == (0.0, 1.0, 4.0, -4.0), w
assert relay.normalise('not json') is None and relay.normalise('{"windows": [{"id": 1}]}') is None
print('rules: 16-window cap, minimised dropped, rect and velocity clamps, malformed frames dropped')

# 3. wire
with tempfile.TemporaryDirectory() as run:
    proc = subprocess.Popen([sys.executable, str(HERE / 'jarrah-haze-kwin-relay'), '--mock', '--no-dbus'],
                            env=dict(os.environ, XDG_RUNTIME_DIR=run))
    try:
        path = Path(run) / 'jarrah-haze-kwin.sock'
        for _ in range(60):
            if path.exists():
                break
            time.sleep(0.05)
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(str(path))
        s.settimeout(2)
        buf, t0 = b'', time.monotonic()
        while time.monotonic() - t0 < 1.0:
            buf += s.recv(65536)
        s.close()
    finally:
        proc.terminate()
        proc.wait(3)
lines = buf.decode('utf-8').split('\n')[:-1]
assert len(lines) > 40, f'only {len(lines)} frames in a second'
for line in lines:
    f = json.loads(line)
    same_shape(f, EXAMPLE)
    for w in f['windows']:
        assert 0 <= w['x'] <= 1 and 0 <= w['y'] <= 1 and w['x'] + w['w'] <= 1.0001 and abs(w['vx']) <= 4
print(f'wire: {len(lines)} NDJSON frames in 1.0 s on jarrah-haze-kwin.sock, all schema-exact')
print('kwin bridge: PASS')
