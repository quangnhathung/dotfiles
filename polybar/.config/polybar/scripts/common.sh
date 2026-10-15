#!/usr/bin/env bash
# Shared lifecycle for this config's single island bar. Caller holds lock fd 9.
POLYBAR_CONFIG_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
POLYBAR_CONFIG_FILE="$POLYBAR_CONFIG_DIR/config.ini"
export POLYBAR_CONFIG_DIR

polybar_runtime_init() {
    local base=${XDG_RUNTIME_DIR:-/tmp}
    if [[ -n ${XDG_RUNTIME_DIR:-} ]]; then
        [[ -d "$base" && -O "$base" && ! -L "$base" ]] || return 1
        POLYBAR_RUNTIME="$base/polybar-island"
    else
        POLYBAR_RUNTIME="/tmp/polybar-island-$UID"
    fi
    umask 077
    mkdir -m 700 -- "$POLYBAR_RUNTIME" 2>/dev/null || [[ -d "$POLYBAR_RUNTIME" ]] || return 1
    [[ -O "$POLYBAR_RUNTIME" && ! -L "$POLYBAR_RUNTIME" ]] || return 1
    chmod 700 -- "$POLYBAR_RUNTIME" || return 1
}

polybar_log() (
    # Separate lock: the logger never inherits or waits on the lifecycle lock.
    exec 8>"$POLYBAR_RUNTIME/log.lock"
    flock -x 8 || exit 1
    local log="$POLYBAR_RUNTIME/polybar.log" size=0
    [[ ! -f "$log" ]] || size=$(stat -c %s -- "$log")
    if (( size >= 65536 )); then mv -f -- "$log" "$log.1"; fi
    printf '%s %s\n' "$(date +%FT%T)" "${1:0:4096}" >> "$log"
)

polybar_error() {
    printf 'Polybar: %s\n' "$*" >&2
    polybar_log "$*"
    return 1
}

polybar_process_start() {
    local stat fields
    [[ "$1" =~ ^[1-9][0-9]*$ ]] || return 1
    IFS= read -r stat 2>/dev/null < "/proc/$1/stat" || return 1
    # Strip pid and parenthesized comm; field 22 is now element 19.
    read -ra fields <<< "${stat##*) }"
    [[ ${fields[0]:-Z} != Z && ${fields[19]:-} =~ ^[0-9]+$ ]] || return 1
    printf '%s\n' "${fields[19]}"
}

polybar_matches_config() {
    local pid=$1 arg previous='' found=0 island=0 config=''
    [[ -O "/proc/$pid" && -r "/proc/$pid/cmdline" ]] || return 1
    while IFS= read -r -d '' arg; do
        if [[ "$previous" == -c || "$previous" == --config ]]; then config=$arg; fi
        case "$arg" in
            --config=*) config=${arg#--config=} ;;
            island) island=1 ;;
        esac
        [[ ${arg##*/} != polybar ]] || found=1
        previous=$arg
    done < "/proc/$pid/cmdline"
    (( found && island )) || return 1
    # Support migration from the old launcher ("polybar island").
    config=${config:-${XDG_CONFIG_HOME:-$HOME/.config}/polybar/config.ini}
    [[ "$config" == /* ]] || config="$(readlink -f -- "/proc/$pid/cwd")/$config"
    [[ $(readlink -f -- "$config") == "$POLYBAR_CONFIG_FILE" ]]
}

polybar_read_bar() {
    local extra actual
    BAR_PID='' BAR_START=''
    [[ -f "$POLYBAR_RUNTIME/bar.pid" ]] || return 1
    read -r BAR_PID BAR_START extra < "$POLYBAR_RUNTIME/bar.pid" || return 1
    [[ "$BAR_PID" =~ ^[1-9][0-9]*$ && "$BAR_START" =~ ^[0-9]+$ && -z "$extra" ]] || return 1
    actual=$(polybar_process_start "$BAR_PID") || return 1
    [[ "$actual" == "$BAR_START" ]] && polybar_matches_config "$BAR_PID"
}

polybar_save_bar() {
    BAR_PID=$1
    BAR_START=$(polybar_process_start "$BAR_PID") || return 1
    printf '%s %s\n' "$BAR_PID" "$BAR_START" > "$POLYBAR_RUNTIME/bar.pid"
}

polybar_find_bar() {
    local pid
    polybar_read_bar && return 0
    rm -f -- "$POLYBAR_RUNTIME/visible"
    while IFS= read -r pid; do
        if polybar_matches_config "$pid" && polybar_save_bar "$pid"; then return 0; fi
    done < <(pgrep -u "$UID" -x polybar || :)
    return 1
}

polybar_ipc() {
    timeout 1s polybar-msg -p "$BAR_PID" cmd "$1" >/dev/null 2>&1
}

polybar_transition() {
    local action=$1 error
    if [[ ${POLYBAR_ANIMATION:-1} != 0 && -n ${DISPLAY:-} && -x /usr/bin/python ]]; then
        if error=$(timeout -k 1s 3s /usr/bin/python "$POLYBAR_CONFIG_DIR/scripts/reveal.py" "$action" "$BAR_PID" 2>&1); then
            return 0
        fi
        polybar_log "Reveal unavailable, using instant $action: $error"
    fi
    polybar_ipc "$action"
}

polybar_raise() {
    local wid
    command -v xdotool >/dev/null 2>&1 || return 0
    while IFS= read -r wid; do
        [[ -z "$wid" ]] || xdotool windowraise "$wid" 2>/dev/null || :
    done < <(timeout 1s xdotool search --all --pid "$BAR_PID" --class polybar 2>/dev/null || :)
}

polybar_stop_locked() {
    local start deadline pid
    rm -f -- "$POLYBAR_RUNTIME/visible"
    # Also adopt pre-refactor bars, but never kill another config's Polybar.
    while polybar_find_bar; do
        pid=$BAR_PID start=$BAR_START
        kill -TERM "$pid" 2>/dev/null || :
        deadline=$((SECONDS + 5))
        while [[ $(polybar_process_start "$pid") == "$start" ]]; do
            (( SECONDS < deadline )) || { polybar_error "Timed out stopping bar $pid"; return 1; }
            sleep 0.1
        done
        rm -f -- "$POLYBAR_RUNTIME/bar.pid"
    done
    rm -f -- "$POLYBAR_RUNTIME/bar.pid"
}

polybar_start_locked() {
    local deadline start pid line dependency
    for dependency in polybar polybar-msg timeout; do
        command -v "$dependency" >/dev/null 2>&1 || { polybar_error "Missing dependency: $dependency"; return 1; }
    done
    rm -f -- "$POLYBAR_RUNTIME/visible" "$POLYBAR_RUNTIME/bar.pid"
    # Close lock fd in both children so they cannot keep launch/peek blocked.
    polybar -c "$POLYBAR_CONFIG_FILE" island 9>&- \
        > >(exec 9>&-; exec >/dev/null 2>&1; while IFS= read -r line; do polybar_log "$line"; done) 2>&1 < /dev/null &
    pid=$!
    polybar_save_bar "$pid" || { polybar_error 'Bar exited during startup'; return 1; }
    start=$BAR_START
    deadline=$((SECONDS + 5))
    while [[ $(polybar_process_start "$pid") == "$start" ]]; do
        if polybar_ipc hide; then return 0; fi
        (( SECONDS < deadline )) || break
        sleep 0.1
    done
    if [[ $(polybar_process_start "$pid") == "$start" ]] && polybar_matches_config "$pid"; then
        kill -TERM "$pid" 2>/dev/null || :
    fi
    rm -f -- "$POLYBAR_RUNTIME/bar.pid"
    polybar_error 'Bar startup failed or IPC was not ready within 5 seconds'
}

polybar_restart_locked() {
    polybar_stop_locked && polybar_start_locked
}

polybar_peek_locked() {
    local token
    if ! polybar_find_bar; then polybar_start_locked || return 1; fi
    if [[ -f "$POLYBAR_RUNTIME/visible" ]]; then
        polybar_transition hide || { polybar_error 'Cannot hide bar'; return 1; }
        rm -f -- "$POLYBAR_RUNTIME/visible"
        return 0
    fi
    polybar_transition show || { polybar_error 'Cannot show bar'; return 1; }
    polybar_raise
    token="$BAR_PID:$BAR_START:$BASHPID:$RANDOM"
    printf '%s\n' "$token" > "$POLYBAR_RUNTIME/visible"
    (
        exec 9>&-
        sleep 8
        exec 9>"$POLYBAR_RUNTIME/lock"
        flock -x 9 || exit 1
        # An old timer may finish, but cannot affect a newer peek or restart.
        [[ -f "$POLYBAR_RUNTIME/visible" && $(<"$POLYBAR_RUNTIME/visible") == "$token" ]] || exit 0
        polybar_read_bar || { rm -f -- "$POLYBAR_RUNTIME/visible"; exit 0; }
        [[ "$token" == "$BAR_PID:$BAR_START:"* ]] || exit 0
        polybar_transition hide || { polybar_error 'Auto-hide failed'; exit 1; }
        rm -f -- "$POLYBAR_RUNTIME/visible"
    ) >/dev/null 2>&1 < /dev/null &
}
