#!/usr/bin/env bash
set -u
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/scripts/common.sh"
polybar_runtime_init || exit 1
exec 9>"$POLYBAR_RUNTIME/lock"
flock -x 9 || exit 1
polybar_restart_locked
