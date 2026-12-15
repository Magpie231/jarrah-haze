#!/bin/bash
# tools/snap-stage.sh — headless golden-state captures (CONTRACT.md 5.3.5).
#
#   snap-stage.sh                      render and validate all 6 canonical states into qa_out/stage/
#   snap-stage.sh --state night        one canonical state            (--out defaults to qa_out/stage/<state>.png)
#   snap-stage.sh --tod 21.5 --t 203.4 --fft bass --out x.png         any moment: CUES(timeOfDay, t, fft)
#   further options: --prestep N  --windows JSON  --side  --hero-direction D  --size WxH
#                    --debug density|divergence  --bench  --no-bong  --dev-placeholders
#
# It runs the wallpaper's own QML, the same qsb shaders and the same CUES() function offscreen on
# the GPU: no Plasma, no daemons. Same arguments, same PNG. Each capture fails unless the render
# buffer and the PNG are exactly the requested size (3840x2160 by default) and no shader or QML
# diagnostic was printed. With no arguments it then asserts, for all six states: file present,
# exactly 3840x2160, non-blank variance, the four time-of-day states separated in luminance and
# colour, the state-specific cues active (rip, bass), and no edge of the bong's quad visible.
#
# Astra's processed assets are bound automatically wherever they exist; everything else is a dev
# placeholder (plasma/tools/pack-assets.py). --dev-placeholders is accepted and is the default
# behaviour: it only prints the binding table.
set -euo pipefail
root=$(cd "$(dirname "$(realpath "$0")")/.." && pwd)
tools=$root/plasma/tools
status=0 args=() table=0
for a in "$@"; do
    if [ "$a" = --dev-placeholders ]; then table=1; else args+=("$a"); fi
done
"$root/shaders/build.sh" >&2
python3 "$tools/pack-assets.py" >&2
(( table )) && python3 "$tools/pack-assets.py" --status >&2
# a scratch directory where snap.qml sits beside the wallpaper's ui/
work=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/jarrah-haze-snap.XXXXXX"); trap 'rm -rf "$work"' EXIT
ln -s "$root/plasma/org.magpie231.jarrahhaze/contents/ui" "$work/ui"
ln -s "$tools/snap.qml" "$work/snap.qml"
snap() { python3 "$tools/snap.py" --ui "$work" "$@"; }

if [ ${#args[@]} -eq 0 ]; then
    out=$root/qa_out/stage
    mkdir -p "$out/.ref"
    for state in dawn noon golden_hour night mid_rip high_bass; do
        snap --state "$state" --out "$out/$state.png" | tee "$out/$state.log" || status=1
    done
    # the same three ember-lit moments without the bong pass: what the seam check subtracts
    for state in night mid_rip high_bass; do
        snap --state "$state" --no-bong --out "$out/.ref/$state.png" > "$out/.ref/$state.log" || status=1
    done
    (( status )) || python3 "$tools/validate-stage.py" "$out" || status=1
    exit $status
fi
has_out=0 state=""
for ((i = 0; i < ${#args[@]}; i++)); do
    [ "${args[i]}" = --out ] && has_out=1
    [ "${args[i]}" = --state ] && state=${args[i+1]:-}
done
if (( ! has_out )); then
    [ -n "$state" ] || { echo "snap-stage.sh: --out is required without --state" >&2; exit 2; }
    mkdir -p "$root/qa_out/stage"
    args+=(--out "$root/qa_out/stage/$state.png")
fi
snap "${args[@]}"
