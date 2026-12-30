#!/bin/bash

WALL_DIR="$HOME/Wallpapers"
STATE_FILE="$HOME/.cache/wallpaper_index"
VIDEO_PID_FILE="$HOME/.cache/wallpaper_video.pid"

mapfile -t WALLPAPERS < <(find -L "$WALL_DIR" -maxdepth 1 -type f | sort)

TOTAL=${#WALLPAPERS[@]}

[ "$TOTAL" -gt 0 ] || exit 0

mkdir -p "$HOME/.cache"

if [ ! -f "$STATE_FILE" ]; then
    echo 0 > "$STATE_FILE"
fi

INDEX=$(cat "$STATE_FILE")
if ! [[ "$INDEX" =~ ^[0-9]+$ ]] || [ "$INDEX" -ge "$TOTAL" ]; then
    INDEX=0
fi

case "$1" in
next)
    INDEX=$(( (INDEX + 1) % TOTAL ))
    ;;
prev)
    INDEX=$(( (INDEX - 1 + TOTAL) % TOTAL ))
    ;;
random)
    INDEX=$(( RANDOM % TOTAL ))
    ;;
esac

echo "$INDEX" > "$STATE_FILE"

FILE="${WALLPAPERS[$INDEX]}"

stop_video_wallpaper() {
    if [ -f "$VIDEO_PID_FILE" ]; then
        local pid
        pid=$(cat "$VIDEO_PID_FILE")
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            pkill -TERM -P "$pid" 2>/dev/null || true
            kill -TERM "$pid" 2>/dev/null || true
        fi
        rm -f "$VIDEO_PID_FILE"
    fi
    pkill -x xwinwrap 2>/dev/null || true
}

stop_video_wallpaper

EXT="${FILE##*.}"
EXT="${EXT,,}"

case "$EXT" in
mp4|mkv|webm|mov|avi|m4v|gif)
    if ! command -v xwinwrap >/dev/null 2>&1; then
        command -v notify-send >/dev/null 2>&1 && \
            notify-send "Wallpaper" "Thiếu xwinwrap để phát video nền (cài gói xwinwrap-git)."
        exit 1
    fi
    xwinwrap -ni -b -nf -fs -fdt -un -s -st -sp -- \
        mpv --wid=%WID \
        --no-config \
        --vo=gpu \
        --gpu-context=x11egl \
        --hwdec=vaapi \
        --scale=spline36 \
        --loop-file=inf \
        --no-audio \
        --no-sub \
        --no-osc \
        --no-osd-bar \
        --quiet \
        --panscan=1.0 \
        --cache=no \
        --demuxer-max-bytes=4MiB \
        --demuxer-max-back-bytes=1MiB \
        --no-input-default-bindings \
        --input-vo-keyboard=no \
        "$FILE" >/dev/null 2>&1 &
    echo $! > "$VIDEO_PID_FILE"
    ;;
*)
    feh --bg-fill "$FILE"
    ;;
esac
