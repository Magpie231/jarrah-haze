#!/bin/bash
# jarrah-haze installer (CONTRACT.md 5.3.6).
#
#   tools/install.sh              check dependencies, build, back up the baseline, install, switch on
#   tools/install.sh --dry-run    the same walk, printing each step that would change something
#                                 and changing nothing (works with --rollback too)
#   tools/install.sh --rollback   switch off, restore the baseline, remove everything installed
#   tools/install.sh --status     what is installed and running
#
# Safe to repeat. A second run rebuilds only what changed, replaces files that differ, and leaves
# the baseline in ~/.local/state/jarrah-haze/backup.json exactly as the FIRST run recorded it, so
# --rollback always returns to the desktop as it was before jarrah-haze, however many installs
# happened in between. Without a backup, --rollback falls back to the stock image wallpaper.
#
# What is installed (all per-user, nothing needs root):
#   ~/.local/share/plasma/wallpapers/org.magpie231.jarrahhaze   the wallpaper (compiled .qsb only)
#   ~/.local/share/kwin/scripts/jarrah-haze-bridge              the KWin 6 window-rect bridge
#   ~/.local/lib/jarrah-haze/                                   relay, audio daemon, wisp overlay
#   ~/.config/systemd/user/jarrah-haze-{kwin-relay,audio,wisp-overlay}.service
set -euo pipefail
root=$(cd "$(dirname "$(realpath "$0")")/.." && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}
conf=${XDG_CONFIG_HOME:-$HOME/.config}
state=${XDG_STATE_HOME:-$HOME/.local/state}/jarrah-haze
backup=$state/backup.json
id=org.magpie231.jarrahhaze
wp=$data/plasma/wallpapers/$id
ks=$data/kwin/scripts/jarrah-haze-bridge
lib=$HOME/.local/lib/jarrah-haze
units_dir=$conf/systemd/user
units="jarrah-haze-kwin-relay.service jarrah-haze-audio.service jarrah-haze-wisp-overlay.service"

mode=install dry=0
for arg in "$@"; do
    case $arg in
        --dry-run) dry=1 ;;
        --rollback) mode=rollback ;;
        --status) mode=status ;;
        *) echo "usage: $0 [--dry-run] [--rollback | --status]" >&2; exit 2 ;;
    esac
done

changes=0
# run CMD...: a step that changes the system. Printed, and skipped under --dry-run.
run() {
    changes=$((changes + 1))
    if (( dry )); then echo "  would: $*"; else echo "  $*"; "$@"; fi
}
plasma() { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$1"; }
scripting() { qdbus6 org.kde.KWin /Scripting "org.kde.kwin.Scripting.$1" "${@:2}"; }
wallpapers() { plasma 'print(JSON.stringify(desktops().filter(d => d.screen >= 0).map(d => [d.screen, d.wallpaperPlugin])))'; }
# replace DST with SRC only if they differ (so a repeat run touches nothing)
put_file() {    # mode src dst
    cmp -s "$2" "$3" 2>/dev/null || run install -Dm"$1" "$2" "$3"
}
put_tree() {    # src dst
    if [ -d "$2" ] && diff -rq "$1" "$2" >/dev/null 2>&1; then return 1; fi
    run rm -rf "$2.new"
    run mkdir -p "$2.new"
    run cp -rL "$1/." "$2.new/"
    run rm -rf "$2"
    run mv "$2.new" "$2"
}

check_deps() {
    local missing=()
    need() { command -v "$1" >/dev/null 2>&1 || [ -x "$1" ] || missing+=("$1 (Debian: $2)"); }
    need /usr/lib/qt6/bin/qsb qt6-shader-baker
    need cc build-essential;            need make build-essential
    need pkg-config pkgconf;            need wayland-scanner libwayland-bin
    need pw-cat pipewire-bin;           need pw-dump pipewire-bin
    need qdbus6 qdbus-qt6;              need kwriteconfig6 libkf6config-bin
    need kreadconfig6 libkf6config-bin; need systemctl systemd
    need plasmashell plasma-workspace;  need kwin_wayland kwin-wayland
    need python3 python3
    for pc in wayland-client:libwayland-dev wayland-egl:libwayland-dev egl:libegl-dev glesv2:libgles-dev; do
        pkg-config --exists "${pc%%:*}" 2>/dev/null || missing+=("${pc%%:*}.pc (Debian: ${pc#*:})")
    done
    # the daemons run under /usr/bin/python3; the asset packer under whichever python3 is first
    /usr/bin/python3 -c 'import gi, numpy; from gi.repository import Gio, GLib; from gi.events import GLibEventLoopPolicy' 2>/dev/null \
        || missing+=("python3 modules gi (>= 3.50) and numpy (Debian: python3-gi python3-numpy)")
    python3 -c 'import numpy, PIL, PyQt6.QtGui' 2>/dev/null \
        || missing+=("python3 modules numpy, PIL, PyQt6 (Debian: python3-numpy python3-pil python3-pyqt6)")
    case "$(plasmashell --version 2>/dev/null)" in *" 6."*) ;; *) missing+=("Plasma 6 (found: $(plasmashell --version 2>/dev/null || echo none))") ;; esac
    if (( ${#missing[@]} )); then
        printf 'missing dependency: %s\n' "${missing[@]}" >&2
        exit 1
    fi
    echo "dependencies: ok"
}

case $mode in
install)
    check_deps
    echo "build:"
    # build outputs live in git-ignored directories of the checkout; rebuilding is incremental
    if (( dry )); then
        echo "  would: shaders/build.sh; plasma/tools/pack-assets.py; make -C overlay"
    else
        "$root/shaders/build.sh" | sed 's/^/  /'
        python3 "$root/plasma/tools/pack-assets.py" | tail -1 | sed 's/^/  /'
        make -s -C "$root/overlay"
        echo "  overlay: $("$root/overlay/build/jarrah-haze-wisp-overlay" --selftest | tail -1)"
    fi

    echo "baseline:"
    if [ -e "$backup" ]; then
        echo "  kept: $backup (recorded $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["created"])' "$backup"))"
    else
        papers=$(wallpapers)
        bridge=$(kreadconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled)
        if (( dry )); then
            changes=$((changes + 1))
            echo "  would: record wallpapers $papers and KWin script state in $backup"
        else
            mkdir -p "$state"
            python3 - "$backup" "$papers" "$bridge" <<'PY'
import json, sys, time
path, papers, bridge = sys.argv[1:4]
json.dump({'created': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
           'wallpapers': json.loads(papers),                               # [[screen, wallpaperPlugin], ...]
           'kwin': {'jarrah-haze-bridgeEnabled': bridge or None}},         # None: the key did not exist
          open(path, 'w'), indent=1)
PY
            changes=$((changes + 1))
            echo "  recorded: $backup"
        fi
    fi

    echo "install:"
    reload=0
    if put_tree "$root/plasma/$id" "$wp"; then
        # plasmashell keeps compiled QML and shaders for the life of the process
        case "$(wallpapers)" in *"$id"*) reload=1 ;; esac
    fi
    put_tree "$root/kwin/jarrah-haze-bridge" "$ks" || true
    put_file 755 "$root/kwin/jarrah-haze-kwin-relay" "$lib/jarrah-haze-kwin-relay"
    put_file 755 "$root/audio/jarrah-haze-audio" "$lib/jarrah-haze-audio"
    if (( ! dry )) || [ -e "$root/overlay/build/jarrah-haze-wisp-overlay" ]; then
        put_file 755 "$root/overlay/build/jarrah-haze-wisp-overlay" "$lib/jarrah-haze-wisp-overlay"
    fi
    put_file 644 "$root/kwin/jarrah-haze-kwin-relay.service" "$units_dir/jarrah-haze-kwin-relay.service"
    put_file 644 "$root/audio/jarrah-haze-audio.service" "$units_dir/jarrah-haze-audio.service"
    put_file 644 "$root/overlay/jarrah-haze-wisp-overlay.service" "$units_dir/jarrah-haze-wisp-overlay.service"
    files_changed=$changes
    (( files_changed == 0 )) && echo "  files: all up to date"

    echo "switch on:"
    before=$changes
    if (( files_changed )); then run systemctl --user daemon-reload; fi
    for u in $units; do
        if ! systemctl --user is-enabled -q "$u" 2>/dev/null || ! systemctl --user is-active -q "$u"; then
            run systemctl --user enable --now "$u"
        elif (( files_changed )); then
            run systemctl --user restart "$u"
        fi
    done
    if [ "$(kreadconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled)" != true ]; then
        run kwriteconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled true
    fi
    if [ "$(scripting isScriptLoaded jarrah-haze-bridge)" != true ] || (( files_changed )); then
        run qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript jarrah-haze-bridge
        run qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$ks/contents/code/main.js" jarrah-haze-bridge
        run qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start
    fi
    if wallpapers | python3 -c "import json,sys; sys.exit(0 if any(p != '$id' for _, p in json.load(sys.stdin)) else 1)"; then
        run qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
            "desktops().forEach(d => { if (d.screen >= 0 && d.wallpaperPlugin !== '$id') d.wallpaperPlugin = '$id' })"
    fi
    if (( reload )); then
        echo "  the wallpaper package changed while plasmashell had it loaded:"
        run systemctl --user restart plasma-plasmashell.service
    fi
    (( changes == before )) && echo "  already on"
    if (( dry )); then echo "dry run: $changes step(s) would change something; nothing was changed."
    else echo "jarrah-haze installed: $changes change(s). Undo with: $0 --rollback"; fi
    ;;

rollback)
    echo "switch off:"
    for u in $units; do
        if systemctl --user is-enabled -q "$u" 2>/dev/null || systemctl --user is-active -q "$u" 2>/dev/null; then
            run systemctl --user disable --now "$u"
        fi
    done
    if [ "$(scripting isScriptLoaded jarrah-haze-bridge 2>/dev/null)" = true ]; then
        run qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript jarrah-haze-bridge
    fi
    echo "baseline:"
    was=""
    [ -e "$backup" ] && was=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kwin"]["jarrah-haze-bridgeEnabled"] or "")' "$backup")
    now=$(kreadconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled)
    if [ -n "$was" ] && [ "$now" != "$was" ]; then
        run kwriteconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled "$was"
    elif [ -z "$was" ] && [ -n "$now" ]; then
        run kwriteconfig6 --file kwinrc --group Plugins --key jarrah-haze-bridgeEnabled --delete
    fi
    # only the screens that still show jarrah-haze are touched: each goes back to what the backup
    # recorded for it, or, with no backup (or a backup that itself says jarrah-haze), to the stock
    # image wallpaper
    if wallpapers | grep -q "$id"; then
        prev='[]'
        [ -e "$backup" ] && prev=$(python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["wallpapers"]))' "$backup")
        [ -e "$backup" ] && echo "  from $backup: $prev" || echo "  no backup: falling back to the stock image wallpaper (org.kde.image)"
        run qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
            "const prev = new Map($prev); desktops().forEach(d => { if (d.screen < 0 || d.wallpaperPlugin !== '$id') return; const p = prev.get(d.screen); d.wallpaperPlugin = p && p !== '$id' ? p : 'org.kde.image' })"
    else
        echo "  no screen shows jarrah-haze"
    fi
    echo "remove:"
    for path in "$wp" "$ks" "$lib"; do
        if [ -e "$path" ]; then run rm -rf "$path"; fi
    done
    removed=0
    for u in $units; do
        if [ -e "$units_dir/$u" ]; then run rm -f "$units_dir/$u"; removed=1; fi
    done
    if (( removed )); then run systemctl --user daemon-reload; fi
    if [ -e "$backup" ]; then run rm -f "$backup"; fi
    if [ -d "$state" ] && (( ! dry )); then rmdir "$state" 2>/dev/null || true; fi
    if (( dry )); then echo "dry run: $changes step(s) would change something; nothing was changed."
    elif (( changes )); then echo "jarrah-haze rolled back: $changes change(s)."
    else echo "nothing to roll back."; fi
    ;;

status)
    echo "wallpapers [screen, plugin]: $(wallpapers)"
    echo "wallpaper package: $([ -d "$wp" ] && echo installed || echo absent)"
    echo "KWin bridge: $([ -d "$ks" ] && echo installed || echo absent), loaded: $(scripting isScriptLoaded jarrah-haze-bridge 2>/dev/null || echo unknown)"
    for u in $units; do
        echo "$u: $(systemctl --user is-enabled "$u" 2>/dev/null || true) / $(systemctl --user is-active "$u" 2>/dev/null || true)"
    done
    echo "backup: $([ -e "$backup" ] && cat "$backup" | tr -d '\n' || echo none)"
    ;;
esac
