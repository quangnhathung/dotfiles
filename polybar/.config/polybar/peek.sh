#!/usr/bin/env bash
set -u
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/scripts/common.sh"
polybar_runtime_init || exit 1
exec 9>"$POLYBAR_RUNTIME/lock"
flock -x 9 || exit 1
case ${1:-toggle} in
    toggle|expand|collapse) polybar_peek_locked "${1:-toggle}" ;;
    *) printf 'Usage: %s [toggle|expand|collapse]\n' "$0" >&2; exit 2 ;;
esac
