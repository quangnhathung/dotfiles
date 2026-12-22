#!/usr/bin/env bash
# Shared lifecycle for this config's island and dot. Caller holds lock fd 9.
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
    local pid=$1 name=${2:-island} arg previous='' found=0 matched=0 config=''
    [[ -O "/proc/$pid" && -r "/proc/$pid/cmdline" ]] || return 1
    while IFS= read -r -d '' arg; do
        if [[ "$previous" == -c || "$previous" == --config ]]; then config=$arg; fi
        case "$arg" in
            --config=*) config=${arg#--config=} ;;
        esac
        [[ "$arg" != "$name" ]] || matched=1
        [[ ${arg##*/} != polybar ]] || found=1
        previous=$arg
    done < "/proc/$pid/cmdline"
    (( found && matched )) || return 1
    # Support migration from the old launcher ("polybar island").
    config=${config:-${XDG_CONFIG_HOME:-$HOME/.config}/polybar/config.ini}
    [[ "$config" == /* ]] || config="$(readlink -f -- "/proc/$pid/cwd")/$config"
    [[ $(readlink -f -- "$config") == "$POLYBAR_CONFIG_FILE" ]]
}

polybar_read_bar() {
    local extra actual name=${1:-island} file
    file=$(polybar_pid_file "$name")
    BAR_PID='' BAR_START=''
    [[ -f "$file" ]] || return 1
    read -r BAR_PID BAR_START extra < "$file" || return 1
    [[ "$BAR_PID" =~ ^[1-9][0-9]*$ && "$BAR_START" =~ ^[0-9]+$ && -z "$extra" ]] || return 1
    actual=$(polybar_process_start "$BAR_PID") || return 1
    [[ "$actual" == "$BAR_START" ]] && polybar_matches_config "$BAR_PID" "$name"
}

polybar_pid_file() {
    if [[ "$1" == island ]]; then printf '%s/bar.pid\n' "$POLYBAR_RUNTIME";
    else printf '%s/dot.pid\n' "$POLYBAR_RUNTIME"; fi
}

polybar_save_bar() {
    BAR_PID=$1
    BAR_START=$(polybar_process_start "$BAR_PID") || return 1
    printf '%s %s\n' "$BAR_PID" "$BAR_START" > "$(polybar_pid_file "${2:-island}")"
}

polybar_find_bar() {
    local pid name=${1:-island}
    polybar_read_bar "$name" && return 0
    while IFS= read -r pid; do
        if polybar_matches_config "$pid" "$name" && polybar_save_bar "$pid" "$name"; then return 0; fi
    done < <(pgrep -u "$UID" -x polybar || :)
    return 1
}

polybar_ipc() {
    timeout 1s polybar-msg -p "$BAR_PID" cmd "$1" >/dev/null 2>&1
}

polybar_transition() {
    local action=$1 error
    if [[ ${POLYBAR_ANIMATION:-1} != 0 && -n ${DISPLAY:-} && -x /usr/bin/python ]]; then
        if error=$(timeout -k 1s 4s /usr/bin/python "$POLYBAR_CONFIG_DIR/scripts/reveal.py" "$action" "$BAR_PID" 2>&1); then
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

polybar_stop_one_locked() {
    local start deadline pid name=$1
    rm -f -- "$POLYBAR_RUNTIME/visible"
    # Also adopt pre-refactor bars, but never kill another config's Polybar.
    while polybar_find_bar "$name"; do
        pid=$BAR_PID start=$BAR_START
        kill -TERM "$pid" 2>/dev/null || :
        deadline=$((SECONDS + 5))
        while [[ $(polybar_process_start "$pid") == "$start" ]]; do
            (( SECONDS < deadline )) || { polybar_error "Timed out stopping bar $pid"; return 1; }
            sleep 0.1
        done
        rm -f -- "$(polybar_pid_file "$name")"
    done
    rm -f -- "$(polybar_pid_file "$name")"
}

polybar_start_one_locked() {
    local deadline start pid line dependency name=$1
    for dependency in polybar polybar-msg timeout; do
        command -v "$dependency" >/dev/null 2>&1 || { polybar_error "Missing dependency: $dependency"; return 1; }
    done
    rm -f -- "$(polybar_pid_file "$name")"
    # Close lock fd in both children so they cannot keep launch/peek blocked.
    polybar -c "$POLYBAR_CONFIG_FILE" "$name" 9>&- \
        > >(exec 9>&-; exec >/dev/null 2>&1; while IFS= read -r line; do polybar_log "$line"; done) 2>&1 < /dev/null &
    pid=$!
    polybar_save_bar "$pid" "$name" || { polybar_error 'Bar exited during startup'; return 1; }
    start=$BAR_START
    deadline=$((SECONDS + 5))
    while [[ $(polybar_process_start "$pid") == "$start" ]]; do
        if polybar_ipc hide; then return 0; fi
        (( SECONDS < deadline )) || break
        sleep 0.1
    done
    if [[ $(polybar_process_start "$pid") == "$start" ]] && polybar_matches_config "$pid" "$name"; then
        kill -TERM "$pid" 2>/dev/null || :
    fi
    rm -f -- "$(polybar_pid_file "$name")"
    polybar_error 'Bar startup failed or IPC was not ready within 5 seconds'
}

polybar_restart_locked() {
    polybar_set_state hidden
    polybar_stop_one_locked island && polybar_stop_one_locked dot || return 1
    polybar_start_one_locked island && polybar_start_one_locked dot
}

polybar_set_state() {
    printf '%s\n' "$1" > "$POLYBAR_RUNTIME/state"
    [[ "$1" == expanded ]] || rm -f -- "$POLYBAR_RUNTIME/visible"
}

polybar_get_state() {
    local state=hidden
    [[ ! -f "$POLYBAR_RUNTIME/state" ]] || read -r state < "$POLYBAR_RUNTIME/state"
    case "$state" in hidden|dot|expanded) printf '%s\n' "$state" ;; *) printf 'hidden\n' ;; esac
}

polybar_ensure_locked() {
    local name repaired=0
    # Hide surviving windows before recovery; newly-started windows already start hidden.
    if ! polybar_read_bar island || ! polybar_read_bar dot; then
        for name in island dot; do
            if polybar_find_bar "$name"; then polybar_ipc hide || return 1; fi
        done
        repaired=1
    fi
    for name in island dot; do
        if ! polybar_find_bar "$name"; then
            polybar_start_one_locked "$name" || return 1
            repaired=1
        fi
    done
    if (( repaired )); then
        polybar_set_state hidden
    fi
}

polybar_show_dot_locked() {
    polybar_read_bar dot && polybar_ipc show || return 1
    polybar_raise
    polybar_set_state dot
}

polybar_hide_locked() {
    if [[ $(polybar_get_state) == expanded ]]; then
        polybar_read_bar island && polybar_transition hide || return 1
    else
        polybar_read_bar island && polybar_ipc hide || return 1
    fi
    polybar_read_bar dot && polybar_ipc hide || return 1
    polybar_set_state hidden
}

polybar_collapse_locked() {
    # Invalidate the old timer before transitioning, including manual collapse.
    rm -f -- "$POLYBAR_RUNTIME/visible"
    polybar_read_bar island && polybar_transition hide || { polybar_error 'Cannot collapse bar'; return 1; }
    polybar_ensure_locked && polybar_show_dot_locked || { polybar_error 'Cannot restore dot'; return 1; }
}

polybar_expand_locked() {
    local token
    polybar_read_bar dot && polybar_ipc hide || return 1
    polybar_read_bar island || return 1
    if ! polybar_transition show; then
        polybar_ipc hide || :
        polybar_show_dot_locked || :
        return 1
    fi
    polybar_raise
    token="$BAR_PID:$BAR_START:$BASHPID:$RANDOM"
    printf '%s\n' "$token" > "$POLYBAR_RUNTIME/visible"
    polybar_set_state expanded
    (
        exec 9>&-
        sleep 120
        exec 9>"$POLYBAR_RUNTIME/lock"
        flock -x 9 || exit 1
        # An old timer may finish, but cannot affect a newer peek or restart.
        [[ -f "$POLYBAR_RUNTIME/visible" && $(<"$POLYBAR_RUNTIME/visible") == "$token" ]] || exit 0
        polybar_read_bar island || { polybar_set_state hidden; exit 0; }
        [[ "$token" == "$BAR_PID:$BAR_START:"* ]] || exit 0
        polybar_log 'Auto-collapse after 120 seconds'
        polybar_collapse_locked
    ) >/dev/null 2>&1 < /dev/null &
}

polybar_peek_locked() {
    local action=${1:-toggle} previous
    previous=$(polybar_get_state)
    # Queued double-clicks must not close or extend an already-expanded bar.
    if [[ "$action" == expand && "$previous" != dot ]]; then return 0; fi
    if [[ "$action" == collapse && "$previous" != expanded ]]; then return 0; fi
    polybar_ensure_locked || return 1
    if [[ "$action" == expand ]]; then
        polybar_expand_locked
    elif [[ "$action" == collapse ]]; then
        polybar_log 'Manual collapse requested'
        polybar_collapse_locked
    elif [[ $(polybar_get_state) == hidden ]]; then
        polybar_show_dot_locked
    else
        polybar_hide_locked
    fi
}
