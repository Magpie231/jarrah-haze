#!/bin/bash
# Compiles every shaders/*.frag|*.vert (GLSL 450) with Qt's qsb into the wallpaper package
# (plasma/org.magpie231.jarrahhaze/contents/ui/shaders/*.qsb). "//#include name" splices
# shaders/name.glsl. Any qsb output at all, warning or error, fails the build.
set -euo pipefail
dir=$(cd "$(dirname "$(realpath "$0")")" && pwd)
out=$dir/../plasma/org.magpie231.jarrahhaze/contents/ui/shaders
QSB=${QSB:-/usr/lib/qt6/bin/qsb}
command -v "$QSB" >/dev/null || { echo "build.sh: no qsb at $QSB (Debian: qt6-shader-baker)" >&2; exit 1; }
mkdir -p "$out"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
newest_inc=$(ls -t "$dir"/*.glsl | head -1)
built=0 total=0
for src in "$dir"/*.frag "$dir"/*.vert; do
    [ -e "$src" ] || continue
    name=${src##*/}; total=$((total + 1))
    dst=$out/$name.qsb
    [ "$dst" -nt "$src" ] && [ "$dst" -nt "$newest_inc" ] && [ "$dst" -nt "$0" ] && continue
    awk -v dir="$dir" '/^[ \t]*\/\/#include [a-z_]+$/ { f = dir "/" $2 ".glsl"; while ((getline line < f) > 0) print line; close(f); next } { print }' "$src" > "$tmp/$name"
    log=$("$QSB" --glsl "100 es,120,150" --hlsl 50 --msl 12 -o "$dst" "$tmp/$name" 2>&1) || { rm -f "$dst"; echo "$name: $log" >&2; exit 1; }
    if [ -n "$log" ]; then rm -f "$dst"; echo "$name: qsb diagnostics:" >&2; echo "$log" >&2; exit 1; fi
    built=$((built + 1))
done
# a .qsb whose source is gone must not linger
for q in "$out"/*.qsb; do [ -e "$q" ] || continue; b=${q##*/}; [ -e "$dir/${b%.qsb}" ] || rm -f "$q"; done
echo "shaders: $total sources, $built compiled, 0 diagnostics"
