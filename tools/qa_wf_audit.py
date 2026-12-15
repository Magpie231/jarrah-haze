"""Audit a lossless DP-1 capture against a static baseline and Audacious bass events."""

import argparse
import json
import signal
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np

FPS = 120


def rectangle(spec):
    x, y, w, h = map(int, spec.split(","))
    if min(x, y) < 0 or min(w, h) <= 0:
        raise ValueError("ROI must be x,y,width,height")
    return np.s_[y : y + h, x : x + w]


def record(path, seconds):
    if path.exists() or seconds <= 0:
        raise ValueError("Choose a fresh capture path and positive recording duration")
    cmd = [
        "wf-recorder",
        "-o",
        "DP-1",
        "-D",
        "-r",
        "120",
        "-c",
        "ffv1",
        "-x",
        "bgr0",
        "-f",
        str(path),
    ]
    with subprocess.Popen(cmd) as proc:
        try:
            proc.wait(timeout=seconds)
            raise RuntimeError("Recorder exited before the requested duration")
        except subprocess.TimeoutExpired:
            proc.send_signal(signal.SIGINT)
            if proc.wait() not in (0, -signal.SIGINT):
                raise RuntimeError("Recorder failed")


def measure(frames, reference, text, cones, beats, threshold):
    if not beats or not np.isfinite(beats).all() or min(beats) < 0 or threshold <= 0:
        raise ValueError(
            "Supply non-negative capture-relative bass onset times in milliseconds"
        )
    for roi in [text, *cones]:
        if roi[0].stop > reference.shape[0] or roi[1].stop > reference.shape[1]:
            raise ValueError("ROI outside image")
    maximum = 0
    signals = []
    for frame in frames:
        if frame.shape != reference.shape:
            raise ValueError("Reference and capture differ in size")
        maximum = max(maximum, int(cv.absdiff(reference[text], frame[text]).max()))
        signals.append(
            [float(cv.absdiff(reference[c], frame[c]).mean()) for c in cones]
        )
    if not signals:
        raise ValueError("Empty recording")
    lags = []
    for trace in np.array(signals).T:
        active = trace >= threshold
        onsets = np.flatnonzero(active & ~np.r_[False, active[:-1]]) * 1000 / FPS
        delays = []
        for beat in sorted(beats):
            valid = onsets[onsets >= beat - 1e-6]
            if not len(valid):
                raise ValueError("Missing speaker response")
            delays.append(round(float(valid[0] - beat), 4))
            onsets = valid[1:]
        lags.append(delays)
    longest = max(map(max, lags))
    return {
        "frames": len(signals),
        "max_abs_diff": maximum,
        "lag_ms": lags,
        "max_lag_ms": longest,
        "passed": maximum == 0 and longest <= 25,
    }


def self_test():
    ref = np.zeros((24, 32, 3), np.uint8)

    def trial(lag, delta):
        frames = np.zeros((12, *ref.shape), np.uint8)
        frames[1, 4, 5] = delta
        frames[3 + lag :, 12:20] = 40
        return measure(
            frames,
            ref,
            rectangle("0,0,16,8"),
            [rectangle("4,12,8,8"), rectangle("20,12,8,8")],
            [25],
            3,
        )

    passed = trial(3, 0)
    if (
        not passed["passed"]
        or passed["max_lag_ms"] != 25
        or trial(4, 0)["passed"]
        or trial(2, 1)["passed"]
    ):
        raise RuntimeError("Audit regression")
    print(
        "Self-test passed: accepted 25 ms, rejected 33.33 ms and one altered text pixel"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--capture", type=Path, help="lossless 3840x2160 120 fps recording"
    )
    parser.add_argument(
        "--record",
        type=float,
        metavar="SECONDS",
        help="record DP-1 into a new --capture file",
    )
    parser.add_argument(
        "--reference",
        help="matching static full-frame PNG with wisps off and cones idle",
    )
    parser.add_argument(
        "--text-roi",
        type=rectangle,
        help="safe interior x,y,width,height, without cursor",
    )
    parser.add_argument(
        "--cone-roi",
        type=rectangle,
        action="append",
        help="repeat for both speakers, defaults to locked positions",
    )
    parser.add_argument(
        "--beats",
        type=Path,
        help="JSON list of synchronized Audacious bass onsets (ms from first frame)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=3,
        help="mean cone pixel change in 8-bit code values",
    )
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not all([args.capture, args.reference, args.text_roi, args.beats]):
        parser.error("--capture, --reference, --text-roi and --beats required")
    reference = cv.imread(args.reference)
    if reference is None or reference.shape[:2] != (2160, 3840):
        parser.error("Expected 4K reference")
    if args.record is not None:
        record(args.capture, args.record)
    cap = cv.VideoCapture(str(args.capture))
    if not cap.isOpened() or abs(cap.get(cv.CAP_PROP_FPS) - FPS) > 0.01:
        parser.error("Expected 120 fps capture")
    cones = args.cone_roi or [
        rectangle("1060,1336,200,200"),
        rectangle("2842,1231,180,180"),
    ]

    def frames():
        while True:
            ok, img = cap.read()
            if not ok:
                break
            yield img

    result = measure(
        frames(),
        reference,
        args.text_roi,
        cones,
        json.loads(args.beats.read_text()),
        args.threshold,
    )
    cap.release()
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
